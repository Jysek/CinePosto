"""Proxy delle locandine: allowlist degli host, guardia SSRF e cache su disco.

Il backend non ridistribuisce le locandine dei cinema: le inoltra su richiesta
dell'app, che ha già un proprio fallback quando un poster non è raggiungibile.
Qui vivono le difese, perché un URL in ingresso è input esterno:

- **SSRF**: si accettano solo URL `https`, senza credenziali e sulla porta 443
  (o senza porta). L'host deve stare nell'allowlist costruita dai `poster_url`
  del DB più `POSTER_ALLOWED_HOSTS`. Inoltre ogni indirizzo risolto deve essere
  pubblico: privati, loopback, link-local, reserved, multicast e unspecified
  sono rifiutati. Il controllo avviene **prima** della connessione; un DNS
  rebinding che cambia risposta tra la risoluzione e il connect resta un limite
  noto di questo approccio (servirebbe un transport a IP fissato).
- **Redirect**: non vengono mai seguiti. Un 3xx è trattato come poster
  mancante, così una risposta malevola non può portare il backend su un host
  fuori allowlist.
- **Dimensione**: il corpo è letto in streaming con un tetto (`max_bytes`); al
  superamento la richiesta fallisce e nessun file finisce in cache.
- **Timeout complessivo**: `asyncio.timeout` avvolge risoluzione DNS, richiesta
  e stream; il tetto vale sul totale, non sulla singola operazione httpx. Il DNS
  sta dentro il timeout, ma `asyncio.timeout` annulla solo l'await: il
  `getaddrinfo` bloccante gira in un thread di `asyncio.to_thread` e non è
  cancellabile. La garanzia è quindi sulla **richiesta**, che torna entro il
  tetto con un poster mancante; il thread della risoluzione si libera quando il
  resolver risponde, anche dopo la scadenza.
- **Cache su disco**: dopo validazione e allowlist si cerca
  `<sha256(url senza fragment)>.<ext>` nella cache, **prima** di qualsiasi
  uscita in rete (risoluzione DNS inclusa): un hit restituisce i byte senza DNS
  né HTTP, e due URL identici tranne il `#fragment` condividono lo stesso file.
  La cache ha un tetto (`max_cache_bytes`): prima di scrivere si cancellano i
  file più vecchi per mtime finché il nuovo corpo ci sta; un corpo singolo oltre
  il tetto non viene salvato (warning). La scrittura è atomica (file temporaneo
  + `os.replace`) e la directory viene creata se manca. Prima di ogni scrittura
  i `.tmp` orfani più vecchi di un'ora (crash tra `mkstemp` e `os.replace`)
  vengono rimossi; quelli recenti restano, potrebbero essere scritture in corso.
  Un `OSError` viene loggato, mai propagato: un disco pieno non impedisce di
  servire il poster.

Gli errori di dominio sono due: `PosterHostNotAllowed` (l'URL non è ammesso) e
`PosterNotFound` (non è stato possibile ottenere un'immagine valida).
"""

import asyncio
import contextlib
import hashlib
import ipaddress
import logging
import os
from pathlib import Path
import socket
import tempfile
import time
from urllib.parse import urlsplit

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Film

logger = logging.getLogger(__name__)

# Stessa stringa dello scraper (scraper/scraper/config.py, PROJECT_USER_AGENT):
# il backend non importa il pacchetto scraper, ma si presenta con lo stesso nome.
USER_AGENT = "CinePosto/1.0 (+https://github.com/Jysek/CinePosto; 55837328+Jysek@users.noreply.github.com)"

# Formati che l'app sa mostrare. La chiave è il media type, il valore l'estensione
# usata nel nome del file di cache: estensione e tipo devono restare accoppiati.
_MEDIA_TYPE_EXTENSIONS = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
    "image/avif": ".avif",
    "image/svg+xml": ".svg",
}
_EXTENSION_MEDIA_TYPES = {extension: media_type for media_type, extension in _MEDIA_TYPE_EXTENSIONS.items()}

_ALLOWED_PORTS = (None, 443)
_ALLOWED_SCHEMES = ("http", "https")

# Un crash tra `mkstemp` e `os.replace` lascia un `.tmp` che inizia con ".":
# `_cache_entries` lo esclude dal tetto e nessun percorso lo cancella. Oltre
# questa età è un orfano e va rimosso. I più recenti non si toccano, perché
# potrebbero appartenere a una scrittura ancora in corso.
_ORPHAN_TEMP_MAX_AGE_SECONDS = 3600


class PosterHostNotAllowed(Exception):
    """L'URL non rispetta le regole del proxy (schema, host, porta o IP)."""


class PosterNotFound(Exception):
    """La locandina non è recuperabile: rete, status, tipo o dimensione."""


def allowed_hosts_from_db(db: Session) -> set[str]:
    """Hostname dei `Film.poster_url` non nulli, minuscoli, solo http/https.

    Una sola query per tutti i poster: l'allowlist si costruisce a ogni richiesta
    dal DB, quindi il costo deve restare un `SELECT` senza join.
    """
    stmt = select(Film.poster_url).where(Film.poster_url.is_not(None))
    hosts: set[str] = set()
    for url in db.execute(stmt).scalars():
        try:
            parts = urlsplit(url)
        except ValueError:
            continue
        if parts.scheme.lower() not in _ALLOWED_SCHEMES:
            continue
        hostname = parts.hostname
        if hostname:
            hosts.add(hostname.lower())
    return hosts


async def fetch_poster(
    url: str,
    *,
    allowlist: set[str],
    cache_dir: Path,
    timeout: float,
    max_bytes: int,
    max_cache_bytes: int,
    transport: httpx.AsyncBaseTransport | None = None,
) -> tuple[bytes, str]:
    """Restituisce `(bytes, media_type)` della locandina, dalla cache o dalla rete.

    Ordine deliberato: URL valido -> allowlist -> cache -> DNS -> HTTP. Un hit
    di cache non deve fare né DNS né rete: byte già scaricati non creano SSRF,
    quindi il controllo degli indirizzi serve solo prima della connessione.
    `timeout` è il tetto complessivo di DNS, richiesta e stream; `max_bytes`
    limita il singolo corpo, `max_cache_bytes` il totale della cache (eviction
    per mtime). `transport` esiste per i test: in produzione resta None e httpx
    usa il transport reale. `cache_dir` viene creata al primo salvataggio.
    """
    host = _validated_host(url)
    if host not in allowlist:
        raise PosterHostNotAllowed(f"Host non in allowlist: {host}")

    cached = _read_cached(cache_dir, url)
    if cached is not None:
        return cached

    try:
        async with asyncio.timeout(timeout):
            # Il DNS sta dentro il timeout: oltre il tetto la richiesta torna
            # comunque un poster mancante. La `getaddrinfo` bloccante del
            # thread non è cancellabile e si libera quando il resolver risponde.
            await _assert_public_host(host)
            async with httpx.AsyncClient(
                follow_redirects=False,
                timeout=timeout,
                transport=transport,
                headers={"User-Agent": USER_AGENT},
            ) as client:
                async with client.stream("GET", url) as response:
                    # Nessun redirect seguito: 3xx, 4xx e 5xx sono tutti "non trovato".
                    if response.status_code != 200:
                        raise PosterNotFound(f"Locandina non disponibile (HTTP {response.status_code})")

                    media = _media_type_from_header(response.headers.get("content-type"))
                    if media is None:
                        raise PosterNotFound("Content-Type non è un'immagine ammessa")
                    media_type, extension = media

                    content = bytearray()
                    async for chunk in response.aiter_bytes():
                        content.extend(chunk)
                        if len(content) > max_bytes:
                            raise PosterNotFound("Locandina oltre il limite di dimensione")
    except TimeoutError as exc:
        # `asyncio.timeout` scade anche se il server manda byte lentamente:
        # il tetto è sul totale, non sulla singola operazione httpx.
        raise PosterNotFound(f"Locandina oltre il tempo massimo di {timeout} s") from exc
    except httpx.HTTPError as exc:
        # Timeout per-operazione, DNS, connessione rifiutata, corpo interrotto:
        # per il client sono tutti indistinguibili, e l'app ha già il suo fallback.
        raise PosterNotFound(f"Errore HTTP nel recupero della locandina: {exc}") from exc

    try:
        _write_cached(cache_dir, url, extension, bytes(content), max_cache_bytes)
    except OSError as exc:
        # Un disco pieno non deve impedire di servire un poster già scaricato.
        logger.warning("Cache locandine non scrivibile (%s): %s", cache_dir, exc)

    return bytes(content), media_type


def _validated_host(url: str) -> str:
    """Valida schema, credenziali, porta e host; torna l'hostname minuscolo.

    Le violazioni sono `PosterHostNotAllowed`: l'URL è input del client, non un
    guasto del servizio.
    """
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as exc:
        raise PosterHostNotAllowed(f"URL non valido: {url}") from exc

    if parts.scheme.lower() != "https":
        raise PosterHostNotAllowed("Solo URL https sono ammessi")
    if parts.username is not None or parts.password is not None:
        raise PosterHostNotAllowed("URL con credenziali non ammesso")
    if port not in _ALLOWED_PORTS:
        raise PosterHostNotAllowed(f"Porta non ammessa: {port}")

    host = parts.hostname
    if not host:
        raise PosterHostNotAllowed("URL senza host")
    return host.lower()


async def _assert_public_host(host: str) -> None:
    """Rifiuta l'host se è un IP non pubblico o se QUALSIASI suo indirizzo non lo è.

    Un IP letterale si controlla senza rete. Un hostname si risolve in un thread
    (`getaddrinfo` è bloccante) per non fermare l'event loop; una risoluzione
    fallita è un poster mancante, non un errore del server.
    """
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None

    if literal is not None:
        if not literal.is_global:
            raise PosterHostNotAllowed(f"Indirizzo non pubblico: {host}")
        return

    try:
        addresses = await asyncio.to_thread(_resolve_addresses, host)
    except OSError as exc:
        raise PosterNotFound(f"Risoluzione DNS fallita per {host}") from exc

    if not addresses:
        raise PosterNotFound(f"Nessun indirizzo per {host}")

    for address in addresses:
        try:
            # Gli indirizzi IPv6 con scope id (fe80::1%eth0) non sono parsabili.
            ip = ipaddress.ip_address(address.split("%", 1)[0])
        except ValueError as exc:
            raise PosterNotFound(f"Indirizzo non valido per {host}: {address}") from exc
        if not ip.is_global:
            raise PosterHostNotAllowed(f"Indirizzo non pubblico per {host}: {address}")


def _resolve_addresses(host: str) -> list[str]:
    """Tutti gli indirizzi dell'host; separato per poterlo sostituire nei test."""
    infos = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    return [info[4][0] for info in infos]


def _media_type_from_header(content_type: str | None) -> tuple[str, str] | None:
    """Da `Content-Type` a `(media_type, estensione)`, None se non è un'immagine ammessa."""
    if not content_type:
        return None
    media_type = content_type.split(";", 1)[0].strip().lower()
    if not media_type.startswith("image/"):
        return None
    extension = _MEDIA_TYPE_EXTENSIONS.get(media_type)
    if extension is None:
        return None
    return media_type, extension


def _cache_filename(url: str, extension: str) -> str:
    """Nome deterministico: sha256 dell'URL senza fragment, così `?v=` distingue ma `#` no."""
    normalized = urlsplit(url)._replace(fragment="").geturl()
    return f"{hashlib.sha256(normalized.encode('utf-8')).hexdigest()}{extension}"


def _read_cached(cache_dir: Path, url: str) -> tuple[bytes, str] | None:
    """Legge la cache se esiste, ricavando il media type dall'estensione."""
    for extension, media_type in _EXTENSION_MEDIA_TYPES.items():
        path = cache_dir / _cache_filename(url, extension)
        if not path.is_file():
            continue
        try:
            return path.read_bytes(), media_type
        except OSError as exc:
            # Cache illeggibile: meglio riscaricare che rispondere 500.
            logger.warning("Cache locandine illeggibile (%s): %s", path, exc)
            return None
    return None


def _cache_entries(cache_dir: Path) -> list[tuple[float, Path, int]]:
    """`(mtime, path, size)` dei file in cache, esclusi i temporanei che iniziano con "."."""
    entries: list[tuple[float, Path, int]] = []
    for path in cache_dir.iterdir():
        if path.name.startswith(".") or not path.is_file():
            continue
        try:
            info = path.stat()
        except OSError as exc:
            logger.warning("Cache locandine: impossibile leggere %s: %s", path, exc)
            continue
        entries.append((info.st_mtime, path, info.st_size))
    return entries


def _remove_orphan_temps(cache_dir: Path) -> None:
    """Rimuove i `.tmp` orfani (scritture interrotte) più vecchi del tetto di età.

    Un crash tra `mkstemp` e `os.replace` lascia un file che inizia con "." e
    che `_cache_entries` esclude dal tetto: senza questa pulizia resterebbe per
    sempre. I temporanei recenti non si toccano, perché una scrittura potrebbe
    essere ancora in corso.
    """
    threshold = time.time() - _ORPHAN_TEMP_MAX_AGE_SECONDS
    for path in cache_dir.iterdir():
        if not path.name.startswith(".") or not path.name.endswith(".tmp") or not path.is_file():
            continue
        try:
            if path.stat().st_mtime > threshold:
                continue
            path.unlink()
        except FileNotFoundError:
            # Un'altra richiesta l'ha già rimosso: il file è comunque sparito.
            pass
        except OSError as exc:
            logger.warning("Cache locandine: impossibile rimuovere il temporaneo %s: %s", path, exc)


def _evict_for_space(cache_dir: Path, incoming: int, max_cache_bytes: int) -> None:
    """Cancella i file meno recenti (mtime) finché `incoming` byte entrano nel tetto."""
    entries = _cache_entries(cache_dir)
    total = sum(size for _, _, size in entries)
    if total + incoming <= max_cache_bytes:
        return
    for _, path, size in sorted(entries, key=lambda entry: entry[0]):
        if total + incoming <= max_cache_bytes:
            break
        try:
            path.unlink()
        except FileNotFoundError:
            # Un'altra richiesta l'ha già rimosso: il file è comunque sparito.
            pass
        except OSError as exc:
            # Non si insiste su un file che non si riesce a rimuovere: la scrittura
            # va avanti, il tetto resta best-effort nello scenario concorrente.
            logger.warning("Cache locandine: impossibile rimuovere %s: %s", path, exc)
            continue
        total -= size


def _write_cached(cache_dir: Path, url: str, extension: str, content: bytes, max_cache_bytes: int) -> None:
    """Scrittura atomica con tetto: la temp+replace non mostra mai un file a metà; prima si libera spazio."""
    if len(content) > max_cache_bytes:
        logger.warning(
            "Locandina oltre il tetto della cache (%d > %d byte): non salvata",
            len(content),
            max_cache_bytes,
        )
        return
    cache_dir.mkdir(parents=True, exist_ok=True)
    _remove_orphan_temps(cache_dir)
    _evict_for_space(cache_dir, len(content), max_cache_bytes)
    target = cache_dir / _cache_filename(url, extension)
    file_descriptor, temp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=cache_dir)
    try:
        with os.fdopen(file_descriptor, "wb") as handle:
            handle.write(content)
        os.replace(temp_name, target)
    except OSError:
        with contextlib.suppress(OSError):
            os.unlink(temp_name)
        raise

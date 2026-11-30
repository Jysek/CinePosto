"""Ripiego CineMap: orari di The Space da schema.org `ScreeningEvent` (JSON-LD).

Perché esiste: la zona `thespacecinema.it` risponde `403` con `Cf-Mitigated: challenge`
agli IP datacenter (vedi `docs/problemi-aperti.md`), quindi l'API ufficiale non è
raggiungibile dalla produzione. CineMap pubblica le stesse sessioni come
`ScreeningEvent` — film, orario UTC, lingua e link di prenotazione ufficiale — così il
connettore The Space la usa come ripiego invece di restare a zero film.

La fonte ufficiale resta la prima scelta: quando (se) Cloudflare smette di bloccare gli
IP dei datacenter, questo modulo non viene nemmeno chiamato.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime
import json
import logging
import time
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
import requests

from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import Film, Showing
from scraper.normalizer import normalize_duration, normalize_genres, normalize_title

logger = logging.getLogger(__name__)

_ROME = ZoneInfo("Europe/Rome")
_SCREENING_EVENT = "ScreeningEvent"
_ALLOWED_URL_SCHEMES = {"http", "https"}

# Le uniche pagine con metadati sono le schede film di CineMap. Il ripiego può
# lasciare come `source_url` l'URL di prenotazione The Space: non è una scheda
# film e interrogarla sarebbe una richiesta sprecata.
_CINEMAP_HOST = "cinemap.it"

# Cloudflare mette in fila le schede film quando si chiedono a raffica (403
# intermittente solo dagli IP datacenter): si distanziano le richieste e, sul 403,
# si riprova una volta dopo una pausa più lunga. È un arricchimento, non la run.
_MOVIE_PAGE_DELAY_SECONDS = 0.6
_MOVIE_PAGE_403_RETRY_DELAY_SECONDS = 3.0

# CineMap rende la programmazione di oggi nella pagina senza query e un blocco
# **lun–dom** quando l'URL porta un `date` qualsiasi dentro quel blocco: il parametro
# sceglie la settimana, non il giorno (verificato il 2026-11-29: `?date=2026-12-10`
# restituisce 07/12 → 13/12). Per questo i giorni mancanti si chiedono uno alla volta
# scegliendo la prima data scoperta: al massimo due blocchi bastano a coprire la finestra.
_WEEK_QUERY_PARAM = "date"
_BLOCK_FETCH_LIMIT = 3

# `inLanguage` è un codice BCP-47. L'italiano è il default silenzioso della UI, quindi
# non si mostra nulla; l'inglese corrisponde alla "VERSIONE ORIGINALE" che l'API
# ufficiale espone come attributo della sessione.
_LANGUAGE_LABELS = {"it": None, "en": "VERSIONE ORIGINALE", "vos": "VERSIONE ORIGINALE"}


def _iter_ld_nodes(payload: object) -> Iterator[dict]:
    """Cammina un payload JSON-LD e restituisce i dict, gestendo liste e `@graph`.

    CineMap oggi incapsula gli eventi in una lista, ma la forma non è contrattuale:
    `@graph` è la variante standard di schema.org e va gestita senza cambiare il resto.
    """
    nodes = [payload]
    while nodes:
        node = nodes.pop()
        if isinstance(node, dict):
            graph = node.get("@graph")
            if isinstance(graph, list):
                nodes.extend(graph)
            yield node
        elif isinstance(node, list):
            nodes.extend(node)


def _iter_ld_payloads(html: str) -> Iterator[object]:
    """Restituisce i payload JSON dei blocchi `application/ld+json` leggibili.

    Un blocco malformato non ferma gli altri: si logga e si prosegue, perché la pagina
    porta anche WebSite, MovieTheater e BreadcrumbList che non ci servono.
    """
    for script in BeautifulSoup(html, "lxml").select('script[type="application/ld+json"]'):
        raw = script.string or script.get_text()
        if not raw.strip():
            continue
        try:
            yield json.loads(raw)
        except json.JSONDecodeError as exc:
            logger.warning("CineMap: blocco JSON-LD illeggibile (%s)", exc)


def extract_screening_events(html: str) -> list[dict]:
    """Estrae i `ScreeningEvent` da tutti i blocchi `application/ld+json` della pagina."""
    events: list[dict] = []
    for payload in _iter_ld_payloads(html):
        for node in _iter_ld_nodes(payload):
            if node.get("@type") == _SCREENING_EVENT:
                events.append(node)
    return events


_MOVIE_TYPE = "Movie"


def _node_types(node: dict) -> list[str]:
    """Etichette `@type` di un nodo: stringa, lista oppure URL completo schema.org."""
    raw = node.get("@type")
    values = raw if isinstance(raw, list) else [raw]
    types: list[str] = []
    for value in values:
        if isinstance(value, str) and value:
            # schema.org accetta sia "Movie" sia "https://schema.org/Movie".
            types.append(value.rsplit("/", 1)[-1].rsplit(":", 1)[-1])
    return types


def _is_movie_node(node: dict) -> bool:
    """True se il nodo è un `Movie`; esclude `MovieTheater`, che contiene "Movie"."""
    return _MOVIE_TYPE in _node_types(node)


def _clean_text(value: object) -> str | None:
    """Stringa ripulita, oppure None se il valore non è testo utile."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text or None


def _image_url(value: object) -> str | None:
    """URL del poster da `image`, che può essere stringa, oggetto o lista."""
    if isinstance(value, str):
        return value.strip() or None
    if isinstance(value, dict):
        for key in ("url", "contentUrl"):
            url = _clean_text(value.get(key))
            if url:
                return url
    if isinstance(value, list):
        for item in value:
            url = _image_url(item)
            if url:
                return url
    return None


def _person_name(value: object) -> str | None:
    """Nome del regista: stringa, oggetto con `name`, o lista di persone."""
    if isinstance(value, str):
        return value.strip() or None
    if isinstance(value, dict):
        return _clean_text(value.get("name"))
    if isinstance(value, list):
        names = [name for name in (_person_name(item) for item in value) if name]
        return ", ".join(names) or None
    return None


def _year_from_dates(node: dict) -> int | None:
    """Anno dai primi 4 caratteri di `datePublished`/`dateCreated`."""
    for key in ("datePublished", "dateCreated"):
        raw = node.get(key)
        if isinstance(raw, str) and len(raw) >= 4 and raw[:4].isdigit():
            return int(raw[:4])
    return None


def _movie_metadata_from_node(node: dict) -> dict:
    """Costruisce il dict dei metadati del film, omettendo i campi assenti."""
    metadata: dict = {}
    poster = _safe_http_url(_image_url(node.get("image")))
    if poster:
        metadata["poster"] = poster
    description = _clean_text(node.get("description"))
    if description:
        metadata["description"] = description
    director = _person_name(node.get("director"))
    if director:
        metadata["director"] = director
    duration = normalize_duration(node.get("duration"))
    if duration:
        metadata["duration"] = duration
    genres = normalize_genres(node.get("genre"))
    if genres:
        metadata["genres"] = genres
    year = _year_from_dates(node)
    if year:
        metadata["year"] = year
    return metadata


def extract_movie_metadata(html: str) -> dict:
    """Estrae i metadati del primo nodo `Movie` dai blocchi JSON-LD della pagina film.

    Ritorna solo le chiavi valorizzate: `poster`, `description`, `director`,
    `duration` ("N min"), `genres`, `year`. Pagina senza Movie o malformata → `{}`.
    """
    for payload in _iter_ld_payloads(html):
        for node in _iter_ld_nodes(payload):
            if _is_movie_node(node):
                return _movie_metadata_from_node(node)
    return {}


def local_start(event: dict) -> datetime | None:
    """Converte `startDate` (ISO, UTC) nell'orario locale di Europe/Rome.

    CineMap scrive UTC con lo `Z` finale: senza conversione un film delle 20:30
    comparirebbe alle 19:30. Un timestamp senza fuso (che il sito non emette oggi)
    viene trattato come ora locale, con un warning: meglio un orario da verificare
    che una sala vuota per un cambio di formato.
    """
    raw = event.get("startDate")
    if not isinstance(raw, str) or not raw:
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        logger.warning("CineMap: startDate non valida %r", raw)
        return None
    if parsed.tzinfo is None:
        logger.warning("CineMap: startDate senza fuso %r, la tratto come ora locale", raw)
        return parsed.replace(tzinfo=_ROME)
    return parsed.astimezone(_ROME)


def language_label(event: dict) -> str | None:
    """Etichetta di lingua per la UI a partire da `inLanguage`.

    I codici sconosciuti vengono mostrati in maiuscolo invece di essere scartati:
    meglio una sigla (`FR`) che una sessione persa.
    """
    code = event.get("inLanguage")
    if not isinstance(code, str) or not code.strip():
        return None
    normalized = code.strip().lower()
    if normalized in _LANGUAGE_LABELS:
        return _LANGUAGE_LABELS[normalized]
    return normalized.upper()


def _safe_http_url(value: object) -> str | None:
    """Accetta solo URL http(s) assoluti: il JSON-LD è un confine non fidato.

    `source_url` diventa `buy_url` nel DB e l'app lo apre con `Linking.openURL`:
    uno schema diverso (`javascript:`, `data:`) o un URL relativo sarebbe un link
    rotto o pericoloso, quindi si scarta invece di propagarlo.
    """
    if not isinstance(value, str) or not value:
        return None
    parsed = urlparse(value)
    if parsed.scheme.lower() not in _ALLOWED_URL_SCHEMES or not parsed.netloc:
        logger.warning("CineMap: URL scartato %r", value)
        return None
    return value


def _event_source_url(event: dict) -> str | None:
    """URL stabile della scheda film su CineMap.

    Non si usa `offers.url`: è l'URL della *singola* sessione e `_consolidate_showings`
    tiene un solo `source_url` per riga (data + lingua), quindi un film con due orari
    mostrerebbe il link della prima proiezione anche per la seconda. La pagina film è
    stabile e da lì si arriva alla prenotazione ufficiale.
    """
    work = event.get("workPresented")
    if isinstance(work, dict):
        url = _safe_http_url(work.get("@id"))
        if url:
            return url
    offers = event.get("offers")
    if isinstance(offers, dict):
        return _safe_http_url(offers.get("url"))
    return None


def events_to_films(
    events: list[dict],
    cinema_name: str,
    cinema_slug: str,
    dates: list[str],
) -> list[Film]:
    """Raggruppa gli eventi in Film con un Showing per sessione, filtrando la finestra.

    Dedup su (titolo, orario di inizio): le due pagine (oggi e settimana) possono
    sovrapporsi e un evento ripetuto non deve contare due volte. Gli eventi fuori
    dalle date richieste si scartano: la pagina settimanale copre anche giorni che
    non servono a questa run.
    """
    window = set(dates)
    showings_by_title: dict[str, list[Showing]] = {}
    seen: set[tuple[str, str, str]] = set()

    for event in events:
        title = str(event.get("name") or "").strip()
        start = local_start(event)
        if not title or start is None:
            continue
        date = start.strftime("%Y-%m-%d")
        if date not in window:
            continue
        language = language_label(event)
        # La lingua entra nella chiave: in un multiplex lo stesso film può iniziare
        # allo stesso minuto in italiano e in versione originale, su due sale diverse.
        key = (title, start.isoformat(), language or "")
        if key in seen:
            continue
        seen.add(key)
        showings_by_title.setdefault(title, []).append(
            Showing(
                cinema=cinema_name,
                cinema_slug=cinema_slug,
                date=date,
                times=[start.strftime("%H:%M")],
                source_url=_event_source_url(event),
                language=language,
            )
        )

    return [
        Film(
            title=title,
            title_normalized=normalize_title(title),
            present_in=showings,
        )
        for title, showings in showings_by_title.items()
    ]


def _fetch_events(session: requests.Session, url: str) -> list[dict]:
    """GET di una pagina CineMap e parsing dei suoi ScreeningEvent."""
    response = retry_request("get", url, session, label="CINEMAP")
    return extract_screening_events(response.text)


def _fetch_events_leniently(
    session: requests.Session,
    url: str,
    errors: list | None = None,
    cinema_name: str = "",
) -> list[dict]:
    """Come `_fetch_events`, ma una pagina che fallisce non azzera quelle già lette.

    Se il blocco settimanale risponde 500 o va in timeout, i film di oggi sono già in
    mano: meglio una sala coperta per un giorno che una sala sparita per un errore di rete.
    Il chiamante può passare `errors` per rendere l'errore visibile in `errors.json`
    (i connettori a fonte indiretta lo fanno: la sala non ha un altro modo di segnalare).
    """
    try:
        return _fetch_events(session, url)
    except Exception as exc:
        logger.warning("CineMap: richiesta fallita per %s: %s", url, exc)
        if errors is not None:
            errors.append(make_error(cinema_name or "CineMap", exc, "scrape", url=url))
        return []


def _covered_dates(events: list[dict]) -> set[str]:
    """Date locali (YYYY-MM-DD) coperte dagli eventi raccolti finora."""
    return {start.strftime("%Y-%m-%d") for start in (local_start(e) for e in events) if start is not None}


# Cache per slug: la pagina film è la stessa per Terni e Corciano (cambia solo il
# segmento città nell'URL), quindi la seconda sala non rifà la richiesta.
_MOVIE_CACHE: dict[str, dict] = {}


def clear_movie_cache() -> None:
    """Svuota la cache dei metadati film (isolamento nei test)."""
    _MOVIE_CACHE.clear()


def _is_cinemap_film_page(url: str) -> bool:
    """True se l'URL è una scheda film CineMap (host esatto o suo sottodominio)."""
    host = (urlparse(url).hostname or "").lower()
    return host == _CINEMAP_HOST or host.endswith("." + _CINEMAP_HOST)


def _movie_slug(url: str) -> str | None:
    """Slug del film: ultimo segmento del path, senza query, in minuscolo."""
    segments = [segment for segment in urlparse(url).path.split("/") if segment]
    if not segments:
        return None
    return segments[-1].lower()


def _apply_movie_metadata(film: Film, metadata: dict) -> None:
    """Riempe solo i campi ancora vuoti: il dato della sala non viene sovrascritto."""
    if not film.source_poster and metadata.get("poster"):
        film.source_poster = metadata["poster"]
    if not film.description and metadata.get("description"):
        film.description = metadata["description"]
    if not film.genres and metadata.get("genres"):
        film.genres = list(metadata["genres"])
    if not film.director and metadata.get("director"):
        film.director = metadata["director"]
    if not film.duration and metadata.get("duration"):
        film.duration = metadata["duration"]
    if film.year is None and metadata.get("year"):
        film.year = metadata["year"]


def _fetch_movie_page(session: requests.Session, url: str):
    """GET della scheda film con pausa e un retry dedicato sul 403 di Cloudflare.

    Il 403 sulle schede film è intermittente e legato alla raffica, non al singolo
    URL: `retry_request` lo tratta come blocco permanente, quindi il retry breve
    vive qui. Gli altri errori risalgono al chiamante, che li logga e prosegue.
    """
    last_exc: Exception | None = None
    for attempt in range(2):
        time.sleep(_MOVIE_PAGE_DELAY_SECONDS)
        try:
            return retry_request("get", url, session, label="CINEMAP")
        except requests.HTTPError as exc:
            last_exc = exc
            if attempt == 0 and exc.response is not None and exc.response.status_code == 403:
                logger.warning("CineMap: 403 sulla scheda film, riprovo tra 3s: %s", url)
                time.sleep(_MOVIE_PAGE_403_RETRY_DELAY_SECONDS)
                continue
            raise
    raise last_exc if last_exc else RuntimeError(f"CineMap: scheda film non leggibile {url}")


def enrich_films_with_movie_pages(session: requests.Session, films: list[Film]) -> None:
    """Arricchisce i Film con i metadati della pagina film CineMap (JSON-LD `Movie`).

    Una richiesta per slug, poi cache di modulo condivisa fra Terni e Corciano. Un
    errore di rete o di parsing di una pagina è non fatale: si logga e si prosegue.
    """
    for film in films:
        source_url = film.present_in[0].source_url if film.present_in else None
        url = _safe_http_url(source_url)
        slug = _movie_slug(url) if url else None
        if not url or not slug or not _is_cinemap_film_page(url):
            continue
        if slug not in _MOVIE_CACHE:
            try:
                response = _fetch_movie_page(session, url)
            except Exception as exc:
                logger.warning("CineMap: pagina film non leggibile %s: %s", url, exc)
                continue
            metadata = extract_movie_metadata(response.text)
            # Una pagina 200 senza `Movie` (restyling, errore, challenge) non è un
            # risultato: in `--loop` il processo resta vivo e non va cachata, o il
            # film resterebbe senza metadati per tutta la vita del processo.
            if not metadata:
                continue
            _MOVIE_CACHE[slug] = metadata
        _apply_movie_metadata(film, _MOVIE_CACHE[slug])


def scrape_cinemap(
    session: requests.Session,
    cinema_url: str,
    cinema_name: str,
    cinema_slug: str,
    dates: list[str],
    errors: list | None = None,
) -> list[Film]:
    """Raccoglie la programmazione della finestra `dates` con una pagina «oggi» e i blocchi.

    La pagina nuda copre solo oggi; ogni pagina con `?date=` copre il blocco lun–dom che
    contiene quella data. Il ciclo chiede quindi la **prima** data ancora scoperta: con una
    finestra di otto giorni bastano al massimo due blocchi, e un blocco che non aggiunge
    nulla interrompe il giro (niente richieste ripetute sulla stessa settimana).

    `errors`, se passato, raccoglie gli errori di rete delle pagine: utile alle sale che
    usano CineMap come fonte indiretta e non hanno altro canale di segnalazione.
    """
    if not cinema_url:
        return []

    events = _fetch_events_leniently(session, cinema_url, errors=errors, cinema_name=cinema_name)
    for _ in range(_BLOCK_FETCH_LIMIT):
        missing = [date for date in dates if date not in _covered_dates(events)]
        if not missing:
            break
        before = _covered_dates(events)
        block = _fetch_events_leniently(
            session,
            f"{cinema_url}?{_WEEK_QUERY_PARAM}={missing[0]}",
            errors=errors,
            cinema_name=cinema_name,
        )
        if not block:
            break
        events.extend(block)
        if _covered_dates(events) == before:
            logger.warning("CineMap: il blocco per %s non ha aggiunto date, mi fermo", missing[0])
            break

    films = events_to_films(events, cinema_name, cinema_slug, dates)
    enrich_films_with_movie_pages(session, films)
    return films

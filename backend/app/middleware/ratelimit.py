"""Rate limit per IP in memoria, senza dipendenze FastAPI.

Limiti accettati dal brief (B8):
- la finestra vive nel processo: al riavvio le chiavi ripartono vuote;
- la chiave è l'IP del peer diretto. Dietro un proxy nostro il peer sarebbe il
  proxy e tutti gli utenti finirebbero nello stesso secchio: per questo
  `app.state.trusted_proxies` elenca esplicitamente le reti dei proxy fidati
  (default vuoto = nessuno fidato). Solo se il peer è in elenco si guardano gli
  header del proxy. Se il deployment ha un header esplicito
  (`app.state.client_ip_header`, es. `fly-client-ip`), si legge quello: il client
  non può sceglierlo e vale anche dove l'ultimo `X-Forwarded-For` è l'IP
  condiviso del proxy (Fly). Se quell'header manca o non è un IP si ricade su
  `X-Forwarded-For` e si prende da destra il primo hop non fidato, cioè l'IP che
  il proxy ha visto. Con peer non fidato gli header sono spoofabili e vengono
  ignorati. Senza client la chiave è "unknown".

I budget sono due, entrambi in `app.state`: `rate_limiter` per le API e
`poster_rate_limiter` per il proxy locandine, così una pagina con molte
locandine non consuma le richieste delle API. Il lifespan li ricrea a ogni
startup, così i test possono sostituirli con un limiter piccolo senza toccare
la configurazione globale.
"""

from collections import deque
from collections.abc import Callable, Iterable
import ipaddress
from math import ceil
import time

from starlette.requests import Request
from starlette.responses import JSONResponse

_IPNetwork = ipaddress.IPv4Network | ipaddress.IPv6Network

# Path esenti da ogni budget: la liveness probe del monitoraggio.
_EXEMPT_PATHS = ("/health",)
# Prefisso del proxy locandine: budget dedicato, non quello delle API.
_POSTER_PATH_PREFIX = "/api/v1/img/"


class RateLimiter:
    """Finestra scorrevole in memoria per chiave.

    `clock` è iniettabile per non usare sleep nei test. Le operazioni sul deque
    sono atomiche nel processo; il limiter non è pensato per più worker (in
    memoria = una finestra per processo).
    """

    def __init__(
        self,
        limit: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if limit < 1:
            raise ValueError("limit deve essere >= 1")
        if window_seconds <= 0:
            raise ValueError("window_seconds deve essere > 0")
        self.limit = limit
        self.window_seconds = window_seconds
        self._clock = clock
        self._requests: dict[str, deque[float]] = {}

    def check(self, key: str) -> tuple[bool, int]:
        """Registra un hit per la chiave e dice se è ammesso.

        Se è rifiutato, il secondo valore è `retry_after` in secondi interi,
        sempre >= 1: il tempo che deve passare prima che la richiesta più
        vecchia esca dalla finestra.
        """
        now = self._clock()
        cutoff = now - self.window_seconds
        self._prune(cutoff)

        timestamps = self._requests.setdefault(key, deque())
        if len(timestamps) < self.limit:
            timestamps.append(now)
            return True, 0

        retry_after = max(1, ceil(timestamps[0] - cutoff))
        return False, retry_after

    def _prune(self, cutoff: float) -> None:
        """Scarta gli hit scaduti e le chiavi rimaste vuote (la memoria non cresce senza limite)."""
        for key in list(self._requests):
            timestamps = self._requests[key]
            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()
            if not timestamps:
                del self._requests[key]


def _is_exempt(request: Request) -> bool:
    """Esente il preflight CORS (altrimenti il browser si blocca) e le sonde."""
    if request.method == "OPTIONS":
        return True
    return request.url.path in _EXEMPT_PATHS


def _is_trusted(host: str, networks: Iterable[_IPNetwork]) -> bool:
    """True se `host` è un IP dentro una delle reti fidate.

    Un host che non è un indirizzo (es. "testclient", "unknown") non è mai
    fidato: l'header resta ignorato, senza eccezioni.
    """
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    return any(address in network for network in networks)


def _client_key(
    request: Request,
    trusted_networks: Iterable[_IPNetwork] = (),
    client_ip_header: str = "",
) -> str:
    """Chiave del limiter: IP del client, "unknown" se assente.

    Il peer diretto conta da solo finché non è un proxy fidato: lì gli header
    sono scritti da noi. Con `client_ip_header` valorizzato si legge quell'header
    (case-insensitive) e, se contiene un IP valido, quello è la chiave: è il caso
    di Fly, dove l'ultimo `X-Forwarded-For` è l'IP condiviso del proxy. Se
    l'header manca o non è un IP si ricade sullo scan di `X-Forwarded-For`, da
    destra fino al primo hop non fidato (l'IP che il proxy ha visto). Se sono
    tutti fidati o l'header manca, resta il peer.
    """
    peer = request.client.host if request.client else "unknown"
    if not _is_trusted(peer, trusted_networks):
        return peer

    if client_ip_header:
        declared = request.headers.get(client_ip_header.lower())
        if declared:
            try:
                return str(ipaddress.ip_address(declared.strip()))
            except ValueError:
                # Header sporco: si ricade sullo scan XFF, mai un'eccezione nel
                # middleware per un valore che il client non dovrebbe controllare.
                pass

    forwarded_for = request.headers.get("x-forwarded-for")
    if not forwarded_for:
        return peer

    for raw_hop in reversed(forwarded_for.split(",")):
        hop = raw_hop.strip()
        if hop and not _is_trusted(hop, trusted_networks):
            return hop
    return peer


def _limiter_for(request: Request) -> RateLimiter | None:
    """Limiter del budget di competenza: dedicato per le locandine, API per il resto."""
    if request.url.path.startswith(_POSTER_PATH_PREFIX):
        return getattr(request.app.state, "poster_rate_limiter", None)
    return getattr(request.app.state, "rate_limiter", None)


async def rate_limit_middleware(request: Request, call_next):
    """Applica il limiter di competenza alla richiesta corrente.

    Sta dentro CORS (gli header CORS arrivano anche sul 429) e fuori da
    GZip/ETag (un rifiuto non deve costare hashing né compressione).
    """
    if _is_exempt(request):
        return await call_next(request)

    limiter = _limiter_for(request)
    if limiter is None:
        return await call_next(request)

    trusted_networks = getattr(request.app.state, "trusted_proxies", ())
    client_ip_header = getattr(request.app.state, "client_ip_header", "")
    allowed, retry_after = limiter.check(_client_key(request, trusted_networks, client_ip_header))
    if allowed:
        return await call_next(request)

    return JSONResponse(
        status_code=429,
        content={"detail": f"Troppe richieste: riprova tra {retry_after} secondi"},
        headers={"Retry-After": str(retry_after)},
    )

"""Rate limit per IP in memoria, senza dipendenze FastAPI.

Limiti accettati dal brief (B8):
- la finestra vive nel processo: al riavvio le chiavi ripartono vuote;
- la chiave è `request.client.host`. Dietro un proxy fidato servirebbe
  `X-Forwarded-For`, ma quell'header è spoofabile dal client: non lo si
  trusta di default. Si abilita solo quando il proxy è nostro e sovrascrive
  l'header (Caddy/Nginx configurato apposta). Senza client la chiave è "unknown".

La middleware legge `app.state.rate_limiter` a ogni richiesta: il lifespan la
ricrea a ogni startup, così i test possono sostituirla con un limiter piccolo
senza toccare la configurazione globale.
"""

from collections import deque
from collections.abc import Callable
from math import ceil
import time

from starlette.requests import Request
from starlette.responses import JSONResponse

# Path esenti dal budget: liveness probe del monitoraggio e proxy locandine
# (una pagina con 20 poster non deve consumare 20 richieste su 120).
_EXEMPT_PATHS = ("/health",)
_EXEMPT_PREFIXES = ("/api/v1/img/",)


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
    path = request.url.path
    return path in _EXEMPT_PATHS or path.startswith(_EXEMPT_PREFIXES)


def _client_key(request: Request) -> str:
    """Chiave del limiter: IP del client, "unknown" se assente."""
    return request.client.host if request.client else "unknown"


async def rate_limit_middleware(request: Request, call_next):
    """Applica il limiter in `app.state.rate_limiter` alla richiesta corrente.

    Sta dentro CORS (gli header CORS arrivano anche sul 429) e fuori da
    GZip/ETag (un rifiuto non deve costare hashing né compressione).
    """
    limiter: RateLimiter | None = getattr(request.app.state, "rate_limiter", None)
    if limiter is None or _is_exempt(request):
        return await call_next(request)

    allowed, retry_after = limiter.check(_client_key(request))
    if allowed:
        return await call_next(request)

    return JSONResponse(
        status_code=429,
        content={"detail": f"Troppe richieste: riprova tra {retry_after} secondi"},
        headers={"Retry-After": str(retry_after)},
    )

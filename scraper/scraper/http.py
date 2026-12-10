"""Shared HTTP helper: per-host rate limit, retry with exponential backoff, 403 non-retried."""

from collections.abc import Callable
import logging
import threading
import time
from urllib.parse import urlparse

import requests

from scraper.config import HOST_RATE_LIMIT_SECONDS, REQUEST_RETRY, REQUEST_TIMEOUT, RETRY_BACKOFF

logger = logging.getLogger(__name__)


class HostRateLimiter:
    """Spazia le richieste allo stesso host: 1 req/s condivisa tra i connettori.

    Il pacing è per host, non per connettore: due sale che puntano allo stesso
    dominio condividono la stessa coda. Il lock copre lettura e aggiornamento
    dello stato (e il sonno stesso), così due thread non prenotano lo stesso
    istante. `clock` e `sleep` sono iniettabili per i test con orologio finto.
    """

    def __init__(
        self,
        min_interval: float = HOST_RATE_LIMIT_SECONDS,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.min_interval = min_interval
        self._clock = clock
        self._sleep = sleep
        self._last_request: dict[str, float] = {}
        self._lock = threading.Lock()

    def wait(self, url: str) -> float:
        """Dorme il tempo che manca all'intervallo dell'host e ritorna i secondi dormiti.

        Host assente (URL relativo o malformato) e limite disattivato non
        producono attesa: in quei casi non c'è nulla da spaziare.
        """
        host = (urlparse(url).hostname or "").lower()
        if not host or self.min_interval <= 0:
            return 0.0
        with self._lock:
            last = self._last_request.get(host)
            delay = 0.0
            if last is not None:
                delay = self.min_interval - (self._clock() - last)
            if delay > 0:
                self._sleep(delay)
            # Timestamp dopo il sonno: l'orologio finto avanza di quanto dormito.
            self._last_request[host] = self._clock()
            return max(delay, 0.0)

    def reset(self) -> None:
        """Svuota lo stato degli host. Serve all'isolamento tra i test, non alla produzione."""
        with self._lock:
            self._last_request.clear()


# Unico limiter del processo: tutti i connettori passano di qui, quindi la coda
# per host è condivisa anche tra sale diverse sullo stesso dominio.
RATE_LIMITER = HostRateLimiter()


def retry_request(
    method: str,
    url: str,
    session: requests.Session,
    label: str = "",
    **kwargs,
) -> requests.Response:
    """Esegue una richiesta HTTP con rate limit per host, retry e backoff esponenziale.

    Fino a REQUEST_RETRY tentativi con attesa RETRY_BACKOFF^n tra l'uno e
    l'altro. Prima di ogni tentativo (anche i retry) passa dal limiter per
    host, così due connettori sullo stesso dominio condividono la coda.
    Eccezione: il 403 NON viene ritentato — è un blocco anti-bot permanente,
    insistere peggiora la reputazione del nostro IP.

    Args:
        method: nome del metodo della session ("get", "post").
        label: prefisso per i log, identifica il connettore chiamante.
    Raises:
        requests.HTTPError | requests.RequestException: l'ultima eccezione,
        se tutti i tentativi falliscono.
    """
    last_exc = None
    for attempt in range(1, REQUEST_RETRY + 1):
        RATE_LIMITER.wait(url)
        try:
            resp = getattr(session, method)(url, timeout=REQUEST_TIMEOUT, **kwargs)
            if resp.status_code == 403:
                logger.error("%s 403 Forbidden for %s — not retrying (permanent block)", label, url)
                resp.raise_for_status()  # raises and exits; line below never reached
            resp.raise_for_status()
            return resp
        except requests.HTTPError as exc:
            last_exc = exc
            if exc.response is not None and exc.response.status_code == 403:
                raise
            logger.warning("%s retry %d/%d for %s: %s", label, attempt, REQUEST_RETRY, url, exc)
            if attempt < REQUEST_RETRY:
                time.sleep(RETRY_BACKOFF**attempt)
        except requests.RequestException as exc:
            last_exc = exc
            logger.warning("%s retry %d/%d for %s: %s", label, attempt, REQUEST_RETRY, url, exc)
            if attempt < REQUEST_RETRY:
                time.sleep(RETRY_BACKOFF**attempt)
    raise last_exc

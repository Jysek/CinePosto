"""Connettore Cinema al Ridotto (Assisi): JSON-LD schema.org di `/programmazione/`.

Il sito `16noniassisi.it` pubblica un `@graph` con un nodo `MovieTheater` e una
manciata di `ScreeningEvent`, ciascuno con il `Movie` annidato in `workPresented`.
È la stessa forma della famiglia schema.org, quindi nessun parser dedicato:
l'adattatore scarica la pagina e delega a `extract_screening_events`, come
Cinema Esperia. Niente classi CSS del tema: il markup del WordPress può cambiare
senza rompere l'estrazione.

Il Ridotto è un cinema a rassegne, con due o tre serate a settimana: una settimana
senza eventi in finestra è un esito legittimo («nessuna programmazione osservata»),
non un errore. La trama sta sul nodo `ScreeningEvent` e non sul `Movie`: l'estrattore
condiviso legge solo il secondo, quindi qui non si fa un crawl aggiuntivo per
recuperarla.
"""

from __future__ import annotations

import logging

import requests

from scraper.config import (
    PROJECT_USER_AGENT,
    RIDOTTO_BASE_URL,
    RIDOTTO_NAME,
    RIDOTTO_SLUG,
    RIDOTTO_URL,
    get_week_dates,
)
from scraper.connectors.base import BaseConnector
from scraper.connectors.schema_org import extract_screening_events, filter_films_to_dates
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult

logger = logging.getLogger(__name__)


class CinemaRidottoAssisiConnector(BaseConnector):
    """Connettore sottile: una GET sulla programmazione, parsing delegato a schema.org."""

    @property
    def cinema_name(self) -> str:
        """Nome pubblico del cinema (da config)."""
        return RIDOTTO_NAME

    @property
    def cinema_slug(self) -> str:
        """Slug stabile del cinema (da config)."""
        return RIDOTTO_SLUG

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Estrae i film della pagina programmazione e li filtra per data.

        Gli errori di rete/parsing non sollevano: finiscono in `ScrapeResult.errors`
        così una fonte rotta non blocca la run complessiva.
        """
        target_dates = dates or get_week_dates()
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            page_html = retry_request("get", RIDOTTO_URL, session, label="RIDOTTO").text
            films = self._extract(page_html)
        except Exception as exc:
            logger.error("Ridotto scrape failed: %s", exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "scrape", url=RIDOTTO_URL))
            return ScrapeResult(errors=errors)

        return ScrapeResult(films=filter_films_to_dates(films, target_dates), errors=errors)

    def _extract(self, page_html: str) -> list[Film]:
        """Delega all'estrattore condiviso, passando il contesto del cinema."""
        return extract_screening_events(
            page_html,
            RIDOTTO_BASE_URL,
            cinema=self.cinema_name,
            cinema_slug=self.cinema_slug,
        )

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """Metadati extra non necessari: il JSON-LD li porta già."""
        return None

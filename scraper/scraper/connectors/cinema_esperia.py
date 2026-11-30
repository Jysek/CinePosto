"""Connettore Cinema Esperia (Bastia Umbra): microdata schema.org della homepage.

Fonte primaria: la homepage (`cinemaesperiabastia.it`) espone 10 `ScreeningEvent`
in microdata con il `Movie` annidato in `workPresented`. Stesso markup della
famiglia schema.org, quindi nessun parser dedicato: l'adattatore scarica l'HTML
e delega a `SchemaOrgExtractor`.

La programmazione osservata il 2026-11-30 copriva due giorni (1-2 dicembre): il
filtro per data resta nel connettore tramite `filter_films_to_dates`.
"""

from __future__ import annotations

import logging

import requests

from scraper.config import (
    ESPERIA_BASE_URL,
    ESPERIA_NAME,
    ESPERIA_SLUG,
    ESPERIA_URL,
    PROJECT_USER_AGENT,
    get_week_dates,
)
from scraper.connectors.base import BaseConnector, fill_synopses_from_film_pages
from scraper.connectors.schema_org import extract_screening_events, filter_films_to_dates
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult

logger = logging.getLogger(__name__)


class CinemaEsperiaConnector(BaseConnector):
    """Connettore sottile: scarica la homepage e delega all'estrattore condiviso."""

    @property
    def cinema_name(self) -> str:
        """Nome pubblico del cinema (da config)."""
        return ESPERIA_NAME

    @property
    def cinema_slug(self) -> str:
        """Slug stabile del cinema (da config)."""
        return ESPERIA_SLUG

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Estrae la programmazione dalla homepage.

        Gli errori di rete/parsing non sollevano: finiscono in `ScrapeResult.errors`
        così una fonte rotta non blocca la run complessiva.
        """
        target_dates = dates or get_week_dates()
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            page_html = retry_request("get", ESPERIA_URL, session, label="ESPERIA").text
            films = self._extract(page_html)
        except Exception as exc:
            logger.error("Esperia scrape failed: %s", exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "scrape", url=ESPERIA_URL))
            return ScrapeResult(errors=errors)

        films = filter_films_to_dates(films, target_dates)
        # La home porta solo il one-liner: la trama vera sta nella pagina film.
        fill_synopses_from_film_pages(
            session,
            films,
            cinema_name=self.cinema_name,
            label="ESPERIA",
            base_url=ESPERIA_BASE_URL,
            errors=errors,
        )
        return ScrapeResult(films=films, errors=errors)

    def _extract(self, page_html: str) -> list[Film]:
        """Delega all'estrattore condiviso, passando il contesto del cinema."""
        return extract_screening_events(
            page_html,
            ESPERIA_BASE_URL,
            cinema=self.cinema_name,
            cinema_slug=self.cinema_slug,
        )

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """Metadati extra non necessari: la homepage li porta già."""
        return None

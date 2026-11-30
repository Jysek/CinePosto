"""Connettore Nuovo Cinema Caporali: microdata della homepage, una sola richiesta.

La homepage (`www.nuovocinemacaporali.it`) espone la settimana in **microdata
schema.org**: ogni cella giorno contiene uno o più `ScreeningEvent` con
`time[itemprop=startDate][datetime]` e `meta[itemprop=workPresented][content]`.
Il `Movie` è un antenato dello `ScreeningEvent` (con `name` nel link e `director`
in un `Person` annidato): è la terza variante già gestita da `SchemaOrgExtractor`,
quindi il connettore non duplica il parser.

Gli errori di rete/parsing non sollevano: finiscono in `ScrapeResult.errors`.
"""

from __future__ import annotations

import logging

import requests

from scraper.config import (
    CAPORALI_BASE_URL,
    CAPORALI_NAME,
    CAPORALI_SLUG,
    CAPORALI_URL,
    PROJECT_USER_AGENT,
    get_week_dates,
)
from scraper.connectors.base import BaseConnector
from scraper.connectors.schema_org import extract_screening_events, filter_films_to_dates
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, ScrapeResult

logger = logging.getLogger(__name__)


class NuovoCinemaCaporaliConnector(BaseConnector):
    """Connettore sottile: scarica la homepage e delega all'estrattore condiviso."""

    @property
    def cinema_name(self) -> str:
        """Nome pubblico del cinema (da config)."""
        return CAPORALI_NAME

    @property
    def cinema_slug(self) -> str:
        """Slug stabile del cinema (da config)."""
        return CAPORALI_SLUG

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Estrae gli `ScreeningEvent` della homepage e li filtra sulle date richieste."""
        target_dates = dates or get_week_dates()
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            page_html = retry_request("get", CAPORALI_URL, session, label="CAPORALI").text
            films = extract_screening_events(
                page_html,
                CAPORALI_BASE_URL,
                cinema=self.cinema_name,
                cinema_slug=self.cinema_slug,
            )
        except Exception as exc:
            logger.error("Caporali scrape failed: %s", exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "scrape", url=CAPORALI_URL))
            return ScrapeResult(errors=errors)

        return ScrapeResult(films=filter_films_to_dates(films, target_dates), errors=errors)

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """La homepage porta titolo e regia: nessun dettaglio da leggere."""
        return None

"""Connettore per le sale la cui unica fonte leggibile è CineMap.

Le sale di questo modulo non hanno un sito ufficiale utilizzabile (Pegasus: robots
`Disallow: /` e sito privato; Don Bosco: Google Sites senza dati strutturati;
Lucioli: DNS assente; Carpine: nessun sito). CineMap pubblica le stesse sessioni
come `ScreeningEvent` JSON-LD, quindi il connettore è un adattatore sottile sopra
`scrape_cinemap`: nessun parser duplicato, nessuna conversione di fuso rifatta.

La fonte indiretta è dichiarata nella docstring e nella scheda di ogni sala, come
richiesto dalla decisione Q2 del brief.
"""

from __future__ import annotations

import logging

import requests

from scraper.config import PROJECT_USER_AGENT, get_week_dates
from scraper.connectors.base import BaseConnector
from scraper.connectors.cinemap import scrape_cinemap
from scraper.errors import make_error
from scraper.models import CinemaError, ScrapeResult

logger = logging.getLogger(__name__)


class CineMapPrimaryConnector(BaseConnector):
    """Sala coperta con la scheda CineMap come fonte indiretta dichiarata.

    Il cinema è parametrizzato per istanza: ogni sottoclasse o istanza passa la
    propria scheda, il proprio nome e il proprio slug.
    """

    def __init__(self, cinema_url: str, name: str, slug: str, label: str = "CINEMAP") -> None:
        self._cinema_url = cinema_url
        self._name = name
        self._slug = slug
        self._label = label

    @property
    def cinema_name(self) -> str:
        """Nome pubblico della sala (dalla scheda del registro)."""
        return self._name

    @property
    def cinema_slug(self) -> str:
        """Slug stabile della sala (chiave in `CINEMA_LOCATIONS`)."""
        return self._slug

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Legge la programmazione dalla scheda CineMap, senza sollevare.

        Una scheda senza eventi nella finestra restituisce `[]`: è un esito
        legittimo («nessuna programmazione osservata»), non un errore.
        """
        target_dates = dates or get_week_dates()
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            films = scrape_cinemap(session, self._cinema_url, self._name, self._slug, target_dates, errors=errors)
        except Exception as exc:
            logger.error("%s: CineMap fallback failed: %s", self._name, exc, exc_info=True)
            errors.append(make_error(self._name, exc, "scrape", url=self._cinema_url))
            return ScrapeResult(errors=errors)

        return ScrapeResult(films=films, errors=errors)

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """I metadati arrivano già da `enrich_films_with_movie_pages`: niente extra."""
        return None

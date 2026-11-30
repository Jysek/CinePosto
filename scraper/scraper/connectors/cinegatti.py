"""Connettore famiglia CineGatti: Méliès e Sant'Angelo da un solo adattatore.

Le due sale condividono la piattaforma `cinegatti.it` e hanno una pagina per sala
(`/sale/cinema-melies/`, `/sale/cinema-sant-angelo/`): stesso tema, stesso markup
microdata `ScreeningEvent` + `Movie`. Non serve un parser dedicato, quindi il
connettore è parametrizzato su nome, slug e URL e delega a
`SchemaOrgExtractor` (vedi `schema_org.py`).

Gli URL `.asp` che CineMap indicava per queste sale rispondono `404`
(verificato il 2026-11-30): la fonte buona è solo la pagina `/sale/<slug>/`.

`scrape()` non solleva per errori di rete/parsing: finiscono in
`ScrapeResult.errors` così una fonte rotta non blocca le altre sale.
"""

from __future__ import annotations

import logging

import requests

from scraper.config import CINEGATTI_BASE_URL, PROJECT_USER_AGENT, get_week_dates
from scraper.connectors.base import BaseConnector, fill_synopses_from_film_pages
from scraper.connectors.schema_org import extract_screening_events, filter_films_to_dates
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult

logger = logging.getLogger(__name__)

# Etichetta comune nei log: le due sale si distinguono dal nome, non dal label.
_LABEL = "CINEGATTI"


class CineGattiConnector(BaseConnector):
    """Adattatore parametrizzato: una istanza per ogni sala della piattaforma.

    Args:
        name: nome pubblico della sala (es. "Nuovo Cinema Méliès").
        slug: slug stabile della sala, chiave in `CINEMA_LOCATIONS`.
        url: pagina `/sale/<slug>/` della sala.
    """

    def __init__(self, name: str, slug: str, url: str) -> None:
        self._name = name
        self._slug = slug
        self._url = url

    @property
    def cinema_name(self) -> str:
        """Nome pubblico della sala passato all'istanza."""
        return self._name

    @property
    def cinema_slug(self) -> str:
        """Slug della sala passato all'istanza."""
        return self._slug

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Estrae la programmazione della sala dalla sua pagina `/sale/<slug>/`.

        Gli errori di rete/parsing non sollevano: finiscono in `ScrapeResult.errors`.
        """
        target_dates = dates or get_week_dates()
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            page_html = retry_request("get", self._url, session, label=_LABEL).text
            films = self._extract(page_html)
        except Exception as exc:
            logger.error("%s scrape failed: %s", self._name, exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "scrape", url=self._url))
            return ScrapeResult(errors=errors)

        films = filter_films_to_dates(films, target_dates)
        # La pagina sala porta solo una nota o niente: la trama vera sta nella pagina film.
        fill_synopses_from_film_pages(
            session,
            films,
            cinema_name=self.cinema_name,
            label=_LABEL,
            base_url=CINEGATTI_BASE_URL,
            errors=errors,
        )
        return ScrapeResult(films=films, errors=errors)

    def _extract(self, page_html: str) -> list[Film]:
        """Delega all'estrattore condiviso, passando il contesto della sala."""
        return extract_screening_events(
            page_html,
            self._url,
            cinema=self.cinema_name,
            cinema_slug=self.cinema_slug,
        )

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """Metadati extra non necessari: la pagina sala porta già quelli del `Movie`."""
        return None

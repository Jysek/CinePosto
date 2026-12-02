"""Connettore Cityplex Politeama Lucioli (Terni): HTML del sito ufficiale.

`cinemapoliteamaterni.it` pubblica la programmazione in due passaggi:

- `index.php` elenca i film in cartellone, ognuno con un link
  `movie-detail.php?id=<id>&name=<titolo>`;
- la pagina di dettaglio porta titolo, categoria, durata, trama e una lista di
  proiezioni nella forma `GIO 26/11/2026 20:45` dentro `.turns_container .turn`.

Nessun JSON-LD né microdata: il parser è dedicato. La ricognizione del 2026-11-30
dichiarava il dominio `cinematernipoliteama.it` «DNS assente»: il dominio vero è
questo, quindi CineMap non è più la fonte primaria della sala.

Una GET per la pagina indice e una per ogni film in cartellone, con una pausa
breve fra le schede per non martellare il sito.
"""

from __future__ import annotations

from datetime import date
import logging
import re
import time

from bs4 import BeautifulSoup
import requests

from scraper.config import (
    LUCIOLI_BASE_URL,
    LUCIOLI_INDEX_URL,
    LUCIOLI_NAME,
    LUCIOLI_SLUG,
    PROJECT_USER_AGENT,
    get_week_dates,
)
from scraper.connectors.base import BaseConnector, _host_matches, safe_url
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult, Showing
from scraper.normalizer import normalize_title

logger = logging.getLogger(__name__)

_LABEL = "LUCIOLI"

# Pausa fra le schede film: ~10 richieste per run, un secondo di distanza basta
# a restare sotto la soglia di attenzione del sito senza allungare la pipeline.
DETAIL_PAUSE_SECONDS = 0.6

# «GIO 26/11/2026 20:45»: il giorno della settimana è decorativo, la data è
# esplicita. Il separatore orario può essere `:` o `.`.
_TURN_RE = re.compile(
    r"(\d{1,2})/(\d{1,2})/(\d{4})\s+(\d{1,2})[:.](\d{2})",
)
_QUOTES = "\"'“”«»"


def _clean(text: str) -> str:
    """Testo su una riga, senza spazi doppi."""
    return re.sub(r"\s+", " ", text.strip()).strip(_QUOTES).strip()


def parse_film_links(html: str, base_url: str) -> list[tuple[str, str]]:
    """Coppie (titolo, URL scheda) dei film in cartellone nella pagina indice.

    Le schede su un host diverso da quello del cinema vengono scartate: l'URL
    arriva dal markup della fonte, quindi è un confine non fidato e senza filtro
    farebbe partire richieste verso host arbitrari con lo UA del progetto.
    """
    soup = BeautifulSoup(html, "lxml")
    links: list[tuple[str, str]] = []
    seen: set[str] = set()
    for card in soup.select("div.movie"):
        link = card.select_one("a.movie-title[href]")
        if link is None:
            continue
        title = _clean(link.get_text(" ", strip=True))
        url = safe_url(str(link.get("href") or ""), base_url)
        if not title or url is None or url in seen:
            continue
        if not _host_matches(url, base_url):
            logger.warning("%s: scheda fuori dominio scartata: %s", LUCIOLI_NAME, url)
            continue
        seen.add(url)
        links.append((title, url))
    return links


def parse_detail(html: str, source_url: str, fallback_title: str | None = None) -> Film | None:
    """Film con le sole proiezioni delle date richieste, dalla pagina di dettaglio.

    Il filtro per data è applicato dal chiamante passando `dates`; qui si estrae
    tutto e si scarta ciò che non è una data valida o un orario valido.
    `fallback_title` è il titolo letto dall'indice: se la scheda non porta
    `.movie_title` il film non deve sparire senza traccia.
    """
    soup = BeautifulSoup(html, "lxml")
    title_node = soup.select_one(".movie_title")
    title = _clean(title_node.get_text(" ", strip=True)) if title_node is not None else ""
    if not title:
        title = _clean(fallback_title or "")
    if not title:
        return None

    description_node = soup.select_one(".movie_description")
    description = _clean(description_node.get_text(" ", strip=True)) if description_node is not None else None
    duration_node = soup.select_one(".movie_duration")
    duration = _clean(duration_node.get_text(" ", strip=True)) if duration_node is not None else None
    category_node = soup.select_one(".movie_category")
    genres = []
    if category_node is not None:
        category = _clean(category_node.get_text(" ", strip=True))
        if category:
            genres = [part.strip() for part in category.split(",") if part.strip()]
    image = soup.select_one("img.movie_image[src]")
    poster = safe_url(str(image.get("src")) if image is not None else None, LUCIOLI_BASE_URL)

    showings: dict[str, list[str]] = {}
    container = soup.select_one(".turns_container")
    if container is not None:
        for turn in container.select(".turn"):
            match = _TURN_RE.search(turn.get_text(" ", strip=True))
            if match is None:
                continue
            day, month, year, hour, minute = match.groups()
            try:
                iso = date(int(year), int(month), int(day)).isoformat()
            except ValueError:
                continue
            hour_int, minute_int = int(hour), int(minute)
            if hour_int > 23 or minute_int > 59:
                continue
            value = f"{hour_int:02d}:{minute_int:02d}"
            bucket = showings.setdefault(iso, [])
            if value not in bucket:
                bucket.append(value)

    if not showings:
        return None
    return Film(
        title=title,
        title_normalized=normalize_title(title),
        description=description,
        duration=duration,
        genres=genres,
        source_poster=poster,
        present_in=[
            Showing(
                cinema=LUCIOLI_NAME,
                cinema_slug=LUCIOLI_SLUG,
                date=iso,
                times=sorted(times),
                source_url=source_url,
            )
            for iso, times in sorted(showings.items())
        ],
    )


def filter_to_dates(film: Film, dates: list[str]) -> Film | None:
    """Copia del film con le sole date richieste; None se non ne resta nessuna."""
    wanted = set(dates)
    keep = [showing for showing in film.present_in if showing.date in wanted]
    if not keep:
        return None
    return Film(
        title=film.title,
        title_normalized=film.title_normalized,
        description=film.description,
        duration=film.duration,
        genres=film.genres,
        source_poster=film.source_poster,
        present_in=keep,
    )


class PoliteamaLucioliConnector(BaseConnector):
    """Cityplex Politeama Lucioli: indice film + una scheda per film."""

    @property
    def cinema_name(self) -> str:
        """Nome pubblico della sala (dalla scheda del registro)."""
        return LUCIOLI_NAME

    @property
    def cinema_slug(self) -> str:
        """Slug stabile della sala (chiave in `CINEMA_LOCATIONS`)."""
        return LUCIOLI_SLUG

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Legge indice e schede, senza sollevare: gli errori finiscono in `errors`."""
        target_dates = dates or get_week_dates()
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            index_html = retry_request("get", LUCIOLI_INDEX_URL, session, label=_LABEL).text
            links = parse_film_links(index_html, LUCIOLI_INDEX_URL)
        except Exception as exc:
            logger.error("%s index failed: %s", LUCIOLI_NAME, exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "scrape", url=LUCIOLI_INDEX_URL))
            return ScrapeResult(errors=errors)

        films: list[Film] = []
        for index, (title, url) in enumerate(links):
            if index:
                time.sleep(DETAIL_PAUSE_SECONDS)
            try:
                detail_html = retry_request("get", url, session, label=_LABEL).text
                film = parse_detail(detail_html, url, fallback_title=title)
            except Exception as exc:
                logger.warning("%s detail failed for %s: %s", LUCIOLI_NAME, url, exc)
                errors.append(make_error(self.cinema_name, exc, "detail", url=url))
                continue
            if film is None:
                continue
            filtered = filter_to_dates(film, target_dates)
            if filtered is not None:
                films.append(filtered)

        return ScrapeResult(films=films, errors=errors)

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """I metadati arrivano già dalla scheda letta durante lo scrape."""
        return None

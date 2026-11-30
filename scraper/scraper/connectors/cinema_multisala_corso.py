"""Connettore Multisala Corso (Orvieto): HTML CineTuscia, nessun dato strutturato.

Fonte primaria: `ferretticinema.it` non ha un sito proprio, è un iframe verso
`cinetusciavillage.it/mco` del circuito CineTuscia. La pagina `/mco` elenca i film
in programmazione con il link alla scheda; la scheda porta la tabella dei giorni
con gli orari. Nessun JSON-LD né microdata `schema.org`: il parser HTML è dedicato.

Una GET per la pagina `/mco` e una per ogni film in cartellone. Le date e gli orari
vengono dalla tabella della scheda, non dalla card della home (che mostra solo
«OGGI»). Una cella «CHIUSO» o «DA VENERDI' 27» non produce orari.
"""

from __future__ import annotations

import logging
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup
import requests

from scraper.config import (
    MULTISALA_CORSO_BASE_URL,
    MULTISALA_CORSO_NAME,
    MULTISALA_CORSO_SLUG,
    MULTISALA_CORSO_URL,
    PROJECT_USER_AGENT,
    get_week_dates,
)
from scraper.connectors.base import BaseConnector
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult, Showing
from scraper.normalizer import normalize_duration, normalize_genres, normalize_title

logger = logging.getLogger(__name__)

# Gli orari della tabella sono scritti «18.00 - 20.00»: separatore punto, non due
# punti. Altri testi della cella («CHIUSO», «DA VENERDI' 27») non hanno un orario
# e quindi non passano questa espressione.
_TIME_RE = re.compile(r"\b(\d{1,2})[.:](\d{2})\b")

# La nazione porta l'anno fra parentesi: «Italia (2026)».
_YEAR_RE = re.compile(r"\((\d{4})\)")


def extract_times(text: str) -> list[str]:
    """Orari `HH:MM` di una cella della tabella, scartando ore e minuti impossibili."""
    times: list[str] = []
    for hour, minute in _TIME_RE.findall(text):
        if int(hour) > 23 or int(minute) > 59:
            continue
        times.append(f"{int(hour):02d}:{minute}")
    return times


def parse_film_cards(html_text: str, base_url: str) -> list[tuple[str, str]]:
    """Coppie (titolo, URL scheda) dei film in cartellone nella pagina `/mco`."""
    soup = BeautifulSoup(html_text, "lxml")
    cards: list[tuple[str, str]] = []
    seen: set[str] = set()
    for card in soup.select("div.view-filmday div.view-content > div.views-row"):
        link = card.select_one(".views-field-title a[href]")
        if link is None:
            continue
        title = link.get_text(" ", strip=True)
        href = str(link.get("href") or "")
        if not title or not href:
            continue
        url = urljoin(base_url, href)
        if url in seen:
            continue
        seen.add(url)
        cards.append((title, url))
    return cards


def parse_schedule(html_text: str) -> dict[str, list[str]]:
    """Mappa `YYYY-MM-DD` → orari, dalla tabella della scheda film.

    La data arriva dall'attributo `content` dello `span.date-display-single`
    (ISO completo): è più stabile della stringa «Sabato 28 Novembre». Le righe
    senza orari («CHIUSO», «DA VENERDI' 27») vengono saltate.
    """
    soup = BeautifulSoup(html_text, "lxml")
    schedule: dict[str, list[str]] = {}
    for row in soup.select(".view-display-id-pp_film_prog table tr"):
        date_el = row.select_one("[property='dc:date'][content]")
        times_el = row.select_one(".views-field-field-orari")
        if date_el is None or times_el is None:
            continue
        date = str(date_el.get("content") or "")[:10]
        times = extract_times(times_el.get_text(" ", strip=True))
        if len(date) != 10 or not times:
            continue
        schedule.setdefault(date, []).extend(times)
    return {date: sorted(set(times)) for date, times in schedule.items()}


def parse_film_details(html_text: str) -> dict:
    """Metadati della scheda film (titolo, poster, trama, regia, durata, generi, anno).

    Ritorna solo le chiavi valorizzate; i campi sono etichettati in italiano, quindi
    si leggono dal testo del `views-label` e non dalla classe CSS del tema.
    """
    soup = BeautifulSoup(html_text, "lxml")
    details: dict = {}

    title = soup.select_one("h1.page-title")
    if title:
        details["title"] = title.get_text(" ", strip=True)

    poster = soup.select_one("div.film-loc img[src]")
    if poster is not None:
        details["source_poster"] = str(poster.get("src"))

    synopsis = soup.select_one(".views-field-body-1.sinossi .field-content")
    if synopsis:
        details["description"] = synopsis.get_text(" ", strip=True)

    fields: dict[str, str] = {}
    for field in soup.select(".view-display-id-pp_film_info h4"):
        label = field.select_one(".views-label")
        value = field.select_one(".field-content")
        if label is not None and value is not None:
            fields[label.get_text(" ", strip=True).lower()] = value.get_text(" ", strip=True)

    if fields.get("regia"):
        details["director"] = fields["regia"]
    genres = normalize_genres(fields.get("genere"))
    if genres:
        details["genres"] = genres
    duration = normalize_duration(fields.get("durata"))
    if duration:
        details["duration"] = duration
    year = _YEAR_RE.search(fields.get("nazione", ""))
    if year:
        details["year"] = int(year.group(1))
    return details


class MultisalaCorsoConnector(BaseConnector):
    """Connettore dedicato: la home elenca i film, la scheda porta giorni e orari."""

    @property
    def cinema_name(self) -> str:
        """Nome pubblico del cinema (da config)."""
        return MULTISALA_CORSO_NAME

    @property
    def cinema_slug(self) -> str:
        """Slug stabile del cinema (da config)."""
        return MULTISALA_CORSO_SLUG

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Raccoglie la programmazione della finestra `dates`, senza sollevare.

        Un errore sulla home chiude la sala con una voce in `errors`; un errore su
        una singola scheda film è non fatale (warning + voce) e le altre sale
        restano. Una settimana senza orari produce `[]`: è «nessuna programmazione
        osservata», non un errore.
        """
        target_dates = dates or get_week_dates()
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            home_html = retry_request("get", MULTISALA_CORSO_URL, session, label="CORSO").text
            cards = parse_film_cards(home_html, MULTISALA_CORSO_BASE_URL)
        except Exception as exc:
            logger.error("Corso scrape failed: %s", exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "scrape", url=MULTISALA_CORSO_URL))
            return ScrapeResult(errors=errors)

        films: list[Film] = []
        for card_title, film_url in cards:
            try:
                page_html = retry_request("get", film_url, session, label="CORSO").text
            except Exception as exc:
                logger.warning("Corso: scheda film non leggibile %s: %s", film_url, exc)
                errors.append(make_error(self.cinema_name, exc, "detail", url=film_url))
                continue
            film = self._film_from_page(page_html, card_title, film_url, target_dates)
            if film is not None:
                films.append(film)

        return ScrapeResult(films=films, errors=errors)

    def _film_from_page(
        self,
        page_html: str,
        fallback_title: str,
        film_url: str,
        target_dates: list[str],
    ) -> Film | None:
        """Film con gli spettacoli nelle date richieste, oppure None se non ne ha."""
        details = parse_film_details(page_html)
        schedule = parse_schedule(page_html)
        title = details.pop("title", "") or fallback_title
        showings = [
            Showing(
                cinema=self.cinema_name,
                cinema_slug=self.cinema_slug,
                date=date,
                times=schedule[date],
                source_url=film_url,
            )
            for date in target_dates
            if date in schedule
        ]
        if not showings:
            return None
        return Film(
            title=title,
            title_normalized=normalize_title(title),
            present_in=showings,
            source_poster=details.get("source_poster"),
            description=details.get("description"),
            genres=details.get("genres") or [],
            director=details.get("director"),
            duration=details.get("duration"),
            year=details.get("year"),
        )

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """La scheda film è già letta in `scrape()`: niente richieste extra."""
        return None

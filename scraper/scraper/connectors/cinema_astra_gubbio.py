"""Connettore Cinema Astra (Gubbio): orari della settimana nella homepage WordPress.

Il sito `www.cinemaastra.com` è WordPress con tema `specto`: la homepage espone una
tab per ogni giorno della settimana (`Lun 23` … `Dom 29`) e, dentro ogni tab, le
schede film con gli orari raggruppati per giorno (`li.fri-time`, `li.sat-time`, …).
Non c'è JSON-LD né microdata con gli spettacoli: gli orari sono testo dentro
`ul.show-times`.

Scelte del parser:

- il giorno si ricava dal **nome del prefisso della classe** (`fri-time`), non dal
  contenitore `div#Fri`: la stessa scheda ripete tutti gli orari della settimana e
  il contenitore è solo la vista attiva del tab;
- l'anno non è scritto nella pagina: la data del primo tab (lunedì, con giorno del
  mese) viene risolta sul mese più vicino a `today`, così il rollover di mese e
  anno funziona senza valori cablati;
- le schede film sono deduplicate per titolo: la homepage le ripete una volta per
  ogni tab in cui il film ha spettacoli.

La pagina `/movies/<slug>/` contiene la scheda del film ma non serve alla pipeline:
titolo, trama, poster, durata e genere sono già nella homepage. Una sola GET per
run. Gli errori di rete/parsing non sollevano: finiscono in `ScrapeResult.errors`.
"""

from __future__ import annotations

from datetime import date, timedelta
import logging
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup
import requests

from scraper.config import (
    ASTRA_GUBBIO_BASE_URL,
    ASTRA_GUBBIO_NAME,
    ASTRA_GUBBIO_SLUG,
    ASTRA_GUBBIO_URL,
    PROJECT_USER_AGENT,
    get_week_dates,
)
from scraper.connectors.base import BaseConnector
from scraper.connectors.schema_org import filter_films_to_dates
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult, Showing
from scraper.normalizer import normalize_duration, normalize_genres, normalize_title

logger = logging.getLogger(__name__)

# Ordine dei tab della homepage: lunedì → domenica.
_DAY_IDS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

# Prefisso della classe `li.<day>-time` → id del tab.
_PREFIX_TO_DAY_ID = {
    "mon": "Mon",
    "tue": "Tue",
    "wed": "Wed",
    "thu": "Thu",
    "fri": "Fri",
    "sat": "Sat",
    "sun": "Sun",
}

_TIME_CLASS_RE = re.compile(r"^(mon|tue|wed|thu|fri|sat|sun)-time$", re.IGNORECASE)
_DAY_NUMBER_RE = re.compile(r"\b(\d{1,2})\b")
_TIME_RE = re.compile(r"^(\d{1,2})[:.](\d{2})$")
_DURATION_RE = re.compile(r"(\d{1,3})\s*min", re.IGNORECASE)


class CinemaAstraGubbioConnector(BaseConnector):
    """Connettore a una richiesta: homepage → Film con date e orari della settimana."""

    @property
    def cinema_name(self) -> str:
        """Nome pubblico del cinema (da config)."""
        return ASTRA_GUBBIO_NAME

    @property
    def cinema_slug(self) -> str:
        """Slug stabile del cinema (da config)."""
        return ASTRA_GUBBIO_SLUG

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Legge la homepage e filtra gli spettacoli sulle date richieste.

        Gli errori di rete/parsing non sollevano: la homepage irraggiungibile
        chiude la run con un errore `scrape`; una scheda film malformata viene
        registrata come errore `parse` e le altre proseguono.
        """
        target_dates = dates or get_week_dates()
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            page_html = retry_request("get", ASTRA_GUBBIO_URL, session, label="ASTRA_GUBBIO").text
            soup = BeautifulSoup(page_html, "lxml")
            week_dates = _week_dates_from_home(soup, today)
        except Exception as exc:
            logger.error("Astra Gubbio scrape failed: %s", exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "scrape", url=ASTRA_GUBBIO_URL))
            return ScrapeResult(errors=errors)

        films = _parse_films(soup, week_dates, self.cinema_name, self.cinema_slug, errors)
        return ScrapeResult(films=filter_films_to_dates(films, target_dates), errors=errors)

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """I metadati utili sono già nella homepage: nessun dettaglio da leggere."""
        return None


def _week_dates_from_home(soup: BeautifulSoup, today: str) -> dict[str, str]:
    """Mappa `Mon`…`Sun` → data ISO della settimana mostrata nei tab.

    Il giorno del mese è l'unico dato assoluto nella pagina; il mese e l'anno si
    scelgono prendendo il lunedì più vicino a `today` con quel giorno del mese.
    Restituisce `{}` se i tab non ci sono: il connettore chiude con zero film.
    """
    day_numbers: dict[str, int] = {}
    for anchor in soup.select(".fw-tabs.movies > ul > li > a[href^='#']"):
        day_id = anchor.get("href", "").lstrip("#")
        match = _DAY_NUMBER_RE.search(anchor.get_text(" ", strip=True))
        if day_id in _DAY_IDS and match:
            day_numbers[day_id] = int(match.group(1))

    if "Mon" not in day_numbers:
        return {}

    monday = _nearest_monday(day_numbers["Mon"], _parse_today(today))
    return {
        day_id: (monday + timedelta(days=offset)).isoformat()
        for offset, day_id in enumerate(_DAY_IDS)
        if day_id in day_numbers
    }


def _nearest_monday(day: int, reference: date) -> date:
    """Data di lunedì con quel giorno del mese, nel mese più vicino a `reference`."""
    candidates: list[date] = []
    for month_offset in (-1, 0, 1):
        year, month = _shift_month(reference.year, reference.month, month_offset)
        try:
            candidate = date(year, month, day)
        except ValueError:
            continue
        if candidate.weekday() == 0:
            candidates.append(candidate)
    if not candidates:
        return reference - timedelta(days=reference.weekday())
    return min(candidates, key=lambda candidate: abs((candidate - reference).days))


def _shift_month(year: int, month: int, offset: int) -> tuple[int, int]:
    """Sposta (anno, mese) di `offset` mesi, con rollover su dicembre/gennaio."""
    index = year * 12 + (month - 1) + offset
    return index // 12, index % 12 + 1


def _parse_today(today: str) -> date:
    """Data di riferimento; un `today` malformato non deve far fallire il connettore."""
    try:
        return date.fromisoformat(today)
    except ValueError:
        logger.warning("Astra Gubbio: today non ISO (%r), uso la data corrente", today)
        return date.today()


def _parse_films(
    soup: BeautifulSoup,
    week_dates: dict[str, str],
    cinema_name: str,
    cinema_slug: str,
    errors: list[CinemaError],
) -> list[Film]:
    """Trasforma le schede film della homepage in `Film` deduplicati per titolo."""
    by_title: dict[str, Film] = {}
    for row in soup.select("div.fw-tabs.movies div.row.movie-tabs"):
        try:
            film = _parse_row(row, week_dates, cinema_name, cinema_slug)
        except Exception as exc:
            logger.warning("Astra Gubbio: scheda film non parsabile: %s", exc)
            errors.append(make_error(cinema_name, exc, "parse", url=ASTRA_GUBBIO_URL))
            continue
        if film is not None:
            _merge_film(by_title, film)
    return list(by_title.values())


def _parse_row(row, week_dates: dict[str, str], cinema_name: str, cinema_slug: str) -> Film | None:
    """Estrae un `Film` da una scheda `.movie-tabs`; None se manca il titolo."""
    title_el = row.select_one("h3")
    title = title_el.get_text(" ", strip=True) if title_el is not None else ""
    if not title:
        return None
    key = normalize_title(title)
    if not key:
        return None

    showings = _showings_from_row(row, week_dates, cinema_name, cinema_slug)
    if not showings:
        return None

    return Film(
        title=title,
        title_normalized=key,
        present_in=showings,
        source_poster=_poster_url(row),
        description=_description(row),
        genres=normalize_genres(_genre_text(row)),
        duration=_duration(row),
    )


def _showings_from_row(row, week_dates: dict[str, str], cinema_name: str, cinema_slug: str) -> list[Showing]:
    """Un `Showing` per ogni `li.<day>-time` con almeno un orario valido."""
    source_url = _film_url(row)
    by_date: dict[str, list[str]] = {}
    for item in row.select("ul.show-times li"):
        day_id = _day_id_from_classes(item.get("class") or [])
        showing_date = week_dates.get(day_id) if day_id else None
        if not showing_date:
            continue
        times = [
            time
            for time in (_normalize_time(span.get_text(" ", strip=True)) for span in item.select("span.time"))
            if time
        ]
        if times:
            by_date.setdefault(showing_date, []).extend(times)

    return [
        Showing(
            cinema=cinema_name,
            cinema_slug=cinema_slug,
            date=showing_date,
            times=sorted(set(times)),
            source_url=source_url,
        )
        for showing_date, times in sorted(by_date.items())
    ]


def _day_id_from_classes(classes: list[str]) -> str | None:
    """`["fri-time", "time-wrap"]` → `"Fri"`."""
    for class_name in classes:
        match = _TIME_CLASS_RE.match(class_name)
        if match:
            return _PREFIX_TO_DAY_ID[match.group(1).lower()]
    return None


def _normalize_time(text: str) -> str | None:
    """`21:00`, `16.30` → `HH:MM`; None se non è un orario plausibile."""
    match = _TIME_RE.match(text.strip())
    if match is None:
        return None
    hours, minutes = int(match.group(1)), int(match.group(2))
    if hours > 23 or minutes > 59:
        return None
    return f"{hours:02d}:{minutes:02d}"


def _film_url(row) -> str | None:
    anchor = row.select_one("a[href*='/movies/']")
    href = anchor.get("href") if anchor is not None else None
    return urljoin(ASTRA_GUBBIO_BASE_URL + "/", str(href)) if href else None


def _poster_url(row) -> str | None:
    image = row.select_one("img[src]")
    src = image.get("src") if image is not None else None
    return urljoin(ASTRA_GUBBIO_BASE_URL + "/", str(src)) if src else None


def _description(row) -> str | None:
    for paragraph in row.select("p"):
        if paragraph.select_one("a.arrow-button") is not None:
            continue
        text = paragraph.get_text(" ", strip=True)
        if text:
            return text
    return None


def _genre_text(row) -> str | None:
    genre = row.select_one("span.title")
    return genre.get_text(" ", strip=True) if genre is not None else None


def _duration(row) -> str | None:
    running_time = row.select_one(".running-time")
    if running_time is None:
        return None
    match = _DURATION_RE.search(running_time.get_text(" ", strip=True))
    return normalize_duration(f"{match.group(1)} min") if match else None


def _merge_film(by_title: dict[str, Film], film: Film) -> None:
    """Fonde gli spettacoli di schede ripetute per lo stesso titolo."""
    existing = by_title.get(film.title_normalized)
    if existing is None:
        by_title[film.title_normalized] = film
        return
    merged: dict[tuple[str, str], Showing] = {}
    for showing in [*existing.present_in, *film.present_in]:
        key = (showing.date, showing.screen or "")
        current = merged.get(key)
        if current is None:
            merged[key] = showing
        else:
            merged[key] = Showing(
                cinema=current.cinema,
                cinema_slug=current.cinema_slug,
                date=current.date,
                times=sorted(set(current.times) | set(showing.times)),
                screen=current.screen,
                source_url=current.source_url or showing.source_url,
            )
    by_title[film.title_normalized] = Film(
        title=existing.title,
        title_normalized=existing.title_normalized,
        present_in=sorted(merged.values(), key=lambda showing: showing.date),
        source_poster=existing.source_poster or film.source_poster,
        description=existing.description or film.description,
        genres=existing.genres or film.genres,
        duration=existing.duration or film.duration,
    )

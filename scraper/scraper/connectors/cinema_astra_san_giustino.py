"""Connettore Cinema Teatro Astra (San Giustino): righe della view Drupal degli eventi.

`astrazioni.net` è un Drupal 7 (tema `sunrise`): la pagina `/programmazione/` non è una
tabella di orari ma la view `view-eventi-astra` (display `page_3`). Ogni evento è una
riga `.views-row` con il titolo, la data e l'orario. Il sito non espone né microdata né
JSON-LD `ScreeningEvent`, quindi serve un parser dedicato all'HTML della view: si usano
le classi strutturali di Views (`view-eventi-astra`, `views-row`, `views-field-title`),
non le classi del tema, che cambiano con i restyling.

Fixture `astra_san_giustino_programmazione.html` (registrata il 2026-11-30): la view è
**vuota**, quella settimana il cinema non pubblicava eventi. Il connettore restituisce
quindi `[]` senza eccezioni («nessuna programmazione osservata»). Una view assente o
righe che non espongono titolo/data diventano invece errori di parsing, così una rottura
del markup non passa silenziosa.
"""

from __future__ import annotations

from datetime import date
import logging
import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
import requests

from scraper.config import (
    ASTRA_SAN_GIUSTINO_BASE_URL,
    ASTRA_SAN_GIUSTINO_NAME,
    ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL,
    ASTRA_SAN_GIUSTINO_SLUG,
    PROJECT_USER_AGENT,
    get_week_dates,
)
from scraper.connectors.base import BaseConnector
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult, Showing
from scraper.normalizer import normalize_title

logger = logging.getLogger(__name__)

# Contenitore della view (classe di Views, presente anche a view vuota): serve a
# distinguere «nessun evento pubblicato» da «pagina cambiata».
_VIEW_SELECTOR = ".view-eventi-astra"
# Riga evento di Views: una per evento, indipendente dal tema.
_ROW_SELECTOR = ".views-row"
_TITLE_SELECTORS = ("h1 a, h2 a, h3 a, h4 a, h5 a, h6 a", ".views-field-title a, .field-content a")

_NUMERIC_DATE_RE = re.compile(r"\b(?P<day>\d{1,2})/(?P<month>\d{1,2})(?:/(?P<year>\d{2,4}))?\b")
_MONTHS = {
    "gennaio": 1,
    "febbraio": 2,
    "marzo": 3,
    "aprile": 4,
    "maggio": 5,
    "giugno": 6,
    "luglio": 7,
    "agosto": 8,
    "settembre": 9,
    "ottobre": 10,
    "novembre": 11,
    "dicembre": 12,
}
_LONG_DATE_RE = re.compile(
    r"\b(?P<day>\d{1,2})\s+(?P<month>" + "|".join(_MONTHS) + r")(?:\s+(?P<year>\d{4}))?\b",
    re.IGNORECASE,
)
_TIME_RE = re.compile(r"\b(?P<hour>[01]?\d|2[0-3])[:.](?P<minute>[0-5]\d)\b")


class CinemaAstraSanGiustinoConnector(BaseConnector):
    """Connettore con parser dedicato sulla view degli eventi di `astrazioni.net`."""

    @property
    def cinema_name(self) -> str:
        """Nome pubblico del cinema (da config)."""
        return ASTRA_SAN_GIUSTINO_NAME

    @property
    def cinema_slug(self) -> str:
        """Slug stabile del cinema (da config)."""
        return ASTRA_SAN_GIUSTINO_SLUG

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Legge la pagina `Programmazione` e converte le righe in film con orari.

        Gli errori di rete/parsing non sollevano: finiscono in `ScrapeResult.errors`
        (fase `scrape` o `parse`) così una fonte rotta non blocca la run complessiva.
        """
        target_dates = dates or get_week_dates()
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            page_html = retry_request(
                "get", ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL, session, label="ASTRA-SAN-GIUSTINO"
            ).text
        except Exception as exc:
            logger.error("Astra San Giustino scrape failed: %s", exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "scrape", url=ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL))
            return ScrapeResult(errors=errors)

        try:
            films = parse_astra_programmazione(
                page_html,
                target_dates,
                cinema_name=self.cinema_name,
                cinema_slug=self.cinema_slug,
            )
        except Exception as exc:
            logger.error("Astra San Giustino parse failed: %s", exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "parse", url=ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL))
            return ScrapeResult(errors=errors)

        return ScrapeResult(films=films, errors=errors)

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """Nessun metadato extra: la view porta solo titolo, data e orario."""
        return None


def parse_astra_programmazione(
    page_html: str,
    dates: list[str],
    *,
    cinema_name: str = ASTRA_SAN_GIUSTINO_NAME,
    cinema_slug: str = ASTRA_SAN_GIUSTINO_SLUG,
) -> list[Film]:
    """Converte le righe della view `view-eventi-astra` in `Film` con i loro orari.

    Regole, per non inventare dati:
    - senza titolo o senza una data `gg/mm[/aaaa]` (o «4 dicembre [2026]») la riga si scarta;
    - la data senza anno si risolve **dentro la finestra** richiesta: un evento fuori
      finestra non produce mai uno showing;
    - gli orari sono quelli scritti nella riga (`21:00`); orario assente = `times` vuoto,
      non un orario inventato.

    Una view presente ma senza righe leggibili solleva `ValueError`: è un cambio di
    markup, non una settimana vuota. Una view vuota (0 righe) restituisce `[]`.
    """
    soup = BeautifulSoup(page_html, "lxml")
    container = soup.select_one(_VIEW_SELECTOR)
    if container is None:
        raise ValueError(f"contenitore della view assente: {_VIEW_SELECTOR}")

    rows = container.select(_ROW_SELECTOR)
    wanted = set(dates)
    grouped: dict[str, dict] = {}
    readable_rows = 0

    for row in rows:
        title = _row_title(row)
        candidates = _date_candidates(row.get_text(" ", strip=True))
        if not title or not candidates:
            continue
        readable_rows += 1
        iso_date = _match_window_date(candidates, wanted)
        if iso_date is None:
            continue
        key = normalize_title(title)
        if not key:
            continue
        slot = grouped.setdefault(key, {"title": title, "showings": {}})["showings"].setdefault(
            iso_date, {"times": set(), "url": None}
        )
        slot["times"].update(_row_times(row))
        slot["url"] = slot["url"] or _row_url(row)

    if rows and readable_rows == 0:
        raise ValueError(f"{len(rows)} righe eventi senza titolo o data riconoscibili")

    return [_film_from_group(key, entry, cinema_name, cinema_slug) for key, entry in sorted(grouped.items())]


def _film_from_group(key: str, entry: dict, cinema_name: str, cinema_slug: str) -> Film:
    """Costruisce il `Film` da un gruppo di showings già aggregati per data."""
    showings = [
        Showing(
            cinema=cinema_name,
            cinema_slug=cinema_slug,
            date=iso_date,
            times=sorted(slot["times"]),
            source_url=slot["url"],
        )
        for iso_date, slot in sorted(entry["showings"].items())
    ]
    return Film(title=entry["title"], title_normalized=key, present_in=showings)


def _row_title(row) -> str | None:
    """Titolo dell'evento: intestazione linkata, poi campo titolo di Views, poi primo link."""
    for selector in _TITLE_SELECTORS:
        for element in row.select(selector):
            text = _clean_text(element.get_text(" ", strip=True))
            if text:
                return text
    for anchor in row.find_all("a", href=True):
        text = _clean_text(anchor.get_text(" ", strip=True))
        if text:
            return text
    return None


def _row_times(row) -> list[str]:
    """Tutti gli orari `HH:MM` scritti nella riga, normalizzati e ordinati."""
    text = row.get_text(" ", strip=True)
    times = {f"{int(m.group('hour')):02d}:{m.group('minute')}" for m in _TIME_RE.finditer(text)}
    return sorted(times)


def _row_url(row) -> str | None:
    """URL assoluto del primo link interno alla riga (pagina dell'evento)."""
    for anchor in row.find_all("a", href=True):
        absolute = urljoin(ASTRA_SAN_GIUSTINO_BASE_URL + "/", anchor["href"].strip())
        if urlparse(absolute).netloc == urlparse(ASTRA_SAN_GIUSTINO_BASE_URL).netloc:
            return absolute
    return None


def _date_candidates(text: str) -> list[tuple[int, int, int | None]]:
    """Coppie giorno/mese (con anno opzionale) trovate nel testo della riga."""
    candidates = [
        (int(m.group("day")), int(m.group("month")), _parse_year(m.group("year")))
        for m in _NUMERIC_DATE_RE.finditer(text)
    ]
    for m in _LONG_DATE_RE.finditer(text):
        candidates.append((int(m.group("day")), _MONTHS[m.group("month").lower()], _parse_year(m.group("year"))))
    return [candidate for candidate in candidates if _is_calendar_date(*candidate)]


def _parse_year(raw: str | None) -> int | None:
    """Anno della data: `2026` → 2026, `26` → 2026, assente → None."""
    if not raw:
        return None
    value = int(raw)
    return value + 2000 if value < 100 else value


def _is_calendar_date(day: int, month: int, year: int | None) -> bool:
    """True se giorno/mese/anno formano una data reale (scarta 31/02, 00/13...)."""
    try:
        date(year or 2000, month, day)
    except ValueError:
        return False
    return True


def _match_window_date(candidates: list[tuple[int, int, int | None]], wanted: set[str]) -> str | None:
    """Prima data candidata che cade in una delle date richieste (ISO), altrimenti None.

    Il confronto è su giorno/mese (e anno, quando presente): così `04/12` senza anno
    trova il 4 dicembre della finestra corrente senza aritmetica sugli anni.
    """
    for iso_date in sorted(wanted):
        current = date.fromisoformat(iso_date)
        for day, month, year in candidates:
            if (day, month) != (current.day, current.month):
                continue
            if year is not None and year != current.year:
                continue
            return iso_date
    return None


def _clean_text(text: str) -> str:
    """Spazi compattati e testo vuoto ridotto a stringa vuota."""
    return re.sub(r"\s+", " ", text).strip()

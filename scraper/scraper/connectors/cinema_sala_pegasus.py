"""Connettore Cinéma Sala Pegasus (Spoleto): programmazione nella homepage.

Il sito ufficiale `cinemasalapegasus.it` è un WordPress con Visual Composer e non
espone schema.org: ogni film è un blocco `.wpb_text_column` con `h3` (titolo),
`h6` (regia) e una o più righe nella forma

    GIO. 26 NOVEMBRE - 18:00
    SAB. 28 NOVEMBRE - 18:30/21:15
    MAR. 01 DICEMBRE - 21:00 VOST(*)

La pagina elenca anche le date passate della settimana precedente: il filtro per
data è quello richiesto dalla run, non «tutto ciò che si legge».

La ricognizione del 2026-11-30 aveva dichiarato il sito non scansionabile per il
`robots.txt` di `cinemasalapegasus.wordpress.com`: era un altro host. Il sito
ufficiale `.it` consente la scansione (`Disallow:` vuoto) e la fonte primaria è
questa; CineMap non è più usato.
"""

from __future__ import annotations

from datetime import date
import logging
import re

from bs4 import BeautifulSoup
import requests

from scraper.config import (
    PEGASUS_BASE_URL,
    PEGASUS_NAME,
    PEGASUS_SLUG,
    PEGASUS_URL,
    PROJECT_USER_AGENT,
    get_week_dates,
)
from scraper.connectors.base import BaseConnector, fill_synopses_from_film_pages, safe_url
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult, Showing
from scraper.normalizer import normalize_title

logger = logging.getLogger(__name__)

_LABEL = "PEGASUS"

_WEEKDAYS = {"LUN": 0, "MAR": 1, "MER": 2, "GIO": 3, "VEN": 4, "SAB": 5, "DOM": 6}
_MONTHS = {
    "GENNAIO": 1,
    "FEBBRAIO": 2,
    "MARZO": 3,
    "APRILE": 4,
    "MAGGIO": 5,
    "GIUGNO": 6,
    "LUGLIO": 7,
    "AGOSTO": 8,
    "SETTEMBRE": 9,
    "OTTOBRE": 10,
    "NOVEMBRE": 11,
    "DICEMBRE": 12,
}
# «GIO. 26 NOVEMBRE - 18:00», «SAB 28 NOVEMBRE - 16:00»: punto opzionale e
# trattino tipografico o ASCII. Il resto della riga sono gli orari (e le sigle).
_DAY_LINE_RE = re.compile(
    r"^\s*(LUN|MAR|MER|GIO|VEN|SAB|DOM)\.?\s+(\d{1,2})\s+([A-Za-zÀ-ÿ]+)\s*[-–]\s*(.*)$",
    re.IGNORECASE,
)
_TIME_RE = re.compile(r"\b(\d{1,2})[.:](\d{2})\b")
# Una riga di continuazione valida inizia con un orario: senza l'àncora un
# «Ingresso 6.00 €» dopo un giorno senza orari diventerebbe lo spettacolo 06:00.
_CONTINUATION_RE = re.compile(r"^\s*\d{1,2}[:.]\d{2}\b")
_QUOTES = "\"'“”«»"
# Il CMS incolla frecce e zero-width space davanti ad alcune righe: senza ripulirli
# il match della riga giorno fallisce in silenzio.
_LEADING_NOISE = " \t\r\n→➜\ufeff\u200b\u200c\u200d\u00a0"
# «Tommaso Landucci presenta “I figli della scimmia”»: il titolo vero è fra virgolette.
_QUOTED_TITLE_RE = re.compile(r"[“\"]([^”\"]+)[”\"]")


def _window_index(dates: list[str]) -> dict[tuple[int, int, int], list[str]]:
    """Indice (giorno settimana, giorno del mese, mese) → date ISO richieste.

    Il sito stampa mese e giorno ma non l'anno: confrontare anche il giorno della
    settimana evita di attribuire una data sbagliata attorno al cambio d'anno.
    """
    index: dict[tuple[int, int, int], list[str]] = {}
    for iso in dates:
        try:
            day = date.fromisoformat(iso)
        except ValueError:
            logger.warning("Pegasus: data richiesta non valida %r", iso)
            continue
        index.setdefault((day.weekday(), day.day, day.month), []).append(iso)
    return index


def _parse_times(text: str) -> list[str]:
    """Orari `HH:MM` della riga, scartando ore e minuti impossibili."""
    times: list[str] = []
    for hour, minute in _TIME_RE.findall(text):
        hour_int, minute_int = int(hour), int(minute)
        if hour_int > 23 or minute_int > 59:
            continue
        value = f"{hour_int:02d}:{minute_int:02d}"
        if value not in times:
            times.append(value)
    return times


def _clean_title(text: str) -> str:
    """Titolo senza virgolette di cornice e spazi doppi.

    Quando la sala presenta il film con una frase («Tommaso Landucci presenta
    “I figli della scimmia”») vale il titolo fra virgolette: è quello che l'utente
    cerca e che le altre sale usano per lo stesso film.
    """
    cleaned = re.sub(r"\s+", " ", text.strip())
    quoted = _QUOTED_TITLE_RE.search(cleaned)
    if quoted is not None:
        cleaned = quoted.group(1).strip()
    else:
        cleaned = cleaned.strip(_QUOTES).strip()
    # Il CMS scrive «L’ essere amato»: lo spazio dopo l'apostrofo tipografico
    # spezzerebbe la chiave naturale rispetto alle altre sale.
    return re.sub(r"(['’])\s+", r"\1", cleaned)


def _film_context(block) -> tuple[str | None, str | None]:
    """URL della pagina film e poster dal blocco Visual Composer che contiene la card."""
    row = block.find_parent(class_="inner_row") or block.parent
    if row is None:
        return None, None
    link = row.find("a", class_="column-link", href=True)
    image = row.find("img", src=True)
    source_url = safe_url(str(link.get("href")) if link is not None else None, PEGASUS_URL)
    poster = safe_url(str(image.get("src")) if image is not None else None, PEGASUS_URL)
    return source_url, poster


def _showings_by_date(text: str, index: dict[tuple[int, int, int], list[str]]) -> dict[str, list[str]]:
    """Righe giorno/orario associate alle sole date richieste.

    Il CMS a volte spezza la riga prima degli orari («MAR. 01 DICEMBRE –» e poi
    «21:00 VOST(*)»): in quel caso la riga successiva, se comincia con un orario,
    completa la precedente.
    """
    showings: dict[str, list[str]] = {}
    lines = [line.strip(_LEADING_NOISE) for line in text.splitlines()]
    for position, line in enumerate(lines):
        match = _DAY_LINE_RE.match(line)
        if match is None:
            continue
        weekday, day, month_name, times_text = match.groups()
        month = _MONTHS.get(month_name.upper())
        if month is None:
            continue
        if _TIME_RE.search(times_text) is None and position + 1 < len(lines):
            following = lines[position + 1]
            if _CONTINUATION_RE.match(following) is not None:
                times_text = f"{times_text} {following}"
        target = (_WEEKDAYS[weekday.upper()], int(day), month)
        times = _parse_times(times_text)
        if not times:
            continue
        for iso in index.get(target, []):
            bucket = showings.setdefault(iso, [])
            for time in times:
                if time not in bucket:
                    bucket.append(time)
    return showings


def parse_programming(html: str, dates: list[str]) -> list[Film]:
    """Estrae i film con le proiezioni che cadono nelle date richieste."""
    index = _window_index(dates)
    soup = BeautifulSoup(html, "lxml")
    by_key: dict[str, dict] = {}

    for block in soup.select("div.wpb_text_column"):
        title_node = block.find("h3")
        if title_node is None:
            continue
        title = _clean_title(title_node.get_text(" ", strip=True))
        if not title:
            continue
        showings = _showings_by_date(block.get_text("\n", strip=True), index)
        if not showings:
            continue

        source_url, poster = _film_context(block)
        key = normalize_title(title)
        entry = by_key.setdefault(
            key,
            {"title": title, "source_url": source_url, "poster": poster, "showings": {}},
        )
        if entry["source_url"] is None and source_url:
            entry["source_url"] = source_url
        if entry["poster"] is None and poster:
            entry["poster"] = poster
        for iso, times in showings.items():
            bucket = entry["showings"].setdefault(iso, [])
            for time in times:
                if time not in bucket:
                    bucket.append(time)

    return [
        Film(
            title=entry["title"],
            title_normalized=key,
            source_poster=entry["poster"],
            present_in=[
                Showing(
                    cinema=PEGASUS_NAME,
                    cinema_slug=PEGASUS_SLUG,
                    date=iso,
                    times=sorted(times),
                    source_url=entry["source_url"],
                )
                for iso, times in sorted(entry["showings"].items())
            ],
        )
        for key, entry in by_key.items()
    ]


class CinemaSalaPegasusConnector(BaseConnector):
    """Sala Pegasus di Spoleto: orari letti dalla homepage ufficiale."""

    @property
    def cinema_name(self) -> str:
        """Nome pubblico della sala (dalla scheda del registro)."""
        return PEGASUS_NAME

    @property
    def cinema_slug(self) -> str:
        """Slug stabile della sala (chiave in `CINEMA_LOCATIONS`)."""
        return PEGASUS_SLUG

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Legge la homepage, filtra le date richieste e completa le trame."""
        target_dates = dates or get_week_dates()
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            page_html = retry_request("get", PEGASUS_URL, session, label=_LABEL).text
            films = parse_programming(page_html, target_dates)
        except Exception as exc:
            logger.error("%s scrape failed: %s", PEGASUS_NAME, exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "scrape", url=PEGASUS_URL))
            return ScrapeResult(errors=errors)

        fill_synopses_from_film_pages(
            session,
            films,
            cinema_name=self.cinema_name,
            label=_LABEL,
            base_url=PEGASUS_BASE_URL,
            errors=errors,
        )
        return ScrapeResult(films=films, errors=errors)

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """Non usato: le trame le recupera `fill_synopses_from_film_pages` con una GET per film."""
        return None

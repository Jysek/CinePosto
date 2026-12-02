"""Connettore Cinema Mario Monicelli (Narni): tabella orari nella homepage.

`cinemanarni.com` è un WordPress che non espone schema.org: la programmazione è una
lista di card, ognuna con il titolo in un `h4` e gli orari in un `h5` nella forma
`LUN 23 ORE 17.00-19.00-21.00` (verificato il 2026-11-30). Il parser lavora sui tag
semantici, non sulle classi del tema.

Il sito non stampa né il mese né l'anno accanto ai giorni: ogni riga viene associata
alle date richieste confrontando numero del giorno e giorno della settimana. Così
non si inventa una data fuori dalla finestra e il passaggio d'anno non richiede
euristiche sul calendario.
"""

from __future__ import annotations

from datetime import date
import logging
import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
import requests

from scraper.config import MONICELLI_NAME, MONICELLI_SLUG, MONICELLI_URL, PROJECT_USER_AGENT, get_week_dates
from scraper.connectors.base import BaseConnector
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult, Showing
from scraper.normalizer import normalize_title

logger = logging.getLogger(__name__)

# Abbreviazioni della homepage; il numero è lo stesso di `date.weekday()`.
_WEEKDAYS = {"LUN": 0, "MAR": 1, "MER": 2, "GIO": 3, "VEN": 4, "SAB": 5, "DOM": 6}
_DAY_LINE_RE = re.compile(
    r"^(LUN|MAR|MER|GIO|VEN|SAB|DOM)\s+(\d{1,2})\s+ORE\s+(.+)$",
    re.IGNORECASE,
)
_TIME_TOKEN_RE = re.compile(r"(\d{1,2})[.:](\d{2})")
_QUOTES = "\"'“”«»"


def _window_index(dates: list[str]) -> dict[tuple[int, int], list[str]]:
    """Indice (giorno della settimana, giorno del mese) → date ISO richieste."""
    index: dict[tuple[int, int], list[str]] = {}
    for iso in dates:
        try:
            day = date.fromisoformat(iso)
        except ValueError:
            logger.warning("Monicelli: data richiesta non valida %r", iso)
            continue
        index.setdefault((day.weekday(), day.day), []).append(iso)
    return index


def _parse_times(text: str) -> list[str]:
    """Orari normalizzati (`17.00` → `17:00`) presenti nella riga, senza inventarne."""
    times: list[str] = []
    for hour, minute in _TIME_TOKEN_RE.findall(text):
        hour_int, minute_int = int(hour), int(minute)
        if hour_int > 23 or minute_int > 59:
            continue
        times.append(f"{hour_int:02d}:{minute_int:02d}")
    return times


def _clean_title(text: str) -> str:
    """Titolo senza virgolette di cornice e spazi doppi."""
    return re.sub(r"\s+", " ", text.strip().strip(_QUOTES).strip())


def _safe_url(anchor, base_url: str) -> str | None:
    """URL http(s) assoluto del link «SCHEDA FILM», o None se non utilizzabile."""
    if anchor is None:
        return None
    href = anchor.get("href")
    if not isinstance(href, str) or not href.strip():
        return None
    absolute = urljoin(base_url, href.strip())
    parsed = urlparse(absolute)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None
    return absolute


def _card_source_url(schedule_node, base_url: str) -> str:
    """Pagina film linkata dalla card, altrimenti la homepage del cinema."""
    for anchor in schedule_node.find_all("a", href=True):
        url = _safe_url(anchor, base_url)
        if url:
            return url
    return base_url


def _largest_srcset(srcset: str) -> str | None:
    """URL del candidato più grande di un `srcset` (`url 210w, url 768w`)."""
    best: str | None = None
    best_width = -1
    for candidate in srcset.split(","):
        parts = candidate.strip().split()
        if not parts:
            continue
        width = 0
        if len(parts) > 1 and parts[1].endswith("w"):
            try:
                width = int(parts[1][:-1])
            except ValueError:
                width = 0
        if width > best_width:
            best_width = width
            best = parts[0]
    return best


def _card_poster(card, base_url: str) -> str | None:
    """Locandina della card: `srcset` più grande, altrimenti `src`; None se assente.

    La card del tema mette la locandina in un `<img>` prima della tabella orari.
    Il `src` punta alla miniatura 200-240 px, quindi si preferisce il candidato
    più grande del `srcset` quando c'è.
    """
    image = card.find("img")
    if image is None:
        return None
    srcset = image.get("srcset")
    raw = _largest_srcset(srcset) if isinstance(srcset, str) and srcset.strip() else None
    raw = raw or image.get("src")
    if not isinstance(raw, str) or not raw.strip():
        return None
    absolute = urljoin(base_url, raw.strip())
    parsed = urlparse(absolute)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None
    return absolute


def _showings_by_date(schedule_node, index: dict[tuple[int, int], list[str]]) -> dict[str, list[str]]:
    """Righe `LUN 23 ORE ...` associate alle date richieste con lo stesso giorno."""
    showings: dict[str, list[str]] = {}
    for line in schedule_node.get_text("\n", strip=True).splitlines():
        match = _DAY_LINE_RE.match(line.strip())
        if match is None:
            continue
        weekday, day, times_text = match.groups()
        target_key = (_WEEKDAYS[weekday.upper()], int(day))
        times = _parse_times(times_text)
        for iso in index.get(target_key, []):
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

    for card in soup.find_all("li"):
        title_node = card.find("h4")
        schedule_node = card.find("h5")
        if title_node is None or schedule_node is None:
            continue
        title = _clean_title(title_node.get_text(" ", strip=True))
        if not title:
            continue
        showings = _showings_by_date(schedule_node, index)
        if not showings:
            continue

        key = normalize_title(title)
        poster = _card_poster(card, MONICELLI_URL)
        entry = by_key.setdefault(
            key,
            {
                "title": title,
                "source_url": _card_source_url(schedule_node, MONICELLI_URL),
                "source_poster": poster,
                "showings": {},
            },
        )
        if not entry["source_poster"] and poster:
            entry["source_poster"] = poster
        for iso, times in showings.items():
            bucket = entry["showings"].setdefault(iso, [])
            for time in times:
                if time not in bucket:
                    bucket.append(time)

    return [
        Film(
            title=entry["title"],
            title_normalized=key,
            present_in=[
                Showing(
                    cinema=MONICELLI_NAME,
                    cinema_slug=MONICELLI_SLUG,
                    date=iso,
                    times=sorted(times),
                    source_url=entry["source_url"],
                )
                for iso, times in sorted(entry["showings"].items())
            ],
            source_poster=entry["source_poster"],
        )
        for key, entry in by_key.items()
    ]


class CinemaMonicelliConnector(BaseConnector):
    """Cinema comunale di Narni: orari letti dalla homepage WordPress."""

    @property
    def cinema_name(self) -> str:
        """Nome pubblico del cinema (da config)."""
        return MONICELLI_NAME

    @property
    def cinema_slug(self) -> str:
        """Slug stabile del cinema (da config)."""
        return MONICELLI_SLUG

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Legge la homepage e restituisce i film della finestra, senza sollevare."""
        target_dates = dates or get_week_dates()
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            html = retry_request("get", MONICELLI_URL, session, label="MONICELLI").text
            films = parse_programming(html, target_dates)
        except Exception as exc:
            logger.error("Monicelli scrape failed: %s", exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "scrape", url=MONICELLI_URL))
            return ScrapeResult(errors=errors)

        return ScrapeResult(films=films, errors=errors)

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """La card non porta metadati extra: niente seconda richiesta."""
        return None

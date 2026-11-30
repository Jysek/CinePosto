"""Connettore Cinema Sala Frau (Spoleto): WordPress a due fasi.

Il sito `cinemasalafrau.it` (senza `www`: il certificato TLS non copre il prefisso)
usa WordPress con tema `salient`. La pagina `/category/in-programmazione/` elenca
le schede film della settimana senza orari; gli orari stanno nel corpo della
pagina film, in blocchi testuali del tipo:

    SABATO 28 NOV ore 16.30/18.30/21.00
    DOMENICA 29 NOV ore 16.30/18.30/21.00

Quindi il connettore fa una GET per la categoria e una GET per ogni film linkato
(massimo una richiesta per film), poi filtra le date sulla finestra richiesta.
L'anno non è scritto nella pagina: si risolve sul giorno/mese più vicino a
`today`, così il passaggio dicembre/gennaio non richiede valori cablati.

Gli errori di rete/parsing non sollevano: la categoria irraggiungibile chiude la
run con un errore `scrape`; una pagina film rotta viene registrata come errore
`detail` e le altre proseguono.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
import logging
import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
import requests

from scraper.config import (
    FRAU_BASE_URL,
    FRAU_NAME,
    FRAU_PROGRAMMAZIONE_URL,
    FRAU_SLUG,
    PROJECT_USER_AGENT,
    get_week_dates,
)
from scraper.connectors.base import BaseConnector
from scraper.connectors.schema_org import filter_films_to_dates
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult, Showing
from scraper.normalizer import normalize_title

logger = logging.getLogger(__name__)

_MONTHS = {
    "GEN": 1,
    "FEB": 2,
    "MAR": 3,
    "APR": 4,
    "MAG": 5,
    "GIU": 6,
    "LUG": 7,
    "AGO": 8,
    "SET": 9,
    "OTT": 10,
    "NOV": 11,
    "DIC": 12,
}

# Riga orario reale: «SABATO 28 NOV ore 16.30/18.30/21.00». Il giorno della
# settimana serve solo a riconoscere il blocco: la data assoluta è giorno+mese.
_SCHEDULE_RE = re.compile(
    r"(LUNED\S*|MARTED\S*|MERCOLED\S*|GIOVED\S*|VENERD\S*|SABATO|DOMENICA)"
    r"\s+(\d{1,2})\s+(GEN|FEB|MAR|APR|MAG|GIU|LUG|AGO|SET|OTT|NOV|DIC)\w*"
    r"\s*(?:ORE\s*)?"
    r"(\d{1,2}[.:]\d{2}(?:\s*/\s*\d{1,2}[.:]\d{2})*)",
    re.IGNORECASE,
)
_TIME_RE = re.compile(r"^(\d{1,2})[.:](\d{2})$")

# Oltre questa distanza il giorno/mese è più probabilmente di un altro anno
# (programmazione di fine dicembre letta a inizio gennaio e viceversa).
_YEAR_WINDOW_DAYS = 180


class CinemaSalaFrauConnector(BaseConnector):
    """Connettore a due fasi: categoria per la lista film, pagina film per gli orari."""

    @property
    def cinema_name(self) -> str:
        """Nome pubblico del cinema (da config)."""
        return FRAU_NAME

    @property
    def cinema_slug(self) -> str:
        """Slug stabile del cinema (da config)."""
        return FRAU_SLUG

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Legge la categoria `in-programmazione` e poi una pagina per ogni film.

        Gli errori di rete/parsing non sollevano: finiscono in `ScrapeResult.errors`
        così una pagina rotta non fa cadere l'intera run.
        """
        target_dates = dates or get_week_dates()
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            listing_html = retry_request("get", FRAU_PROGRAMMAZIONE_URL, session, label="FRAU").text
            film_urls = _collect_film_urls(listing_html)
        except Exception as exc:
            logger.error("Sala Frau scrape failed: %s", exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "scrape", url=FRAU_PROGRAMMAZIONE_URL))
            return ScrapeResult(errors=errors)

        by_title: dict[str, Film] = {}
        for film_url in film_urls:
            try:
                page_html = retry_request("get", film_url, session, label="FRAU").text
                film = _extract_film(page_html, film_url, today)
            except Exception as exc:
                logger.warning("Sala Frau detail failed for %s: %s", film_url, exc)
                errors.append(make_error(self.cinema_name, exc, "detail", url=film_url))
                continue
            if film is not None:
                _merge_film(by_title, film)

        return ScrapeResult(films=filter_films_to_dates(list(by_title.values()), target_dates), errors=errors)

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """I metadati utili sono già nella pagina film letta per gli orari."""
        return None


def _collect_film_urls(listing_html: str) -> list[str]:
    """URL unici delle schede film linkate dalla pagina categoria, nell'ordine."""
    soup = BeautifulSoup(listing_html, "lxml")
    urls: list[str] = []
    seen: set[str] = set()
    for anchor in soup.select("article .title a[href]"):
        url = urljoin(FRAU_BASE_URL + "/", str(anchor.get("href")).strip())
        if not _is_site_url(url):
            continue
        key = url.rstrip("/")
        if key in seen:
            continue
        seen.add(key)
        urls.append(url)
    return urls


def _is_site_url(url: str) -> bool:
    """True solo per un URL http(s) sullo stesso host del cinema (senza `www`)."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower()
    expected = (urlparse(FRAU_BASE_URL).hostname or "").lower()
    if not host or not expected:
        return False
    return host == expected or host == f"www.{expected}"


def _extract_film(page_html: str, page_url: str, today: str) -> Film | None:
    """Estrae titolo e spettacoli da una pagina film; None se non ci sono orari."""
    try:
        reference = date.fromisoformat(today)
    except ValueError:
        logger.warning("Sala Frau: today non ISO (%r), uso la data corrente", today)
        reference = date.today()

    soup = BeautifulSoup(page_html, "lxml")
    article = soup.select_one("article")
    if article is None:
        return None

    title = _title(soup)
    if not title:
        return None
    key = normalize_title(title)
    if not key:
        return None

    showings = _showings_from_text(article.get_text("\n", strip=True), reference, page_url)
    if not showings:
        return None

    return Film(
        title=title,
        title_normalized=key,
        present_in=showings,
        source_poster=_poster(article, page_url),
        description=_description(article),
    )


def _title(soup: BeautifulSoup) -> str | None:
    """Titolo del film: il tema lo mette nell'`h1.entry-title`, fuori da `article`."""
    heading = soup.select_one("h1")
    if heading is not None:
        text = heading.get_text(" ", strip=True)
        if text:
            return text
    if soup.title is not None:
        text = soup.title.get_text(" ", strip=True).split(" - Cinema", 1)[0].strip()
        if text:
            return text
    return None


def _description(article) -> str | None:
    for paragraph in article.select("p"):
        text = paragraph.get_text(" ", strip=True)
        if text:
            return text
    return None


def _poster(article, page_url: str) -> str | None:
    image = article.select_one("img[src]")
    src = image.get("src") if image is not None else None
    return urljoin(page_url, str(src)) if src else None


def _showings_from_text(text: str, reference: date, page_url: str) -> list[Showing]:
    """Righe «SABATO 28 NOV ore 16.30/…» → uno `Showing` per data, orari ordinati."""
    by_date: dict[str, list[str]] = {}
    for match in _SCHEDULE_RE.finditer(text):
        day = int(match.group(2))
        month = _MONTHS[match.group(3).upper()]
        showing_date = _resolve_date(day, month, reference)
        if showing_date is None:
            continue
        times = [time for time in (_normalize_time(raw) for raw in match.group(4).split("/")) if time]
        if times:
            by_date.setdefault(showing_date, []).extend(times)

    return [
        Showing(
            cinema=FRAU_NAME,
            cinema_slug=FRAU_SLUG,
            date=showing_date,
            times=sorted(set(times)),
            source_url=page_url,
        )
        for showing_date, times in sorted(by_date.items())
    ]


def _resolve_date(day: int, month: int, reference: date) -> str | None:
    """Compone giorno/mese sull'anno più vicino a `reference`; None se non esiste."""
    for year in (reference.year, reference.year - 1, reference.year + 1):
        try:
            candidate = date(year, month, day)
        except ValueError:
            continue
        if abs((candidate - reference).days) <= _YEAR_WINDOW_DAYS:
            return candidate.isoformat()
    try:
        return date(reference.year, month, day).isoformat()
    except ValueError:
        return None


def _normalize_time(text: str) -> str | None:
    """`16.30`, `21:00` → `HH:MM`; None se non è un orario plausibile."""
    match = _TIME_RE.match(text.strip())
    if match is None:
        return None
    hours, minutes = int(match.group(1)), int(match.group(2))
    if hours > 23 or minutes > 59:
        return None
    return f"{hours:02d}:{minutes:02d}"


def _merge_film(by_title: dict[str, Film], film: Film) -> None:
    """Fonde i `Film` con lo stesso titolo normalizzato unendo gli spettacoli."""
    existing = by_title.get(film.title_normalized)
    if existing is None:
        by_title[film.title_normalized] = film
        return
    merged: dict[str, Showing] = {}
    for showing in [*existing.present_in, *film.present_in]:
        current = merged.get(showing.date)
        if current is None:
            merged[showing.date] = replace(showing, times=list(showing.times))
        else:
            merged[showing.date] = replace(current, times=sorted(set(current.times) | set(showing.times)))
    by_title[film.title_normalized] = replace(
        existing,
        present_in=sorted(merged.values(), key=lambda showing: showing.date),
        source_poster=existing.source_poster or film.source_poster,
        description=existing.description or film.description,
    )

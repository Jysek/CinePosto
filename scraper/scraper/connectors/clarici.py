"""Connettore famiglia Clarici (Politeama e Supercinema): un solo JSON, due sale.

I due multisala di Foligno condividono lo stesso sito, una SPA React: la
programmazione non sta nell'HTML ma in `https://www.cinemaclarici.it/backend/movies.json`.
Ogni voce del JSON ha `title`, `description`, `image`, `duration` e un oggetto
`cinemas` con una chiave per sala:

    "cinemas": {
        "Politeama": ["Gio 26/11: 16:30(4K) 18:45(4K)"],
        "Supercinema": ["Gio 26/11: 17:30 19:30 21:30"]
    }

Il connettore è parametrizzato sulla chiave di sala: ogni istanza legge solo la
propria, quindi le due programmazioni non vengono mai fuse. Le stringhe non
portano l'anno: lo si ricava dalla finestra `dates` (con il passaggio
dicembre/gennaio) e ogni giorno fuori finestra viene scartato.

I marcatori fra parentesi — `(4K)`, `(5€)`, `(VO)` — sono varianti della
proiezione e finiscono in `session_attributes`; `(VO)` imposta anche
`language="VERSIONE ORIGINALE"`.

Il fuso non c'è: gli orari del sito sono già ora locale italiana, quindi si
copiano così come sono, senza conversioni.
"""

from __future__ import annotations

from datetime import date
import json
import logging
import re

import requests

from scraper.config import CLARICI_MOVIES_URL, PROJECT_USER_AGENT, get_week_dates
from scraper.connectors.base import BaseConnector
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult, Showing
from scraper.normalizer import normalize_duration, normalize_genres, normalize_title

logger = logging.getLogger(__name__)

# "Gio 26/11: 16:30(4K) 18:45(4K)" — la data è giorno/mese, l'anno arriva dalla finestra.
_DAY_LINE_RE = re.compile(r"^[^0-9]*?(?P<day>\d{1,2})/(?P<month>\d{1,2})\s*:\s*(?P<times>.*)$")

# Un orario seguito da zero o più marcatori fra parentesi: "16:30(4K)(5€)".
_TIME_GROUP_RE = re.compile(r"(?P<time>\d{1,2}:\d{2})(?P<markers>(?:\([^)]*\))*)")

_MARKER_RE = re.compile(r"\(([^)]*)\)")

# Marcatori che identificano la lingua originale: vanno anche in `language`,
# così la UI può filtrare le proiezioni in versione originale.
_VO_MARKERS = {"vo", "v.o.", "versione originale"}

VO_LANGUAGE = "VERSIONE ORIGINALE"


def parse_clarici_movies(
    movies: list[dict],
    *,
    cinema_key: str,
    cinema_name: str,
    cinema_slug: str,
    dates: list[str],
) -> list[Film]:
    """Estrae i film della sola sala `cinema_key` dalla lista JSON dell'API.

    Funzione pura: nessuna rete, nessuno stato. `dates` è la finestra ISO
    richiesta (almeno una data); l'anno dei giorni senza anno viene ricavato
    dalla prima data della finestra. Gli spettacoli fuori finestra sono scartati
    e un film rimasto senza spettacoli non entra nel risultato.
    """
    if not dates:
        return []
    window_start = date.fromisoformat(dates[0])
    allowed = set(dates)
    films: list[Film] = []

    for movie in movies:
        if not isinstance(movie, dict):
            continue
        lines = (movie.get("cinemas") or {}).get(cinema_key) or []
        showings = _showings_for_lines(lines, window_start, allowed, cinema_name, cinema_slug)
        if not showings:
            continue
        title = str(movie.get("title") or "").strip()
        if not title:
            continue
        films.append(
            Film(
                title=title,
                title_normalized=normalize_title(title),
                present_in=showings,
                poster=movie.get("image") or None,
                description=movie.get("description") or None,
                genres=normalize_genres(movie.get("genre")),
                duration=normalize_duration(movie.get("duration")),
                director=movie.get("director") or None,
            )
        )

    return films


def _showings_for_lines(
    lines: list,
    window_start: date,
    allowed: set[str],
    cinema_name: str,
    cinema_slug: str,
) -> list[Showing]:
    """Converte le stringhe giorno/orari della sala in `Showing` dentro la finestra.

    Gli orari con gli stessi marcatori dello stesso giorno diventano un solo
    `Showing`: `_consolidate_showings` li raggrupperebbe comunque, ma emetterli
    già aggregati tiene il risultato leggibile nei test.
    """
    by_day: dict[str, dict[tuple[str | None, tuple[str, ...]], list[str]]] = {}

    for line in lines:
        if not isinstance(line, str):
            continue
        match = _DAY_LINE_RE.match(line.strip())
        if match is None:
            continue
        try:
            iso_date = _resolve_iso_date(int(match["day"]), int(match["month"]), window_start)
        except ValueError:
            # Giorno inesistente (31/02) o fuori calendario: la riga si scarta,
            # non deve far fallire tutta la sala.
            logger.warning("%s: data non valida in %r", cinema_name, line)
            continue
        if iso_date not in allowed:
            continue

        for time_match in _TIME_GROUP_RE.finditer(match["times"]):
            markers = [m.strip() for m in _MARKER_RE.findall(time_match["markers"]) if m.strip()]
            language = VO_LANGUAGE if any(m.casefold() in _VO_MARKERS for m in markers) else None
            attrs = tuple(markers)
            by_day.setdefault(iso_date, {}).setdefault((language, attrs), []).append(
                _normalize_time(time_match["time"])
            )

    showings: list[Showing] = []
    for iso_date in sorted(by_day):
        for (language, attrs), times in by_day[iso_date].items():
            showings.append(
                Showing(
                    cinema=cinema_name,
                    cinema_slug=cinema_slug,
                    date=iso_date,
                    times=times,
                    source_url=CLARICI_MOVIES_URL,
                    language=language,
                    session_attributes=list(attrs),
                )
            )
    return showings


def _resolve_iso_date(day: int, month: int, window_start: date) -> str:
    """Risolve giorno/mese senza anno usando l'anno della finestra.

    Dicembre → gennaio: un `01/01` dentro una finestra che parte a dicembre è
    l'anno dopo. Il caso opposto (finestra a gennaio, riga di dicembre) è
    l'anno prima. Senza questo, la programmazione di Capodanno sparirebbe.
    """
    year = window_start.year
    if window_start.month == 12 and month == 1:
        year += 1
    elif window_start.month == 1 and month == 12:
        year -= 1
    return date(year, month, day).isoformat()


def _normalize_time(raw: str) -> str:
    """Porta `9:05` a `09:05`, lasciando invariati gli orari a due cifre."""
    hours, minutes = raw.split(":")
    return f"{int(hours):02d}:{minutes}"


class ClariciConnector(BaseConnector):
    """Una sala della famiglia Clarici, parametrizzata sulla chiave del JSON.

    `cinema_key` è la chiave dentro `cinemas` ("Politeama" / "Supercinema"),
    `name` il nome pubblico e `slug` la chiave in `CINEMA_LOCATIONS`.
    """

    def __init__(self, cinema_key: str, name: str, slug: str, label: str | None = None) -> None:
        self._cinema_key = cinema_key
        self._name = name
        self._slug = slug
        self._label = label or f"CLARICI-{cinema_key.upper()}"

    @property
    def cinema_name(self) -> str:
        """Nome pubblico della sala."""
        return self._name

    @property
    def cinema_slug(self) -> str:
        """Slug stabile della sala."""
        return self._slug

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Legge `movies.json` e restituisce la programmazione della propria sala.

        Gli errori di rete/parsing non sollevano: finiscono in `ScrapeResult.errors`
        così una fonte rotta non blocca le altre sale della run.
        """
        target_dates = dates or get_week_dates()
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            response = retry_request("get", CLARICI_MOVIES_URL, session, label=self._label)
        except Exception as exc:
            logger.error("%s: backend irraggiungibile: %s", self._label, exc)
            errors.append(make_error(self._name, exc, "scrape", url=CLARICI_MOVIES_URL))
            return ScrapeResult(errors=errors)

        try:
            movies = response.json()
            if not isinstance(movies, list):
                raise ValueError("movies.json non è una lista")
            films = parse_clarici_movies(
                movies,
                cinema_key=self._cinema_key,
                cinema_name=self._name,
                cinema_slug=self._slug,
                dates=target_dates,
            )
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            logger.error("%s: JSON non parsabile: %s", self._label, exc)
            errors.append(make_error(self._name, exc, "parse", url=CLARICI_MOVIES_URL))
            return ScrapeResult(errors=errors)

        return ScrapeResult(films=films, errors=errors)

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """I metadati arrivano già dal JSON: nessuna pagina di dettaglio da leggere."""
        return None

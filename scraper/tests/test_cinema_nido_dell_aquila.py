"""Test del connettore Cinema Nido dell'Aquila su pagina reale registrata e HTTP mockato.

Fixture `nido_home.html` scaricata **una volta sola** (2026-11-30) con lo
User-Agent del progetto: 14 `ScreeningEvent` microdata, 4 film, giorni
2026-12-01 → 2026-12-06. Se il sito cambia markup va ri-registrata.
"""

from __future__ import annotations

from pathlib import Path
import re
from unittest import mock

import responses

from scraper.config import NIDO_URL, PROJECT_USER_AGENT
from scraper.connectors.cinema_nido_dell_aquila import CinemaNidoDellAquilaConnector
from scraper.connectors.schema_org import filter_films_to_dates
from scraper.models import Film

FIXTURES = Path(__file__).parent / "fixtures"

FILM_URL_RE = re.compile(r"https://www\.cinemanidodellaquila\.it/films/")

# Sinossi finta ma plausibile (oltre MIN_SYNOPSIS_CHARS): le description della
# fixture sono one-liner deboli, quindi `scrape()` chiede una pagina per film.
FILM_SYNOPSIS = (
    "Una storia di come le storie salvino la vita e possano essere un motore "
    "inesauribile di pura gioia, seguendo due ragazze che disegnano fumetti e "
    "scoprono che ogni vignetta racconta un pezzo di loro stesse."
)


def _load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def _extract() -> list[Film]:
    return CinemaNidoDellAquilaConnector()._extract(_load("nido_home.html"))


def _by_title(films: list[Film], title: str) -> Film:
    return next(film for film in films if film.title == title)


def _film_page(synopsis: str) -> str:
    return f"<html><body><article><p>{synopsis}</p></article></body></html>"


def test_returns_four_films_from_fourteen_screenings_in_fixture():
    films = _extract()

    assert {film.title for film in films} == {
        "LA NOTTE FRAGOLE",
        "LOOK BACK",
        "FRANCESCO GIULLARE DI DIO",
        "SUCCEDERÀ QUESTA NOTTE",
    }
    assert sum(len(showing.times) for film in films for showing in film.present_in) == 14


def test_returns_full_week_of_times_for_succedera_questa_notte():
    film = _by_title(_extract(), "SUCCEDERÀ QUESTA NOTTE")

    assert [(showing.date, showing.times) for showing in film.present_in] == [
        ("2026-12-03", ["21:15"]),
        ("2026-12-04", ["18:30", "21:15"]),
        ("2026-12-05", ["18:30", "21:15"]),
        ("2026-12-06", ["18:30", "21:15"]),
    ]


def test_filters_events_outside_requested_dates():
    films = _extract()

    kept = filter_films_to_dates(films, ["2026-12-05"])

    assert {film.title for film in kept} == {"LOOK BACK", "SUCCEDERÀ QUESTA NOTTE"}
    assert _by_title(kept, "LOOK BACK").present_in[0].times == ["16:30"]
    assert filter_films_to_dates(films, ["2026-12-07"]) == []


def test_reads_duration_in_minutes_from_iso_value():
    assert _by_title(_extract(), "LOOK BACK").duration == "100 min"


def test_tags_showings_with_cinema_name_and_slug():
    showing = _extract()[0].present_in[0]

    assert showing.cinema == "Cinema Nido dell'Aquila"
    assert showing.cinema_slug == "cinema-nido-dell-aquila"


@responses.activate
def test_returns_error_result_when_homepage_unreachable():
    responses.add(responses.GET, NIDO_URL, status=503)

    with mock.patch("scraper.http.time.sleep", return_value=None):
        result = CinemaNidoDellAquilaConnector().scrape("2026-12-01", dates=["2026-12-01"])

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].cinema == "Cinema Nido dell'Aquila"
    assert result.errors[0].phase == "scrape"
    assert result.errors[0].url == NIDO_URL


@responses.activate
def test_replaces_weak_synopsis_with_film_page_paragraph():
    responses.add(responses.GET, NIDO_URL, body=_load("nido_home.html"), status=200)
    responses.add(responses.GET, FILM_URL_RE, body=_film_page(FILM_SYNOPSIS), status=200)

    result = CinemaNidoDellAquilaConnector().scrape("2026-12-01", dates=["2026-12-01"])

    assert result.errors == []
    assert len(result.films) == 2
    assert all(film.description == FILM_SYNOPSIS for film in result.films)
    # Una richiesta per la home + una per ognuno dei 2 film del 1 dicembre.
    assert len(responses.calls) == 3
    assert responses.calls[0].request.headers["User-Agent"] == PROJECT_USER_AGENT

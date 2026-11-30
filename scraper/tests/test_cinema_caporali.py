"""Test del connettore Nuovo Cinema Caporali su una fixture reale della homepage.

Fixture registrata il 2026-11-30 con lo User-Agent del progetto: 4 film, 9
`ScreeningEvent` in microdata schema.org, date 2026-11-30 e 2026-12-01.
I test restano offline: `responses` serve la fixture, nessuna rete.
"""

from __future__ import annotations

from pathlib import Path
from unittest import mock

import responses

from scraper.config import CAPORALI_URL, PROJECT_USER_AGENT
from scraper.connectors.cinema_caporali import NuovoCinemaCaporaliConnector
from scraper.models import Film

FIXTURES = Path(__file__).parent / "fixtures"

TODAY = "2026-11-30"
DATES = ["2026-11-30", "2026-12-01"]


def _load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def _by_title(films: list[Film], title: str) -> Film:
    return next(film for film in films if film.title == title)


def _register_home() -> None:
    responses.add(responses.GET, CAPORALI_URL, body=_load("caporali_home.html"), status=200)


@responses.activate
def test_extracts_four_films_and_nine_screening_events():
    _register_home()

    result = NuovoCinemaCaporaliConnector().scrape(TODAY, dates=DATES)

    assert {film.title for film in result.films} == {
        "FJORD",
        "BELLISSIMA",
        "LORENZO – L’ incredibile avventura di Jovanotti",
        "La notte delle fragole",
    }
    assert sum(len(showing.times) for film in result.films for showing in film.present_in) == 9
    assert result.errors == []


@responses.activate
def test_parses_fjord_showings_by_date_and_time():
    _register_home()

    result = NuovoCinemaCaporaliConnector().scrape(TODAY, dates=DATES)
    by_date = {showing.date: showing.times for showing in _by_title(result.films, "FJORD").present_in}

    assert by_date == {
        "2026-11-30": ["16:00", "21:00"],
        "2026-12-01": ["18:15"],
    }


@responses.activate
def test_decodes_html_entities_in_titles():
    _register_home()

    result = NuovoCinemaCaporaliConnector().scrape(TODAY, dates=DATES)
    titles = {film.title for film in result.films}

    assert "LORENZO – L’ incredibile avventura di Jovanotti" in titles
    assert all("&#" not in title for title in titles)


@responses.activate
def test_filters_events_outside_requested_dates():
    _register_home()

    result = NuovoCinemaCaporaliConnector().scrape(TODAY, dates=["2026-11-30"])

    assert {showing.date for film in result.films for showing in film.present_in} == {"2026-11-30"}
    assert sum(len(showing.times) for film in result.films for showing in film.present_in) == 5


@responses.activate
def test_returns_error_result_when_homepage_unreachable():
    responses.add(responses.GET, CAPORALI_URL, status=503)

    with mock.patch("scraper.http.time.sleep", return_value=None):
        result = NuovoCinemaCaporaliConnector().scrape(TODAY, dates=DATES)

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].cinema == "Nuovo Cinema Caporali"
    assert result.errors[0].phase == "scrape"
    assert result.errors[0].url == CAPORALI_URL


@responses.activate
def test_sends_project_user_agent():
    _register_home()

    NuovoCinemaCaporaliConnector().scrape(TODAY, dates=DATES)

    assert responses.calls
    assert all(call.request.headers["User-Agent"] == PROJECT_USER_AGENT for call in responses.calls)


def test_fetch_film_detail_is_not_needed():
    connector = NuovoCinemaCaporaliConnector()

    assert connector.fetch_film_detail("https://www.nuovocinemacaporali.it/film/fjord/") is None

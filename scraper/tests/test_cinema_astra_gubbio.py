"""Test del connettore Cinema Astra (Gubbio) su una fixture reale della homepage.

Fixture registrata il 2026-11-30 con lo User-Agent del progetto: i tab
`Lun 23` … `Dom 29` e le schede film con `ul.show-times` sono quelli del sito.
I test restano offline: il giorno/mese dei tab viene risolto sul `today` passato
al connettore, senza valori cablati nel parser.
"""

from __future__ import annotations

from pathlib import Path
from unittest import mock

import responses

from scraper.config import ASTRA_GUBBIO_URL, PROJECT_USER_AGENT
from scraper.connectors.cinema_astra_gubbio import CinemaAstraGubbioConnector
from scraper.models import Film

FIXTURES = Path(__file__).parent / "fixtures"

# Il fixture mostra la settimana 23→29 novembre 2026.
TODAY = "2026-11-24"
WEEK = [f"2026-11-{day}" for day in range(23, 30)]


def _load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def _by_title(films: list[Film], title: str) -> Film:
    return next(film for film in films if film.title == title)


def _register_home() -> None:
    responses.add(responses.GET, ASTRA_GUBBIO_URL, body=_load("astra_home.html"), status=200)


@responses.activate
def test_extracts_four_films_and_their_week_screenings():
    _register_home()

    result = CinemaAstraGubbioConnector().scrape(TODAY, dates=WEEK)

    assert {film.title for film in result.films} == {
        "La valle dei sorrisi",
        "Se domani non torno",
        "Il fuoco che ti porti dentro",
        "Wild Horse Nine",
    }
    assert result.errors == []


@responses.activate
def test_maps_day_class_to_date_and_time():
    _register_home()

    result = CinemaAstraGubbioConnector().scrape(TODAY, dates=WEEK)
    by_date = {
        showing.date: showing.times for showing in _by_title(result.films, "Il fuoco che ti porti dentro").present_in
    }

    assert by_date == {
        "2026-11-27": ["18:00"],
        "2026-11-28": ["16:30", "21:00"],
        "2026-11-29": ["16:30", "21:00"],
    }


@responses.activate
def test_extracts_genre_duration_poster_and_film_url():
    _register_home()

    result = CinemaAstraGubbioConnector().scrape(TODAY, dates=WEEK)
    film = _by_title(result.films, "Il fuoco che ti porti dentro")

    assert film.genres == ["Drammatico"]
    assert film.duration == "94 min"
    assert film.source_poster == "https://www.cinemaastra.com/wp-content/uploads/2026/11/locandina-4-270x340.jpg"
    assert {showing.source_url for showing in film.present_in} == {
        "https://www.cinemaastra.com/movies/il-fuoco-che-ti-porti-dentro/"
    }


@responses.activate
def test_filters_screenings_outside_requested_dates():
    _register_home()

    result = CinemaAstraGubbioConnector().scrape(TODAY, dates=["2026-11-27"])

    assert {film.title for film in result.films} == {"Il fuoco che ti porti dentro", "Wild Horse Nine"}
    assert {showing.date for film in result.films for showing in film.present_in} == {"2026-11-27"}


@responses.activate
def test_resolves_tab_day_numbers_against_today():
    _register_home()

    # Il fixture è stato letto il lunedì 30 novembre: i tab 23→29 sono la
    # settimana precedente e vanno risolti su novembre, non su un anno fisso.
    result = CinemaAstraGubbioConnector().scrape("2026-11-30", dates=["2026-11-24"])

    assert [film.title for film in result.films] == ["La valle dei sorrisi"]
    assert _by_title(result.films, "La valle dei sorrisi").present_in[0].times == ["21:00"]


@responses.activate
def test_returns_error_result_when_homepage_unreachable():
    responses.add(responses.GET, ASTRA_GUBBIO_URL, status=503)

    with mock.patch("scraper.http.time.sleep", return_value=None):
        result = CinemaAstraGubbioConnector().scrape(TODAY, dates=WEEK)

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].cinema == "Cinema Astra"
    assert result.errors[0].phase == "scrape"
    assert result.errors[0].url == ASTRA_GUBBIO_URL


@responses.activate
def test_sends_project_user_agent():
    _register_home()

    CinemaAstraGubbioConnector().scrape(TODAY, dates=WEEK)

    assert responses.calls
    assert all(call.request.headers["User-Agent"] == PROJECT_USER_AGENT for call in responses.calls)


def test_fetch_film_detail_is_not_needed():
    connector = CinemaAstraGubbioConnector()

    assert connector.fetch_film_detail("https://www.cinemaastra.com/movies/2450/") is None

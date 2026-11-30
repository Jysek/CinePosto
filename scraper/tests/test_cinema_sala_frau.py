"""Test del connettore Cinema Sala Frau su fixture reali del sito WordPress.

Fixture registrate il 2026-11-30 con lo User-Agent del progetto:
`sala_frau_programmazione.html` (categoria con la scheda film) e
`sala_frau_film.html` (pagina `/hexe/` con gli orari nel corpo).
I test restano offline: `responses` serve le due pagine, nessuna rete.
"""

from __future__ import annotations

from pathlib import Path
from unittest import mock

import responses

from scraper.config import FRAU_PROGRAMMAZIONE_URL, PROJECT_USER_AGENT
from scraper.connectors.cinema_sala_frau import CinemaSalaFrauConnector, _collect_film_urls, _extract_film

FIXTURES = Path(__file__).parent / "fixtures"

TODAY = "2026-11-30"
FILM_URL = "https://cinemasalafrau.it/hexe/"
DATES = ["2026-11-28", "2026-11-29", "2026-11-30"]


def _load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def _register_pages() -> None:
    responses.add(responses.GET, FRAU_PROGRAMMAZIONE_URL, body=_load("sala_frau_programmazione.html"), status=200)
    responses.add(responses.GET, FILM_URL, body=_load("sala_frau_film.html"), status=200)


def test_collects_only_the_film_linked_from_the_programming_page():
    urls = _collect_film_urls(_load("sala_frau_programmazione.html"))

    assert urls == [FILM_URL]


def test_extracts_showtimes_from_film_page():
    film = _extract_film(_load("sala_frau_film.html"), FILM_URL, TODAY)

    assert film is not None
    assert film.title == "HEXE – IL REGNO DELLE STREGHE"
    assert {showing.date: showing.times for showing in film.present_in} == {
        "2026-11-28": ["16:30", "18:30", "21:00"],
        "2026-11-29": ["16:30", "18:30", "21:00"],
        "2026-11-30": ["16:30", "18:30", "21:00"],
    }
    assert {showing.source_url for showing in film.present_in} == {FILM_URL}


@responses.activate
def test_scrape_requests_listing_then_one_page_per_film():
    _register_pages()

    result = CinemaSalaFrauConnector().scrape(TODAY, dates=DATES)

    requested = [call.request.url for call in responses.calls]
    assert requested == [FRAU_PROGRAMMAZIONE_URL, FILM_URL]
    assert [film.title for film in result.films] == ["HEXE – IL REGNO DELLE STREGHE"]
    assert result.errors == []


@responses.activate
def test_filters_showtimes_outside_requested_dates():
    _register_pages()

    result = CinemaSalaFrauConnector().scrape(TODAY, dates=["2026-11-30"])

    assert [showing.date for film in result.films for showing in film.present_in] == ["2026-11-30"]
    assert result.films[0].present_in[0].times == ["16:30", "18:30", "21:00"]


@responses.activate
def test_continues_when_one_film_page_fails():
    responses.add(responses.GET, FRAU_PROGRAMMAZIONE_URL, body=_load("sala_frau_programmazione.html"), status=200)
    responses.add(responses.GET, FILM_URL, status=500)

    with mock.patch("scraper.http.time.sleep", return_value=None):
        result = CinemaSalaFrauConnector().scrape(TODAY, dates=DATES)

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].cinema == "Cinema Sala Frau"
    assert result.errors[0].phase == "detail"
    assert result.errors[0].url == FILM_URL


@responses.activate
def test_returns_error_result_when_listing_unreachable():
    responses.add(responses.GET, FRAU_PROGRAMMAZIONE_URL, status=503)

    with mock.patch("scraper.http.time.sleep", return_value=None):
        result = CinemaSalaFrauConnector().scrape(TODAY, dates=DATES)

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].phase == "scrape"
    assert result.errors[0].url == FRAU_PROGRAMMAZIONE_URL


@responses.activate
def test_sends_project_user_agent():
    _register_pages()

    CinemaSalaFrauConnector().scrape(TODAY, dates=DATES)

    assert responses.calls
    assert all(call.request.headers["User-Agent"] == PROJECT_USER_AGENT for call in responses.calls)


def test_fetch_film_detail_is_not_needed():
    connector = CinemaSalaFrauConnector()

    assert connector.fetch_film_detail(FILM_URL) is None

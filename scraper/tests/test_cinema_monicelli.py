"""Comportamento del connettore Cinema Mario Monicelli sulla homepage reale.

La fixture registra `cinemanarni.com` del 2026-11-30: tre film con la tabella
`LUN 23 ORE 17.00-19.00-21.00`. Il sito non stampa mese e anno, quindi il test
verifica che le date siano ricostruite solo dentro la finestra richiesta.
"""

from __future__ import annotations

from pathlib import Path
from unittest import mock

import responses

from scraper.config import MONICELLI_URL, PROJECT_USER_AGENT
from scraper.connectors.cinema_monicelli import CinemaMonicelliConnector

FIXTURES = Path(__file__).parent / "fixtures"
MONICELLI_HTML = (FIXTURES / "monicelli_home.html").read_text(encoding="utf-8")

TODAY = "2026-11-30"
DATES = [
    "2026-11-30",
    "2026-12-01",
    "2026-12-02",
    "2026-12-03",
    "2026-12-04",
    "2026-12-05",
    "2026-12-06",
    "2026-12-07",
]


def _by_title(films, title):
    return next(film for film in films if film.title == title)


def _times_by_date(film):
    return {showing.date: showing.times for showing in film.present_in}


@responses.activate
def test_exposes_the_configured_cinema_identity():
    connector = CinemaMonicelliConnector()

    assert connector.cinema_name == "Cinema Mario Monicelli"
    assert connector.cinema_slug == "cinema-monicelli"


@responses.activate
def test_parses_film_dates_and_times_from_the_homepage():
    responses.add(responses.GET, MONICELLI_URL, body=MONICELLI_HTML, status=200)

    result = CinemaMonicelliConnector().scrape(TODAY, dates=DATES)

    assert {film.title for film in result.films} == {
        "SE DOMANI NON TORNO",
        "LA BAMBOLA",
        "SUCCEDERÀ QUESTA NOTTE",
    }
    assert result.errors == []

    se_domani = _times_by_date(_by_title(result.films, "SE DOMANI NON TORNO"))
    assert se_domani == {
        "2026-11-30": ["17:00", "19:00"],
        "2026-12-01": ["17:00", "19:00"],
        "2026-12-02": ["17:00", "19:00"],
    }

    bambola = _times_by_date(_by_title(result.films, "LA BAMBOLA"))
    assert bambola["2026-11-30"] == ["21:00"]
    assert bambola["2026-12-03"] == ["21:00"]

    succedera = _times_by_date(_by_title(result.films, "SUCCEDERÀ QUESTA NOTTE"))
    assert succedera["2026-12-03"] == ["17:00", "19:00"]
    assert succedera["2026-12-04"] == ["17:00", "19:00", "21:00"]


@responses.activate
def test_filters_showings_outside_the_requested_window():
    responses.add(responses.GET, MONICELLI_URL, body=MONICELLI_HTML, status=200)

    result = CinemaMonicelliConnector().scrape(TODAY, dates=["2026-12-02"])

    assert {film.title for film in result.films} == {"SE DOMANI NON TORNO", "LA BAMBOLA"}
    assert _times_by_date(_by_title(result.films, "SE DOMANI NON TORNO")) == {"2026-12-02": ["17:00", "19:00"]}


@responses.activate
def test_sends_the_project_user_agent_with_one_request():
    responses.add(responses.GET, MONICELLI_URL, body=MONICELLI_HTML, status=200)

    CinemaMonicelliConnector().scrape(TODAY, dates=DATES)

    assert len(responses.calls) == 1
    assert responses.calls[0].request.headers["User-Agent"] == PROJECT_USER_AGENT


@responses.activate
def test_records_the_error_without_raising_when_homepage_is_unreachable():
    responses.add(responses.GET, MONICELLI_URL, status=503)

    with mock.patch("scraper.http.time.sleep", return_value=None):
        result = CinemaMonicelliConnector().scrape(TODAY, dates=DATES)

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].cinema == "Cinema Mario Monicelli"
    assert result.errors[0].phase == "scrape"
    assert result.errors[0].url == MONICELLI_URL


def test_fetch_film_detail_is_not_needed():
    assert CinemaMonicelliConnector().fetch_film_detail("https://example.test/film") is None


@responses.activate
def test_extracts_the_card_poster_preferring_the_largest_srcset_candidate():
    responses.add(responses.GET, MONICELLI_URL, body=MONICELLI_HTML, status=200)

    result = CinemaMonicelliConnector().scrape(TODAY, dates=DATES)

    bambola = _by_title(result.films, "LA BAMBOLA")
    assert bambola.source_poster == (
        "https://www.cinemanarni.com/wordpress/wp-content/uploads/2026/11/"
        "Labambola100x70_Manifesto-1.jpg"
    )

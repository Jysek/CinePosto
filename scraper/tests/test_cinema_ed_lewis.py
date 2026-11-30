"""Comportamento del connettore Sala Cinema Ed Lewis (Montone).

La fixture `fixtures/ed_lewis_eventi.html` è l'elenco eventi del Comune di Montone
registrato il 2026-11-30: contiene sei eventi, di cui **uno solo** della sala («Proiezione
del film: IL PRIGIONIERO», 7 novembre 2026, con l'abstract che cita la Sala Cinema
«Ed Lewis»). Gli altri eventi comunali sono fuori tema e vanno scartati; la finestra
2026-11-30 → 2026-12-07 non contiene eventi della sala, quindi `scrape()` restituisce
`[]` senza errori.
"""

from __future__ import annotations

from pathlib import Path
from unittest import mock

import responses

from scraper.config import (
    ED_LEWIS_EVENTI_URL,
    ED_LEWIS_NAME,
    ED_LEWIS_SLUG,
    PROJECT_USER_AGENT,
)
from scraper.connectors.cinema_ed_lewis import CinemaEdLewisConnector, parse_ed_lewis_events

FIXTURES = Path(__file__).resolve().parent / "fixtures"

TODAY = "2026-11-30"
WEEK = [
    "2026-11-30",
    "2026-12-01",
    "2026-12-02",
    "2026-12-03",
    "2026-12-04",
    "2026-12-05",
    "2026-12-06",
    "2026-12-07",
]

# L'evento della sala nella fixture: titolo, abstract e permalink reali.
PRIGIONIERO_URL = "https://comune.montone.pg.it/eventi/3669867/cinema-ed-lewis-proiezione-prigioniero"


def _load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def _parse(dates: list[str]):
    return parse_ed_lewis_events(
        _load("ed_lewis_eventi.html"),
        dates,
        cinema_name=ED_LEWIS_NAME,
        cinema_slug=ED_LEWIS_SLUG,
    )


def test_returns_empty_list_when_the_week_has_no_ed_lewis_event():
    # La finestra 2026-11-30 → 2026-12-07 contiene solo l'evento natalizio comunale.
    assert _parse(WEEK) == []


def test_keeps_events_about_the_cinema_and_drops_the_rest():
    # Il 25/11 c'è un evento comunale in finestra, ma non parla di cinema: si scarta.
    assert _parse(["2026-11-25"]) == []


def test_reads_title_and_date_of_the_ed_lewis_screening():
    films = _parse(["2026-11-07"])

    assert [film.title for film in films] == ["Proiezione del film: IL PRIGIONIERO"]
    showing = films[0].present_in[0]
    assert showing.date == "2026-11-07"
    assert showing.cinema == ED_LEWIS_NAME
    assert showing.cinema_slug == ED_LEWIS_SLUG
    assert showing.source_url == PRIGIONIERO_URL


def test_converts_the_utc_start_to_rome_local_time():
    # La fonte salva `2026-11-07T20:00:00Z`: a Roma è il 7 novembre alle 21:00.
    films = _parse(["2026-11-07"])

    assert films[0].present_in[0].times == ["21:00"]


def test_multi_day_community_event_outside_the_sala_is_ignored():
    # «Da Natale all'Epifania» inizia il 5 dicembre ma non è un evento della sala.
    assert _parse(["2026-12-05"]) == []


@responses.activate
def test_scrape_returns_empty_result_without_errors_on_quiet_week():
    responses.add(responses.GET, ED_LEWIS_EVENTI_URL, body=_load("ed_lewis_eventi.html"), status=200)

    result = CinemaEdLewisConnector().scrape(TODAY, dates=WEEK)

    assert result.films == []
    assert result.errors == []


@responses.activate
def test_reports_parse_error_when_event_list_is_missing():
    responses.add(responses.GET, ED_LEWIS_EVENTI_URL, body="<html><body></body></html>", status=200)

    result = CinemaEdLewisConnector().scrape(TODAY, dates=WEEK)

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].phase == "parse"
    assert result.errors[0].url == ED_LEWIS_EVENTI_URL


@responses.activate
def test_returns_error_result_when_events_page_is_unreachable():
    responses.add(responses.GET, ED_LEWIS_EVENTI_URL, status=503)

    with mock.patch("scraper.http.time.sleep", return_value=None):
        result = CinemaEdLewisConnector().scrape(TODAY, dates=WEEK)

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].phase == "scrape"
    assert result.errors[0].url == ED_LEWIS_EVENTI_URL


@responses.activate
def test_sends_project_user_agent():
    responses.add(responses.GET, ED_LEWIS_EVENTI_URL, body=_load("ed_lewis_eventi.html"), status=200)

    CinemaEdLewisConnector().scrape(TODAY, dates=WEEK)

    assert responses.calls
    assert all(call.request.headers["User-Agent"] == PROJECT_USER_AGENT for call in responses.calls)


def test_fetch_film_detail_is_not_needed():
    connector = CinemaEdLewisConnector()

    assert connector.fetch_film_detail(PRIGIONIERO_URL) is None

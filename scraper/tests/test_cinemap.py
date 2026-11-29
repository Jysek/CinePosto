"""Test del ripiego CineMap: parsing JSON-LD, fuso, finestra, dedup e richieste.

La fixture `cinemap_corciano_2026-11-29.json` è un estratto ripulito (duplicato e
evento fuori finestra inclusi di proposito) della pagina
`cinemap.it/corciano/cinema/thespace-corciano` registrata il 29/11/2026.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import requests
import responses

from scraper.config import CINEMAP_CORCIANO_URL
from scraper.connectors.cinemap import (
    events_to_films,
    extract_screening_events,
    language_label,
    local_start,
    scrape_cinemap,
)
from scraper.normalizer import normalize_title

FIXTURES = Path(__file__).parent / "fixtures"
FIXTURE = "cinemap_corciano_2026-11-29.json"
TODAY = "2026-11-29"
DATES = ["2026-11-29", "2026-11-30", "2026-12-01"]
CINEMA_NAME = "The Space Cinema Corciano"
CINEMA_SLUG = "the-space-corciano"


def _events() -> list[dict]:
    return json.loads((FIXTURES / FIXTURE).read_text(encoding="utf-8"))


def _event(title: str, start: str, language: str = "it") -> dict:
    return {"@type": "ScreeningEvent", "name": title, "startDate": start, "inLanguage": language}


def _html(events: list[dict]) -> str:
    return f'<html><head><script type="application/ld+json">{json.dumps(events)}</script></head></html>'


def _films(events: list[dict] | None = None, dates: list[str] | None = None):
    return events_to_films(events if events is not None else _events(), CINEMA_NAME, CINEMA_SLUG, dates or DATES)


# --- estrazione dei blocchi JSON-LD ---


def test_extract_screening_events_reads_the_page_list():
    events = extract_screening_events(_html(_events()))
    assert len(events) == 6  # la fixture ha anche un MovieTheater, che non è un evento
    assert {event["name"] for event in events} >= {"Dio ride", "You Can See Everything"}


def test_extract_screening_events_handles_graph_payload():
    html = _html([{"@graph": [{"@type": "ScreeningEvent", "name": "Graph Movie"}]}])
    assert [event["name"] for event in extract_screening_events(html)] == ["Graph Movie"]


def test_extract_screening_events_ignores_other_ld_types():
    html = '<script type="application/ld+json">{"@type": "WebSite", "url": "https://example.com"}</script>'
    assert extract_screening_events(html) == []


def test_extract_screening_events_skips_malformed_block():
    html = '<script type="application/ld+json">{not json}</script>'
    assert extract_screening_events(html) == []


# --- fuso orario ---


def test_local_start_converts_utc_to_rome_time():
    assert local_start({"startDate": "2026-11-29T16:45:00.000Z"}).strftime("%H:%M") == "17:45"


def test_local_start_applies_summer_dst():
    # 15 luglio: Europe/Rome è UTC+2, non UTC+1. Un fix a +1 salterebbe solo d'inverno.
    assert local_start({"startDate": "2026-07-15T18:00:00.000Z"}).strftime("%H:%M") == "20:00"


def test_local_start_keeps_naive_timestamp_as_local_time():
    assert local_start({"startDate": "2026-11-29T21:00:00"}).strftime("%H:%M") == "21:00"


@pytest.mark.parametrize("payload", [{}, {"startDate": ""}, {"startDate": "not-a-date"}, {"startDate": 42}])
def test_local_start_returns_none_for_unusable_date(payload):
    assert local_start(payload) is None


# --- lingua ---


def test_language_label_leaves_italian_default_unset():
    assert language_label({"inLanguage": "it"}) is None


def test_language_label_maps_english_to_original_version():
    assert language_label({"inLanguage": "en"}) == "VERSIONE ORIGINALE"


def test_language_label_uppercases_unknown_codes():
    assert language_label({"inLanguage": "fr"}) == "FR"


def test_language_label_returns_none_when_missing():
    assert language_label({}) is None


# --- conversione in Film ---


def test_events_to_films_keeps_only_the_requested_window():
    titles = {film.title for film in _films()}
    assert "Behemoth! - Una vita. Da ricomporre." not in titles  # 3 dicembre, fuori finestra


def test_events_to_films_dedupes_the_same_session_twice_in_the_page():
    dio_ride = next(film for film in _films() if film.title == "Dio ride")
    assert [showing.times for showing in dio_ride.present_in] == [["17:45"]]


def test_events_to_films_groups_sessions_of_the_same_film_per_day():
    films = _films(dates=["2026-11-29", "2026-11-30"])
    dio_ride = next(film for film in films if film.title == "Dio ride")
    se_domani = next(film for film in films if film.title == "Se domani non torno")
    assert [(showing.date, showing.times) for showing in dio_ride.present_in] == [("2026-11-29", ["17:45"])]
    assert [(showing.date, showing.times) for showing in se_domani.present_in] == [("2026-11-30", ["18:45"])]


def test_events_to_films_keeps_same_title_and_minute_in_two_languages():
    # Multiplex: stesso film, stesso minuto, italiano in una sala e VOS in un'altra.
    events = [
        _event("Dune", "2026-11-29T19:30:00.000Z", "it"),
        _event("Dune", "2026-11-29T19:30:00.000Z", "vos"),
    ]

    films = events_to_films(events, CINEMA_NAME, CINEMA_SLUG, DATES)

    assert len(films) == 1
    assert sorted(showing.language or "" for showing in films[0].present_in) == ["", "VERSIONE ORIGINALE"]


def test_events_to_films_labels_cinema_from_the_instance():
    for showing in [showing for film in _films() for showing in film.present_in]:
        assert showing.cinema == CINEMA_NAME
        assert showing.cinema_slug == CINEMA_SLUG


def test_events_to_films_uses_the_stable_film_page_as_source():
    dio_ride = next(film for film in _films() if film.title == "Dio ride")
    assert dio_ride.present_in[0].source_url == "https://www.cinemap.it/corciano/film/dio-ride"


def test_events_to_films_falls_back_to_the_offer_url_without_film_page():
    event = {
        "name": "Solo Offerta",
        "startDate": "2026-11-29T18:00:00.000Z",
        "offers": {"url": "https://www.thespacecinema.it/prenotare-il-biglietto/summary/1027/HO1/2"},
    }
    films = events_to_films([event], CINEMA_NAME, CINEMA_SLUG, DATES)
    assert films[0].present_in[0].source_url == (
        "https://www.thespacecinema.it/prenotare-il-biglietto/summary/1027/HO1/2"
    )


@pytest.mark.parametrize(
    "bad_url",
    ["javascript:alert(1)", "/prenota/x", {"a": 1}, 42, "", None],
)
def test_events_to_films_rejects_untrusted_source_urls(bad_url):
    event = {
        "name": "Link Rotto",
        "startDate": "2026-11-29T18:00:00.000Z",
        "workPresented": {"@id": bad_url},
        "offers": {"url": bad_url},
    }
    films = events_to_films([event], CINEMA_NAME, CINEMA_SLUG, DATES)
    assert films[0].present_in[0].source_url is None


def test_events_to_films_sets_normalized_title_for_cross_cinema_dedup():
    dio_ride = next(film for film in _films() if film.title == "Dio ride")
    assert dio_ride.title_normalized == normalize_title("Dio ride")


def test_events_to_films_skips_events_without_title():
    titles = {film.title for film in _films()}
    assert " " not in titles
    assert "" not in titles


def test_events_to_films_returns_empty_list_when_no_event_matches():
    assert _films(events=_events(), dates=["2027-01-01"]) == []


# --- richieste HTTP ---


@responses.activate
def test_scrape_cinemap_asks_today_then_the_block_of_the_first_missing_day():
    week_event = [_event("Fjord", "2026-12-01T19:20:00.000Z")]
    responses.add(responses.GET, CINEMAP_CORCIANO_URL, body=_html(_events()), status=200)
    responses.add(responses.GET, f"{CINEMAP_CORCIANO_URL}?date={DATES[2]}", body=_html(week_event), status=200)

    films = scrape_cinemap(requests.Session(), CINEMAP_CORCIANO_URL, CINEMA_NAME, CINEMA_SLUG, DATES)

    assert {film.title for film in films} == {"Dio ride", "You Can See Everything", "Se domani non torno", "Fjord"}
    assert [call.request.url for call in responses.calls] == [
        CINEMAP_CORCIANO_URL,
        f"{CINEMAP_CORCIANO_URL}?date={DATES[2]}",
    ]


@responses.activate
def test_scrape_cinemap_covers_an_eight_day_window_with_two_blocks():
    # Finestra lun 30/11 → lun 07/12: il blocco chiesto per il primo giorno scoperto
    # copre lun–dom, quindi serve un secondo blocco solo per l'ultimo giorno.
    window = [
        "2026-11-30",
        "2026-12-01",
        "2026-12-02",
        "2026-12-03",
        "2026-12-04",
        "2026-12-05",
        "2026-12-06",
        "2026-12-07",
    ]
    today_event = [_event("Oggi", "2026-11-30T19:00:00.000Z")]
    first_block = [_event(f"Film {day}", f"{day}T19:00:00.000Z") for day in window[1:7]]
    second_block = [_event("Film ultimo", "2026-12-07T19:00:00.000Z")]
    responses.add(responses.GET, CINEMAP_CORCIANO_URL, body=_html(today_event), status=200)
    responses.add(responses.GET, f"{CINEMAP_CORCIANO_URL}?date=2026-12-01", body=_html(first_block), status=200)
    responses.add(responses.GET, f"{CINEMAP_CORCIANO_URL}?date=2026-12-07", body=_html(second_block), status=200)

    films = scrape_cinemap(requests.Session(), CINEMAP_CORCIANO_URL, CINEMA_NAME, CINEMA_SLUG, window)

    covered = {showing.date for film in films for showing in film.present_in}
    assert covered == set(window)
    assert len(responses.calls) == 3


@responses.activate
def test_scrape_cinemap_keeps_today_events_when_the_block_fails():
    # 403 sul blocco: nessun retry (blocco permanente) e i film di oggi restano.
    responses.add(responses.GET, CINEMAP_CORCIANO_URL, body=_html(_events()), status=200)
    responses.add(responses.GET, f"{CINEMAP_CORCIANO_URL}?date={DATES[2]}", status=403)

    films = scrape_cinemap(requests.Session(), CINEMAP_CORCIANO_URL, CINEMA_NAME, CINEMA_SLUG, DATES)

    assert {film.title for film in films} == {"Dio ride", "You Can See Everything", "Se domani non torno"}


@responses.activate
def test_scrape_cinemap_stops_when_a_block_adds_no_new_days():
    responses.add(responses.GET, CINEMAP_CORCIANO_URL, body=_html(_events()), status=200)
    responses.add(responses.GET, f"{CINEMAP_CORCIANO_URL}?date={DATES[2]}", body=_html(_events()), status=200)

    scrape_cinemap(requests.Session(), CINEMAP_CORCIANO_URL, CINEMA_NAME, CINEMA_SLUG, ["2027-06-01", "2027-06-02"])

    # Il blocco non aggiunge nessuna delle date richieste: una sola richiesta extra, non un loop.
    assert len(responses.calls) == 2


def test_scrape_cinemap_without_url_returns_empty_list():
    assert scrape_cinemap(requests.Session(), "", CINEMA_NAME, CINEMA_SLUG, DATES) == []

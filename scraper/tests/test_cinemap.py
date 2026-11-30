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
    _fetch_movie_page,
    clear_movie_cache,
    enrich_films_with_movie_pages,
    events_to_films,
    extract_movie_metadata,
    extract_screening_events,
    language_label,
    local_start,
    scrape_cinemap,
)
from scraper.models import Film, Showing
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


def _movie_node(**overrides) -> dict:
    node = {
        "@type": "Movie",
        "name": "Dio ride",
        "image": "https://image.tmdb.org/t/p/original/dio-ride.jpg",
        "description": "Una trama vera.",
        "director": "Regista Uno",
        "duration": "PT107M",
        "genre": ["Drammatico", "Thriller"],
        "datePublished": "2026-11-01",
    }
    node.update(overrides)
    return node


def _movie_html(node: dict) -> str:
    return f'<html><head><script type="application/ld+json">{json.dumps(node)}</script></head></html>'


def _film_with_source(title: str, url: str) -> Film:
    showing = Showing(cinema=CINEMA_NAME, cinema_slug=CINEMA_SLUG, date=TODAY, source_url=url)
    return Film(title=title, title_normalized=normalize_title(title), present_in=[showing])


@pytest.fixture(autouse=True)
def _isolate_movie_cache():
    """Ogni test parte con la cache film vuota: niente richieste "risparmiate" per sbaglio."""
    clear_movie_cache()
    yield
    clear_movie_cache()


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


# --- metadati dalla pagina film (JSON-LD `Movie`) ---


def test_extract_movie_metadata_reads_poster_description_director_duration_year_and_genres():
    metadata = extract_movie_metadata(_movie_html(_movie_node()))

    assert metadata == {
        "poster": "https://image.tmdb.org/t/p/original/dio-ride.jpg",
        "description": "Una trama vera.",
        "director": "Regista Uno",
        "duration": "107 min",
        "genres": ["Drammatico", "Thriller"],
        "year": 2026,
    }


def test_extract_movie_metadata_parses_hours_duration():
    metadata = extract_movie_metadata(_movie_html(_movie_node(duration="PT1H49M")))

    assert metadata["duration"] == "109 min"


def test_extract_movie_metadata_accepts_director_object_and_genre_string():
    node = _movie_node(director={"@type": "Person", "name": "Regista Due"}, genre="Commedia, Dramma")

    metadata = extract_movie_metadata(_movie_html(node))

    assert metadata["director"] == "Regista Due"
    assert metadata["genres"] == ["Commedia", "Dramma"]


def test_extract_movie_metadata_uses_date_created_when_date_published_missing():
    node = _movie_node()
    node.pop("datePublished")
    node["dateCreated"] = "2019-05-17"

    assert extract_movie_metadata(_movie_html(node))["year"] == 2019


def test_extract_movie_metadata_ignores_movie_theater_node():
    # "MovieTheater" contiene "Movie" come sottostringa: non è una scheda film.
    html = _movie_html({"@type": "MovieTheater", "name": "The Space Cinema Corciano"})

    assert extract_movie_metadata(html) == {}


def test_extract_movie_metadata_returns_empty_dict_without_movie_node():
    assert extract_movie_metadata(_html(_events())) == {}


def test_extract_movie_metadata_skips_malformed_block():
    html = '<script type="application/ld+json">{not json}</script>'

    assert extract_movie_metadata(html) == {}


# --- arricchimento dai film (cache, errori non fatali) ---


@responses.activate
def test_enrichment_fetches_each_slug_once_across_cinemas():
    corciano_url = "https://www.cinemap.it/corciano/film/dio-ride"
    terni_url = "https://www.cinemap.it/terni/film/dio-ride"
    responses.add(responses.GET, corciano_url, body=_movie_html(_movie_node()), status=200)

    corciano_film = _film_with_source("Dio ride", corciano_url)
    terni_film = _film_with_source("Dio ride", terni_url)
    session = requests.Session()

    enrich_films_with_movie_pages(session, [corciano_film])
    enrich_films_with_movie_pages(session, [terni_film])

    # Lo slug è lo stesso: la seconda sala usa la cache e non rifà la GET.
    assert len(responses.calls) == 1
    assert terni_film.source_poster == "https://image.tmdb.org/t/p/original/dio-ride.jpg"
    assert terni_film.description == "Una trama vera."


@responses.activate
def test_broken_movie_page_does_not_block_other_films(monkeypatch):
    monkeypatch.setattr("scraper.http.time.sleep", lambda *_: None)
    broken_url = "https://www.cinemap.it/corciano/film/rotto"
    ok_url = "https://www.cinemap.it/corciano/film/dio-ride"
    responses.add(responses.GET, broken_url, status=500)
    responses.add(responses.GET, broken_url, status=500)
    responses.add(responses.GET, broken_url, status=500)
    responses.add(responses.GET, ok_url, body=_movie_html(_movie_node()), status=200)

    broken = _film_with_source("Rotto", broken_url)
    ok = _film_with_source("Dio ride", ok_url)

    enrich_films_with_movie_pages(requests.Session(), [broken, ok])

    assert broken.source_poster is None
    assert broken.description is None
    assert ok.source_poster == "https://image.tmdb.org/t/p/original/dio-ride.jpg"
    assert ok.description == "Una trama vera."


@responses.activate
def test_movie_page_retries_once_on_the_intermittent_403(monkeypatch):
    monkeypatch.setattr("scraper.connectors.cinemap.time.sleep", lambda *_: None)
    url = "https://www.cinemap.it/corciano/film/dio-ride"
    responses.add(responses.GET, url, status=403)
    responses.add(responses.GET, url, body=_movie_html(_movie_node()), status=200)

    response = _fetch_movie_page(requests.Session(), url)

    assert response.status_code == 200
    assert len(responses.calls) == 2


@responses.activate
def test_enrichment_ignores_the_thespace_booking_url():
    offer_url = "https://www.thespacecinema.it/prenotare-il-biglietto/summary/1027/HO1/2"
    responses.add(responses.GET, offer_url, body=_movie_html(_movie_node()), status=200)

    film = _film_with_source("Solo Offerta", offer_url)
    enrich_films_with_movie_pages(requests.Session(), [film])

    # Solo le schede CineMap portano metadati: la prenotazione non si interroga.
    assert len(responses.calls) == 0
    assert film.source_poster is None
    assert film.description is None


def test_extract_movie_metadata_rejects_non_http_poster():
    for bad_poster in ("/relativo.jpg", "javascript:alert(1)", "data:image/png;base64,AAAA"):
        node = _movie_node()
        node["image"] = bad_poster
        assert "poster" not in extract_movie_metadata(_movie_html(node))


@responses.activate
def test_enrichment_rejects_lookalike_cinemap_host():
    # Suffisso tampone: `cinemap.it.evil.test` non è CineMap, anche se inizia per "cinemap.it".
    lookalike = "https://www.cinemap.it.evil.test/film/dio-ride"
    responses.add(responses.GET, lookalike, body=_movie_html(_movie_node()), status=200)

    film = _film_with_source("Dio ride", lookalike)
    enrich_films_with_movie_pages(requests.Session(), [film])

    assert len(responses.calls) == 0
    assert film.source_poster is None


@responses.activate
def test_empty_movie_page_is_not_cached():
    url = "https://www.cinemap.it/corciano/film/dio-ride"
    responses.add(responses.GET, url, body="<html></html>", status=200)
    responses.add(responses.GET, url, body=_movie_html(_movie_node()), status=200)

    first = _film_with_source("Dio ride", url)
    enrich_films_with_movie_pages(requests.Session(), [first])
    assert first.source_poster is None

    # La pagina 200 senza `Movie` non è un risultato: la seconda volta si riprova.
    second = _film_with_source("Dio ride", url)
    enrich_films_with_movie_pages(requests.Session(), [second])

    assert len(responses.calls) == 2
    assert second.source_poster == "https://image.tmdb.org/t/p/original/dio-ride.jpg"


@responses.activate
def test_scrape_cinemap_fills_source_poster_and_description_from_movie_page():
    event = _event("Dio ride", "2026-11-29T16:45:00.000Z")
    event["workPresented"] = {
        "@type": "Movie",
        "@id": "https://www.cinemap.it/corciano/film/dio-ride",
        "name": "Dio ride",
    }
    responses.add(responses.GET, CINEMAP_CORCIANO_URL, body=_html([event]), status=200)
    responses.add(
        responses.GET,
        "https://www.cinemap.it/corciano/film/dio-ride",
        body=_movie_html(_movie_node()),
        status=200,
    )

    films = scrape_cinemap(requests.Session(), CINEMAP_CORCIANO_URL, CINEMA_NAME, CINEMA_SLUG, [TODAY])

    film = next(f for f in films if f.title == "Dio ride")
    assert film.source_poster == "https://image.tmdb.org/t/p/original/dio-ride.jpg"
    assert film.description == "Una trama vera."
    assert film.duration == "107 min"
    assert film.poster is None  # la promozione a `poster` resta compito di metadata.py


# --- richieste HTTP ---


@responses.activate
def test_scrape_cinemap_asks_today_then_the_block_of_the_first_missing_day():
    week_event = [_event("Fjord", "2026-12-01T19:20:00.000Z")]
    responses.add(responses.GET, CINEMAP_CORCIANO_URL, body=_html(_events()), status=200)
    responses.add(responses.GET, f"{CINEMAP_CORCIANO_URL}?date={DATES[2]}", body=_html(week_event), status=200)
    for slug in ("dio-ride", "you-can-see-everything", "se-domani-non-torno"):
        responses.add(responses.GET, f"https://www.cinemap.it/corciano/film/{slug}", body="<html></html>", status=200)

    films = scrape_cinemap(requests.Session(), CINEMAP_CORCIANO_URL, CINEMA_NAME, CINEMA_SLUG, DATES)

    assert {film.title for film in films} == {"Dio ride", "You Can See Everything", "Se domani non torno", "Fjord"}
    cinema_calls = [call.request.url for call in responses.calls if "/film/" not in call.request.url]
    assert cinema_calls == [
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
    for slug in ("dio-ride", "you-can-see-everything", "se-domani-non-torno"):
        responses.add(responses.GET, f"https://www.cinemap.it/corciano/film/{slug}", body="<html></html>", status=200)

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

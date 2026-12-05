"""Test dell'arricchimento Wikidata: cache, sentinella dei miss, estrazione property."""

from __future__ import annotations

import json
from unittest.mock import patch

import pytest

import scraper.metadata as meta
from scraper.metadata import enrich_film
from scraper.models import Film


@pytest.fixture(autouse=True)
def reset_metadata_globals():
    """Isolate each test from module-level state mutations."""
    meta._cache = {}
    meta._consecutive_failures = 0
    meta._rate_limited_until = 0.0
    meta._last_query_time = 0.0
    yield
    meta._cache = {}
    meta._consecutive_failures = 0
    meta._rate_limited_until = 0.0
    meta._last_query_time = 0.0


def _complete_film() -> Film:
    return Film(
        title="Oppenheimer",
        title_normalized="oppenheimer",
        poster="https://example.com/p.jpg",
        description="A physicist builds the bomb.",
        director="Christopher Nolan",
        duration="180 min",
    )


def _empty_film() -> Film:
    return Film(title="Oppenheimer", title_normalized="oppenheimer")


# --- enrich_film skip condition ---


def test_enrich_skips_when_all_fields_present():
    film = _complete_film()
    with patch.object(meta, "_search_wikidata") as mock_search:
        enrich_film(film)
        mock_search.assert_not_called()


def test_enrich_calls_wikidata_when_poster_missing():
    film = _complete_film()
    film.poster = None
    with patch.object(meta, "_search_wikidata", return_value={"poster": "https://wiki.com/p.jpg"}):
        enrich_film(film)
    assert film.poster == "https://wiki.com/p.jpg"


def test_enrich_populates_all_fields_from_wikidata():
    film = _empty_film()
    wiki_data = {
        "poster": "https://wiki.com/p.jpg",
        "director": "Wiki Director",
        "duration": "120 min",
        "original_title": "Original Title",
    }
    with patch.object(meta, "_search_wikidata", return_value=wiki_data):
        enrich_film(film)
    assert film.poster == "https://wiki.com/p.jpg"
    assert film.director == "Wiki Director"
    assert film.duration == "120 min"
    assert film.original_title == "Original Title"


def test_enrich_skips_when_only_synopsis_missing():
    """La trama non arriva da Wikidata: senza altri buchi non si interroga l'API."""
    film = _complete_film()
    film.description = None
    with patch.object(meta, "_search_wikidata") as mock_search:
        enrich_film(film)
        mock_search.assert_not_called()
    assert film.description is None


def test_enrich_never_writes_description_from_wikidata():
    """La trama arriva solo dalle sale: un one-liner Wikidata non deve entrare."""
    film = _empty_film()
    wiki_data = {"description": "film del 2026 diretto da Wikidatista"}
    with patch.object(meta, "_search_wikidata", return_value=wiki_data) as mock_search:
        enrich_film(film)
    mock_search.assert_called()
    assert film.description is None


def test_enrich_does_not_overwrite_existing_fields():
    film = _empty_film()
    film.director = "Original Director"
    wiki_data = {"director": "Wiki Director", "poster": "https://wiki.com/p.jpg"}
    with patch.object(meta, "_search_wikidata", return_value=wiki_data):
        enrich_film(film)
    assert film.director == "Original Director"
    assert film.poster == "https://wiki.com/p.jpg"


def test_enrich_does_nothing_when_wikidata_returns_none():
    film = _empty_film()
    with patch.object(meta, "_search_wikidata", return_value=None):
        enrich_film(film)
    assert film.poster is None
    assert film.description is None
    assert film.director is None


def test_enrich_falls_back_to_normalized_title():
    film = _empty_film()
    # First call (title) returns None, second call (title_normalized) returns data
    with patch.object(meta, "_search_wikidata", side_effect=[None, {"poster": "https://p.jpg"}]):
        enrich_film(film)
    assert film.poster == "https://p.jpg"


def test_source_poster_is_promoted_without_any_wikidata_query():
    """Con poster della sala e altri campi pieni, Wikidata non viene interrogata."""
    film = _complete_film()
    film.poster = None
    film.source_poster = "https://cinema.example/poster.jpg"
    with patch.object(meta, "_search_wikidata") as mock_search:
        enrich_film(film)
        mock_search.assert_not_called()
    assert film.poster == "https://cinema.example/poster.jpg"


def test_source_poster_wins_over_wikidata_poster():
    """Se mancano altri campi la query parte, ma il poster resta quello della sala."""
    film = _empty_film()
    film.source_poster = "https://cinema.example/poster.jpg"
    wiki_data = {"poster": "https://wiki.com/p.jpg", "director": "Wiki Director"}
    with patch.object(meta, "_search_wikidata", return_value=wiki_data):
        enrich_film(film)
    assert film.poster == "https://cinema.example/poster.jpg"
    assert film.director == "Wiki Director"


# --- _search_wikidata cache ---


def test_search_returns_cached_result_without_api_call():
    meta._cache = {"oppenheimer": {"poster": "https://cached.com/p.jpg"}}
    with patch.object(meta, "_search_fuzzy") as mock_fuzzy:
        result = meta._search_wikidata("Oppenheimer")
    assert result == {"poster": "https://cached.com/p.jpg"}
    mock_fuzzy.assert_not_called()


def test_search_returns_none_for_cached_miss_sentinel():
    meta._cache = {"oppenheimer": meta._MISS_SENTINEL}
    with patch.object(meta, "_search_fuzzy") as mock_fuzzy:
        result = meta._search_wikidata("Oppenheimer")
    assert result is None
    mock_fuzzy.assert_not_called()


def test_search_stores_result_in_cache_on_hit():
    wiki_data = {"poster": "https://wiki.com/p.jpg"}
    with patch.object(meta, "_search_fuzzy", return_value=wiki_data):
        with patch.object(meta, "_save_cache"):
            result = meta._search_wikidata("Oppenheimer")
    assert result == wiki_data
    assert meta._cache.get("oppenheimer") == wiki_data


def test_search_stores_sentinel_in_cache_on_miss():
    with patch.object(meta, "_search_fuzzy", return_value=None):
        with patch.object(meta, "_save_cache"):
            result = meta._search_wikidata("Unknown Film")
    assert result is None
    assert meta._cache.get("unknown film") == meta._MISS_SENTINEL


# --- _search_wikidata: suffissi di riedizione e cache v2 ---


def _search_api_response(items: list[dict]) -> object:
    """Risposta finta di wbsearchentities con gli item indicati."""
    return type(
        "R",
        (),
        {
            "status_code": 200,
            "raise_for_status": lambda self: None,
            "json": lambda self: {"search": items},
        },
    )()


def _use_tmp_cache(tmp_path, monkeypatch) -> object:
    """Punta la cache su un file temporaneo e azzera lo stato in memoria."""
    cache_file = tmp_path / ".wikidata_cache.json"
    monkeypatch.setattr(meta, "WIKIDATA_CACHE", cache_file)
    meta._cache = {}
    return cache_file


def test_title_with_reedition_tail_is_searched_as_normalized_variant(tmp_path, monkeypatch):
    """«- 20MO ANNIVERSARIO» non è il titolo dell'opera: la variante trova l'entità."""
    cache_file = _use_tmp_cache(tmp_path, monkeypatch)
    title = "CARS - MOTORI RUGGENTI - 20MO ANNIVERSARIO"
    variant = "CARS - MOTORI RUGGENTI"
    searches: list[str] = []

    def fake_get(url, params=None, headers=None, timeout=None):
        if params and params.get("action") == "wbsearchentities":
            searches.append(params["search"])
            if params["search"] == title:
                return _search_api_response([])
            return _search_api_response([{"id": "Q123", "description": "film del 2006"}])
        return _entity_response("Q123")

    with patch("scraper.metadata.requests.get", side_effect=fake_get), patch("scraper.metadata.time.sleep"):
        result = meta._search_wikidata(title)

    assert result is not None
    assert result["wikidata_id"] == "Q123"
    assert searches == [title, variant]
    payload = json.loads(cache_file.read_text(encoding="utf-8"))
    assert payload["version"] == 2
    assert payload["entries"]["cars - motori ruggenti - 20mo anniversario"]["wikidata_id"] == "Q123"


def test_v1_miss_is_searched_once_then_stored_as_v2_miss(tmp_path, monkeypatch):
    """Un miss nel vecchio formato viene ricercato una volta e poi non più."""
    cache_file = _use_tmp_cache(tmp_path, monkeypatch)
    cache_file.write_text(
        json.dumps({"cars - motori ruggenti - 20mo anniversario": meta._MISS_SENTINEL}),
        encoding="utf-8",
    )
    title = "CARS - MOTORI RUGGENTI - 20MO ANNIVERSARIO"

    with patch.object(meta, "_search_fuzzy", return_value=None) as mock_fuzzy, patch("scraper.metadata.time.sleep"):
        meta._search_wikidata(title)
        calls_after_first = mock_fuzzy.call_count
        meta._search_wikidata(title)

    # Prima chiamata: titolo intero + variante senza coda; la seconda è servita dalla cache.
    assert calls_after_first == 2
    assert mock_fuzzy.call_count == calls_after_first
    payload = json.loads(cache_file.read_text(encoding="utf-8"))
    assert payload["version"] == 2
    assert payload["entries"]["cars - motori ruggenti - 20mo anniversario"] == meta._MISS_SENTINEL


def test_v1_hit_stays_cached_without_network_calls(tmp_path, monkeypatch):
    """Un dettaglio nel vecchio formato resta un hit: nessuna richiesta di rete."""
    cache_file = _use_tmp_cache(tmp_path, monkeypatch)
    detail = {"wikidata_id": "Q1", "title": "Film"}
    cache_file.write_text(json.dumps({"oppenheimer": detail}), encoding="utf-8")

    with patch("scraper.metadata.requests.get") as mock_get:
        result = meta._search_wikidata("Oppenheimer")

    assert result == detail
    mock_get.assert_not_called()


def test_full_title_is_searched_before_the_reedition_variant(tmp_path, monkeypatch):
    """L'ordine delle ricerche è quello deciso: prima il titolo intero."""
    _use_tmp_cache(tmp_path, monkeypatch)
    title = "CARS - MOTORI RUGGENTI - 20MO ANNIVERSARIO"
    searches: list[str] = []
    detail = {"wikidata_id": "Q123"}

    def fake_fuzzy(candidate: str):
        searches.append(candidate)
        return detail if candidate == "CARS - MOTORI RUGGENTI" else None

    with (
        patch.object(meta, "_search_fuzzy", side_effect=fake_fuzzy),
        patch.object(meta, "_save_cache"),
        patch("scraper.metadata.time.sleep"),
    ):
        result = meta._search_wikidata(title)

    assert searches == [title, "CARS - MOTORI RUGGENTI"]
    assert result == detail


def test_plain_title_without_reedition_tail_is_searched_once(tmp_path, monkeypatch):
    """Senza coda di riedizione la variante coincide: nessuna ricerca doppia."""
    _use_tmp_cache(tmp_path, monkeypatch)
    searches: list[str] = []

    def fake_fuzzy(candidate: str):
        searches.append(candidate)
        return None

    with (
        patch.object(meta, "_search_fuzzy", side_effect=fake_fuzzy),
        patch.object(meta, "_save_cache"),
        patch("scraper.metadata.time.sleep"),
    ):
        meta._search_wikidata("Oppenheimer")

    assert searches == ["Oppenheimer"]


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("CARS - MOTORI RUGGENTI - 20MO ANNIVERSARIO", "CARS - MOTORI RUGGENTI"),
        ("CARS - MOTORI RUGGENTI - 20esimo anniversario", "CARS - MOTORI RUGGENTI"),
        ("CARS - MOTORI RUGGENTI (RIED. 2024)", "CARS - MOTORI RUGGENTI"),
        ("CARS - MOTORI RUGGENTI 4K (RIED. 2024) C.A.", "CARS - MOTORI RUGGENTI"),
        ("Oppenheimer", "Oppenheimer"),
    ],
)
def test_strip_reedition_tail_removes_only_the_reedition_suffix(title, expected):
    assert meta._strip_reedition_tail(title) == expected


# --- _sparql_query circuit breaker ---


def test_sparql_skips_after_max_consecutive_failures():
    meta._consecutive_failures = meta._MAX_CONSECUTIVE_FAILURES
    with patch("scraper.metadata.requests.get") as mock_get:
        result = meta._sparql_query("SELECT ?x WHERE { ?x ?y ?z }")
    assert result is None
    mock_get.assert_not_called()


def test_sparql_increments_failure_counter_on_error():
    with patch("scraper.metadata.requests.get", side_effect=Exception("network error")):
        meta._sparql_query("SELECT ?x WHERE { ?x ?y ?z }")
    assert meta._consecutive_failures == 1


def test_sparql_resets_failure_counter_on_success():
    meta._consecutive_failures = 2
    mock_resp = type(
        "R",
        (),
        {
            "status_code": 200,
            "raise_for_status": lambda self: None,
            "json": lambda self: {"results": {"bindings": [{"x": "val"}]}},
        },
    )()
    with patch("scraper.metadata.requests.get", return_value=mock_resp):
        with patch("scraper.metadata.time.sleep"):
            result = meta._sparql_query("SELECT ?x WHERE { ?x ?y ?z }")
    assert meta._consecutive_failures == 0
    assert result == [{"x": "val"}]


# --- _fetch_entity_details: P18 è una locandina? ---


def _entity_response(entity_id: str, pic: str | None = None) -> object:
    """Risposta finta di Special:EntityData con il solo P18 (e la label it)."""
    claims: dict = {}
    if pic is not None:
        claims["P18"] = [{"mainsnak": {"datavalue": {"value": pic}}}]
    entity = {"claims": claims, "labels": {"it": {"value": "Titolo"}}, "descriptions": {}}
    return type(
        "R",
        (),
        {
            "status_code": 200,
            "raise_for_status": lambda self: None,
            "json": lambda self: {"entities": {entity_id: entity}},
        },
    )()


def test_fetch_entity_details_discards_p18_that_is_not_a_poster():
    """Una foto del festival non è una locandina: niente poster, altre property intatte."""
    pic = "Cristian Mungiu at 2026 Cannes Film Festival 03.jpg"
    with patch("scraper.metadata.requests.get", return_value=_entity_response("Q1", pic)):
        result = meta._fetch_entity_details("Q1")
    assert result is not None
    assert "poster" not in result
    assert result["wikidata_id"] == "Q1"
    assert result["title"] == "Titolo"


@pytest.mark.parametrize("pic", ["Film poster XYZ.jpg", "Locandina XYZ.jpg", "MANIFESTO XYZ.jpg"])
def test_fetch_entity_details_accepts_p18_with_poster_filename(pic):
    with patch("scraper.metadata.requests.get", return_value=_entity_response("Q1", pic)):
        result = meta._fetch_entity_details("Q1")
    assert result is not None
    assert result["poster"] == f"https://commons.wikimedia.org/wiki/Special:FilePath/{pic}"

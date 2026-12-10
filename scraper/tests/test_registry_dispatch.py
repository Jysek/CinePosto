"""Test del dispatch del registro: copertura, filtri e fusione con l'anagrafica."""

from __future__ import annotations

from copy import deepcopy
import json

import pytest

from scraper.config import CINEMA_LOCATIONS, MANUAL_CINEMA_LOCATIONS
import scraper.registry as registry
from scraper.registry import (
    connectors_for,
    covered_cinemas,
    load_cinemas,
    merge_locations,
    registry_locations,
)
from scraper.tools.registry_data import PLATFORM_COVERED

# L'ordine storico di main.py: una regressione qui cambia l'ordine delle
# richieste e dei log di ogni run, quindi si scrive per esteso.
EXPECTED_SLUGS = [
    "postmodernissimo",
    "the-space-corciano",
    "the-space-terni",
    "uci-perugia",
    "cinema-zenith",
    "nuovo-cinema-castello",
    "cinema-teatro-concordia",
    "cinema-metropolis",
    "cinema-esperia",
    "cinema-nido-dell-aquila",
    "cinema-melies",
    "sant-angelo-cinematografo",
    "nuovo-cinema-carpine",
    "cinema-caporali",
    "multisala-politeama-clarici",
    "multisala-supercinema-clarici",
    "cinema-astra-gubbio",
    "cinema-sala-frau",
    "cinema-monicelli",
    "multisala-corso",
    "cinema-teatro-astra-san-giustino",
    "cinema-ed-lewis",
    "cinema-sala-pegasus",
    "politeama-lucioli",
    "cinema-ridotto-assisi",
    "cinema-don-bosco",
    "cinema-moretto-brescia",
    "multisala-oz-brescia",
    "notorious-cinemas-cagliari-cagliari",
    "notorious-cinemas-rovigo-rovigo",
]


def test_covered_cinemas_returns_only_the_thirty_covered_sales():
    covered = covered_cinemas()

    assert len(covered) == 30
    assert all(entry["status"] == "covered" for entry in covered)
    assert {entry["slug"] for entry in covered} == set(CINEMA_LOCATIONS)


def test_connectors_for_returns_the_thirty_connectors_in_historical_order():
    connectors = connectors_for()

    assert len(connectors) == 30
    assert [connector.cinema_slug for connector in connectors] == EXPECTED_SLUGS


def test_connectors_for_filters_region_case_insensitive_and_strips_spaces():
    assert len(connectors_for(region="Umbria")) == 26
    assert len(connectors_for(region="  uMbRiA  ")) == 26
    assert connectors_for(region="Regione Inesistente") == []


def test_connectors_for_covers_the_platform_sales_by_region():
    assert [c.cinema_slug for c in connectors_for(region="Lombardia")] == [
        "cinema-moretto-brescia",
        "multisala-oz-brescia",
    ]
    assert [c.cinema_slug for c in connectors_for(region="Veneto")] == ["notorious-cinemas-rovigo-rovigo"]
    assert [c.cinema_slug for c in connectors_for(region="Sardegna")] == ["notorious-cinemas-cagliari-cagliari"]


def test_connectors_for_filters_chain_by_containment():
    assert [c.cinema_slug for c in connectors_for(chain="The Space Cinema")] == [
        "the-space-corciano",
        "the-space-terni",
    ]
    assert [c.cinema_slug for c in connectors_for(chain="the space")] == [
        "the-space-corciano",
        "the-space-terni",
    ]
    assert [c.cinema_slug for c in connectors_for(chain="UCI")] == ["uci-perugia"]
    assert connectors_for(chain="Catena Inesistente") == []


def test_connectors_for_combines_region_and_chain_with_and():
    assert [c.cinema_slug for c in connectors_for(region="Umbria", chain="The Space Cinema")] == [
        "the-space-corciano",
        "the-space-terni",
    ]
    assert connectors_for(region="Lombardia", chain="The Space Cinema") == []


def test_connectors_for_raises_when_a_covered_cinema_has_no_factory(monkeypatch):
    covered = covered_cinemas()
    ghost = {
        "slug": "sala-fantasma",
        "name": "Sala Fantasma",
        "status": "covered",
        "region": "Umbria",
    }
    monkeypatch.setattr(registry, "covered_cinemas", lambda path=None: [*covered, ghost])

    with pytest.raises(ValueError, match="sala-fantasma"):
        connectors_for()


def test_merge_locations_prefers_fallback_fields_and_appends_registry_only_slugs():
    fallback = {
        "sala-a": {
            "name": "Sala A manuale",
            "address": "Via A",
            "lat": 1.0,
            "lon": 2.0,
            "maps_place_url": "https://maps.example/a",
        },
        "sala-b": {"name": "Sala B manuale"},
    }
    registry_data = {
        "sala-a": {
            "name": "Sala A registro",
            "city": "Città A",
            "region": "Lombardia",
            "lat": 9.0,
            "lon": 9.0,
            "website": "https://a.example",
        },
        "sala-c": {
            "name": "Sala C registro",
            "city": "Città C",
            "region": "Piemonte",
            "lat": 3.0,
            "lon": 4.0,
            "website": "https://c.example",
        },
        "sala-d": {"name": "Sala D registro"},
    }

    merged = merge_locations(fallback, registry_data)

    assert list(merged) == ["sala-a", "sala-b", "sala-c", "sala-d"]
    assert merged["sala-a"]["name"] == "Sala A manuale"
    assert merged["sala-a"]["address"] == "Via A"
    assert merged["sala-a"]["maps_place_url"] == "https://maps.example/a"
    assert merged["sala-a"]["city"] == "Città A"
    assert merged["sala-b"] == {"name": "Sala B manuale"}
    assert merged["sala-c"] == registry_data["sala-c"]
    assert merged["sala-d"] == {"name": "Sala D registro"}


def test_merge_locations_does_not_mutate_the_inputs():
    fallback = {"sala-a": {"name": "Sala A manuale", "lat": 1.0}}
    registry_data = {
        "sala-a": {"name": "Sala A registro", "city": "Città A"},
        "sala-b": {"name": "Sala B registro"},
    }
    fallback_before = deepcopy(fallback)
    registry_before = deepcopy(registry_data)

    merged = merge_locations(fallback, registry_data)

    assert fallback == fallback_before
    assert registry_data == registry_before
    merged["sala-a"]["name"] = "mutato dopo la fusione"
    assert fallback["sala-a"]["name"] == "Sala A manuale"
    assert registry_data["sala-a"]["name"] == "Sala A registro"


def test_registry_locations_reads_the_thirty_covered_sales():
    locations = registry_locations()

    assert len(locations) == 30
    assert set(locations) == set(CINEMA_LOCATIONS)
    assert locations["uci-perugia"]["name"] == "UCI Cinemas Perugia"


def test_platform_connectors_use_the_name_slug_and_website_of_the_registry():
    entries = {entry["slug"]: entry for entry in covered_cinemas()}
    platform_connectors = [connector for connector in connectors_for() if connector.cinema_slug in PLATFORM_COVERED]

    assert len(platform_connectors) == 4
    for connector in platform_connectors:
        entry = entries[connector.cinema_slug]
        assert connector.cinema_name == entry["name"]
        assert connector.cinema_slug == entry["slug"]
        # La pagina della sala è quella anagrafica del registro, non una copia.
        assert connector._url == entry["website"]


def test_registry_locations_keeps_only_covered_sales_and_filled_fields(tmp_path):
    registry_file = tmp_path / "cinemas.json"
    registry_file.write_text(
        json.dumps(
            {
                "cinemas": [
                    {
                        "slug": "coperta",
                        "status": "covered",
                        "name": "Coperta",
                        "address": "Via 1",
                        "city": "Perugia",
                        "region": "Umbria",
                        "lat": 43.1,
                        "lon": 12.3,
                        "website": None,
                    },
                    {
                        "slug": "senza-sito",
                        "status": "covered",
                        "name": "Senza Sito",
                        "city": "Terni",
                        "region": "Umbria",
                        "lat": 42.5,
                        "lon": 12.6,
                    },
                    {
                        "slug": "in-attesa",
                        "status": "pending",
                        "name": "In Attesa",
                        "region": "Umbria",
                        "lat": 1.0,
                        "lon": 2.0,
                    },
                ]
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    locations = registry_locations(registry_file)

    assert list(locations) == ["coperta", "senza-sito"]
    assert locations["coperta"] == {
        "name": "Coperta",
        "address": "Via 1",
        "city": "Perugia",
        "region": "Umbria",
        "lat": 43.1,
        "lon": 12.3,
    }
    assert "website" not in locations["coperta"]
    assert "address" not in locations["senza-sito"]


def test_load_cinemas_returns_empty_list_when_the_file_is_missing(tmp_path):
    assert load_cinemas(tmp_path / "assente.json") == []


def test_registry_locations_returns_empty_dict_when_the_file_is_missing(tmp_path):
    assert registry_locations(tmp_path / "assente.json") == {}


def test_load_cinemas_returns_a_copy_that_does_not_corrupt_the_cache():
    first = load_cinemas()
    original_slug = first[0]["slug"]
    first[0]["slug"] = "slug-manomesso"
    first.clear()

    second = load_cinemas()

    assert second
    assert second[0]["slug"] == original_slug


def test_cinema_locations_keeps_the_twenty_six_manual_values_and_appends_the_platform_sales():
    assert len(CINEMA_LOCATIONS) == 30
    # Le 26 storiche restano identiche e nel loro ordine; le 4 di piattaforma
    # vengono dal registro e sono in coda.
    assert list(CINEMA_LOCATIONS)[: len(MANUAL_CINEMA_LOCATIONS)] == list(MANUAL_CINEMA_LOCATIONS)
    for slug, info in MANUAL_CINEMA_LOCATIONS.items():
        assert CINEMA_LOCATIONS[slug] == info
    assert list(CINEMA_LOCATIONS)[len(MANUAL_CINEMA_LOCATIONS) :] == [
        "cinema-moretto-brescia",
        "multisala-oz-brescia",
        "notorious-cinemas-cagliari-cagliari",
        "notorious-cinemas-rovigo-rovigo",
    ]
    assert CINEMA_LOCATIONS["cinema-sala-frau"]["name"] == "Cinema Sala Frau"
    assert CINEMA_LOCATIONS["cinema-sala-frau"]["address"] == "Vicolo San Filippo 19, 06049 Spoleto PG"
    assert CINEMA_LOCATIONS["cinema-sala-frau"]["lat"] == pytest.approx(42.7347318)

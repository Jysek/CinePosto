"""Test del registro nazionale delle sale e dello strumento di ingest."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

from scraper.config import CINEMA_LOCATIONS
from scraper.tools import ingest_cinemas as ingest

BASE_DIR = Path(__file__).resolve().parent.parent
MASTER = BASE_DIR / "data" / "cinemas_master.json"


def load_registry() -> dict:
    return json.loads(MASTER.read_text(encoding="utf-8"))


REGISTRY = load_registry()
CINEMAS = REGISTRY["cinemas"]
BY_SLUG = {entry["slug"]: entry for entry in CINEMAS}


def test_master_json_has_at_least_one_thousand_cinemas():
    assert len(CINEMAS) >= ingest.MIN_REGISTRY_SIZE


def test_master_json_is_valid_and_check_accepts_it():
    assert ingest.check_registry(MASTER) == []


def test_every_cinema_has_required_fields_and_coordinates():
    for entry in CINEMAS:
        for field in ingest.REQUIRED_FIELDS:
            assert entry.get(field) not in (None, ""), f"{entry.get('slug')}: manca {field}"
        assert isinstance(entry["lat"], (int, float))
        assert isinstance(entry["lon"], (int, float))
        assert ingest.ITALY_BOUNDS["lat_min"] <= entry["lat"] <= ingest.ITALY_BOUNDS["lat_max"]
        assert ingest.ITALY_BOUNDS["lon_min"] <= entry["lon"] <= ingest.ITALY_BOUNDS["lon_max"]


def test_every_cinema_has_an_explicit_status_and_source():
    assert {entry["status"] for entry in CINEMAS} <= set(ingest.STATUSES)
    assert {entry["source"] for entry in CINEMAS} <= set(ingest.SOURCES)
    assert any(entry["source"] == "mic" for entry in CINEMAS)
    assert any(entry["source"] == "osm" for entry in CINEMAS)


def test_all_twenty_regions_are_present():
    assert {entry["region"] for entry in CINEMAS} == ingest.REGION_NAMES


def test_covered_count_is_exactly_twenty_six():
    covered = [entry for entry in CINEMAS if entry["status"] == "covered"]
    assert len(covered) == ingest.COVERED_COUNT
    assert {entry["source"] for entry in covered} == {"manual"}


def test_counts_and_by_region_match_the_metadata():
    assert ingest._counts(CINEMAS) == REGISTRY["meta"]["counts"]
    assert ingest._by_region(CINEMAS) == REGISTRY["meta"]["by_region"]


def test_no_duplicate_slugs_or_ids():
    assert len(BY_SLUG) == len(CINEMAS)
    osm_ids = [entry["osm_id"] for entry in CINEMAS if entry.get("osm_id")]
    assert len(osm_ids) == len(set(osm_ids))
    mic_ids = [entry["mic_id"] for entry in CINEMAS if entry.get("mic_id")]
    assert len(mic_ids) == len(set(mic_ids))


def test_mic_and_osm_rows_are_all_accounted_for():
    meta = REGISTRY["meta"]
    stats = meta["match_stats"]
    assert stats["mic_consumed"] + stats["mic_unmatched"] == stats["mic_unique"]
    assert stats["osm_consumed"] + stats["osm_only"] + stats["osm_skipped"] == stats["osm_records"]
    assert len(meta["unmatched_mic"]) == stats["mic_unmatched"]
    assert len(meta["skipped_osm"]) == stats["osm_skipped"]
    mic_in_registry = sum(1 for entry in CINEMAS if entry.get("mic_id"))
    osm_in_registry = sum(1 for entry in CINEMAS if entry.get("osm_id"))
    assert mic_in_registry <= stats["mic_consumed"]
    assert osm_in_registry <= stats["osm_consumed"] + stats["osm_only"]


@pytest.mark.parametrize("slug", sorted(CINEMA_LOCATIONS))
def test_manual_cinemas_keep_slug_name_city_and_coordinates(slug):
    info = CINEMA_LOCATIONS[slug]
    entry = BY_SLUG.get(slug)
    assert entry is not None, f"manca la sala manuale {slug}"
    assert entry["name"] == info["name"]
    assert entry["city"] == info["city"]
    assert entry["status"] == "covered"
    assert entry["source"] == "manual"
    distance = ingest.haversine_m(entry["lat"], entry["lon"], info["lat"], info["lon"])
    assert distance <= 50


def test_no_same_name_same_city_pairs_within_150_metres():
    groups: dict[tuple[str, str], list[dict]] = {}
    for entry in CINEMAS:
        key = (ingest.normalize_text(entry["city"]), ingest.normalize_name(entry["name"]))
        groups.setdefault(key, []).append(entry)
    for group in groups.values():
        for index, first in enumerate(group):
            for second in group[index + 1 :]:
                distance = ingest.haversine_m(first["lat"], first["lon"], second["lat"], second["lon"])
                assert distance >= ingest.MAX_DISTANCE_SAME_NAME_M, (
                    f"{first['slug']} e {second['slug']} a {distance:.1f} m ({first['city']}, {first['name']})"
                )


def test_fetch_osm_region_uses_cache_without_network(monkeypatch):
    def no_network(*args, **kwargs):
        raise AssertionError("Overpass non deve essere chiamato con la cache presente")

    monkeypatch.setattr(ingest.requests, "post", no_network)
    path = ingest.fetch_osm_region("Umbria")
    assert path.exists()


def test_region_command_builds_from_cache_without_network(tmp_path, monkeypatch):
    def no_network(*args, **kwargs):
        raise AssertionError("Overpass non deve essere chiamato con la cache presente")

    monkeypatch.setattr(ingest.requests, "post", no_network)
    master = tmp_path / "master.json"
    assert ingest.main(["--source", "osm", "--region", "Umbria", "--master", str(master)]) == 0
    data = json.loads(master.read_text(encoding="utf-8"))
    assert data["meta"]["counts"]["total"] >= ingest.MIN_REGISTRY_SIZE


def test_mic_only_build_writes_a_valid_json(tmp_path):
    master = tmp_path / "mic.json"
    assert ingest.main(["--source", "mic", "--master", str(master)]) == 0
    data = json.loads(master.read_text(encoding="utf-8"))
    assert data["meta"]["sources"]["mic"]["unique"] >= 900
    assert len(data["cinemas"]) == ingest.COVERED_COUNT


def test_check_command_exits_one_on_a_broken_entry(tmp_path):
    data = load_registry()
    broken_slug = data["cinemas"][0]["slug"]
    data["cinemas"][0]["lat"] = None
    broken = tmp_path / "broken.json"
    broken.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "scraper.tools.ingest_cinemas", "--check", "--master", str(broken)],
        cwd=BASE_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert broken_slug in result.stdout
    assert "coordinate" in result.stdout or "lat" in result.stdout


def test_raw_cache_is_complete_and_under_five_megabytes():
    assert ingest.MIC_CSV.exists()
    assert ingest.MIC_PDF.exists()
    assert ingest.COMUNI_JSON.exists()
    for region in ingest.REGIONS:
        path = ingest.RAW_DIR / f"osm-{region['slug']}.json"
        assert path.exists(), f"manca la cache OSM di {region['name']}"
        assert path.stat().st_size < 5 * 1024 * 1024


def test_comuni_lookup_is_available_for_city_and_cap():
    comuni = ingest.load_comuni()
    assert comuni["entries"] > 7_000
    lissone = ingest.lookup_city(comuni, "Lissone", "Lombardia")
    assert lissone is not None and lissone["sigla"] == "MB"
    cap = ingest.lookup_cap(comuni, "20851", "Lombardia")
    assert cap is not None and cap["province"] == "Monza e della Brianza"


def test_name_normalization_and_distance_helpers():
    assert ingest.slugify("Cinema Città di Castello") == "cinema-citta-di-castello"
    assert ingest.normalize_name("CINEMA TEATRO AL DUOMO") == "duomo"
    assert ingest.name_score("Cinema Metropolis", "Cinema Metroplis") > 0.9
    assert ingest.haversine_m(43.1129, 12.3933, 43.1129, 12.3933) == 0

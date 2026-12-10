"""Test del registro nazionale delle sale e dello strumento di ingest."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

from scraper.config import MANUAL_CINEMA_LOCATIONS
from scraper.registry import registry_locations
from scraper.tools import ingest_cinemas as ingest
from scraper.tools.registry_data import MATCH_SCORE_UNIQUE_MIN, PLATFORM_COVERED, _chain_from_name

BASE_DIR = Path(__file__).resolve().parent.parent
MASTER = BASE_DIR / "data" / "cinemas_master.json"


def load_registry() -> dict:
    return json.loads(MASTER.read_text(encoding="utf-8"))


REGISTRY = load_registry()
CINEMAS = REGISTRY["cinemas"]
BY_SLUG = {entry["slug"]: entry for entry in CINEMAS}


def mic_entry(mic_id: str, name: str, city: str, province: str, region: str) -> dict:
    return {"mic_id": mic_id, "name": name, "city": city, "province": province, "region": region}


def osm_entry(
    osm_id: str,
    name: str,
    lat: float,
    lon: float,
    city: str | None,
    province: str | None,
    region: str = "Piemonte",
    status: str = "pending",
) -> dict:
    return {
        "osm_id": osm_id,
        "name": name,
        "city": city,
        "province": province,
        "region": region,
        "lat": lat,
        "lon": lon,
        "status": status,
        "source": "osm",
    }


def build_fixture(mic=None, osm=None, comuni=None):
    return ingest.build_registry(
        mic or [],
        osm or [],
        [],
        {"by_region": {}, "records_by_region": {}, "missing_regions": []},
        {"rows": 0, "unique": 0, "duplicates": 0},
        comuni or {"city": {}, "cap": {}, "entries": 0},
    )


def test_master_json_meets_the_minimum_size():
    assert len(CINEMAS) >= ingest.MIN_REGISTRY_SIZE


def test_master_has_no_mic_osm_match_in_another_city():
    osm_records, _ = ingest.load_osm_cache()
    osm_cities = {record["osm_id"]: record["city"] for record in osm_records if record.get("city")}
    checked = 0
    for entry in CINEMAS:
        if entry.get("source") != "mic" or not entry.get("mic_id") or not entry.get("osm_id"):
            continue
        osm_city = osm_cities.get(entry["osm_id"])
        assert osm_city is not None, f"{entry['slug']}: osm_id assente dalla cache"
        assert ingest.normalize_text(entry["city"]) == ingest.normalize_text(osm_city), entry["slug"]
        checked += 1
    assert checked >= 200


def test_master_json_is_valid_and_check_accepts_it():
    assert ingest.check_registry(MASTER) == []


def test_master_declares_borgosesia_row_as_incoherent():
    incoherent = REGISTRY["meta"]["incoherent_mic"]
    assert any(item["city"] == "Borgosesia" and item["region"] == "Veneto" for item in incoherent)
    assert not any(entry["city"] == "Borgosesia" and entry["region"] == "Veneto" for entry in CINEMAS)
    assert BY_SLUG.get("lux-borgosesia-2") is None


def test_master_has_pavone_excluded_with_dated_note():
    pavone = BY_SLUG["cinema-pavone-perugia"]
    assert pavone["status"] == "excluded"
    assert pavone["verified_at"] == "2026-12-01"
    assert "cessata" in pavone["note"]


def test_umbria_row_has_no_pending_and_two_excluded():
    umbria = REGISTRY["meta"]["by_region"]["Umbria"]
    assert umbria["pending"] == 0
    assert umbria["excluded"] == 2
    assert umbria["covered"] == 26
    assert umbria["total"] == 28


def test_raw_elements_count_matches_raw_osm_files():
    cache_files = sorted(ingest.RAW_DIR.glob("osm-*.json"))
    assert len(cache_files) == len(ingest.REGIONS)
    raw_elements = sum(len(json.loads(path.read_text(encoding="utf-8"))["elements"]) for path in cache_files)
    assert raw_elements == 1465
    osm_meta = REGISTRY["meta"]["sources"]["osm"]
    assert osm_meta["raw_elements"] == 1465
    assert osm_meta["records"] == 1373
    assert sum(osm_meta["records_by_region"].values()) == 1373
    records, _ = ingest.load_osm_cache()
    assert len(records) == 1373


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


def test_covered_count_is_exactly_thirty():
    covered = [entry for entry in CINEMAS if entry["status"] == "covered"]
    assert ingest.COVERED_COUNT == 30
    assert len(covered) == ingest.COVERED_COUNT
    assert {entry["source"] for entry in covered} == {"manual", "osm", "mic"}


def test_platform_covered_sales_are_covered_with_the_verified_connector_note():
    assert set(REGISTRY["meta"]["platform_covered"]) == set(PLATFORM_COVERED)
    for slug, info in PLATFORM_COVERED.items():
        entry = BY_SLUG[slug]
        assert entry["status"] == "covered"
        assert entry["verified_at"] == info["verified_at"]
        # La fonte anagrafica resta quella del dato (OSM/MiC), mai "manual".
        assert entry["source"] in {"osm", "mic"}
        assert f"connettore {info['connector']} verificato il {info['verified_at']}" in entry["note"]


def test_registry_locations_lend_province_to_the_platform_cinemas():
    """`province` e' in `_LOCATION_FIELDS`: le sale di piattaforma la prendono dal registro."""
    locations = registry_locations()

    for slug in PLATFORM_COVERED:
        assert locations[slug].get("province"), f"{slug}: province assente dal registro"


def test_chain_detection_matches_whole_words_only():
    assert _chain_from_name("UCI Cinemas Perugia") == "UCI Cinemas"
    assert _chain_from_name("The Space Cinema Terni") == "The Space Cinema"
    assert _chain_from_name("Cityplex Politeama Lucioli") is None


def test_lucioli_cinema_is_not_marked_as_uci_chain():
    lucioli = BY_SLUG["politeama-lucioli"]
    assert lucioli.get("chain") is None
    assert BY_SLUG["uci-perugia"].get("chain") == "UCI Cinemas"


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
    assert stats["mic_consumed"] + stats["mic_unmatched"] + stats["mic_incoherent"] == stats["mic_unique"]
    assert stats["osm_consumed"] + stats["osm_only"] + stats["osm_skipped"] == stats["osm_records"]
    assert len(meta["unmatched_mic"]) == stats["mic_unmatched"]
    assert len(meta["incoherent_mic"]) == stats["mic_incoherent"]
    assert len(meta["skipped_osm"]) == stats["osm_skipped"]
    mic_in_registry = sum(1 for entry in CINEMAS if entry.get("mic_id"))
    osm_in_registry = sum(1 for entry in CINEMAS if entry.get("osm_id"))
    assert mic_in_registry <= stats["mic_consumed"]
    assert osm_in_registry <= stats["osm_consumed"] + stats["osm_only"]


@pytest.mark.parametrize("slug", sorted(MANUAL_CINEMA_LOCATIONS))
def test_manual_cinemas_keep_slug_name_city_and_coordinates(slug):
    info = MANUAL_CINEMA_LOCATIONS[slug]
    entry = BY_SLUG.get(slug)
    assert entry is not None, f"manca la sala manuale {slug}"
    assert entry["name"] == info["name"]
    assert entry["city"] == info["city"]
    assert entry["status"] == "covered"
    assert entry["source"] == "manual"
    distance = ingest.haversine_m(entry["lat"], entry["lon"], info["lat"], info["lon"])
    assert distance <= 50


@pytest.mark.parametrize("slug", sorted(MANUAL_CINEMA_LOCATIONS))
def test_manual_cinemas_declare_their_province(slug):
    """Ogni sala manuale porta la provincia nel contratto con il backend."""
    assert MANUAL_CINEMA_LOCATIONS[slug].get("province"), f"{slug}: province mancante"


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


def test_mic_only_build_keeps_the_manual_sales_and_a_valid_json(tmp_path):
    master = tmp_path / "mic.json"
    assert ingest.main(["--source", "mic", "--master", str(master)]) == 0
    data = json.loads(master.read_text(encoding="utf-8"))
    assert data["meta"]["sources"]["mic"]["unique"] >= 900
    built = {entry["slug"] for entry in data["cinemas"]}
    # Un build solo-MiC non può contenere le 4 sale di piattaforma (una è OSM,
    # tre sono OSM-only): le 26 manuali devono però esserci tutte e valide.
    assert set(MANUAL_CINEMA_LOCATIONS) <= built
    assert data["meta"]["counts"]["total"] == len(data["cinemas"])
    for entry in data["cinemas"]:
        for field in ingest.REQUIRED_FIELDS:
            assert entry.get(field) not in (None, ""), f"{entry['slug']}: manca {field}"


def test_build_registry_matches_homonym_in_the_same_city():
    mic = [mic_entry("mic-lux-torino", "Lux", "Torino", "Torino", "Piemonte")]
    osm = [osm_entry("node/100", "Lux", 45.0703, 7.6869, "Torino", "Torino")]
    registry, _ = build_fixture(mic=mic, osm=osm)
    matches = [entry for entry in registry["cinemas"] if entry.get("source") == "mic"]
    assert len(matches) == 1
    assert matches[0]["osm_id"] == "node/100"
    assert matches[0]["name"] == "Lux"


def test_build_registry_does_not_match_homonym_in_another_city():
    mic = [mic_entry("mic-lux-torino", "Lux", "Torino", "Torino", "Piemonte")]
    osm = [osm_entry("node/101", "Lux", 45.4469, 8.6222, "Novara", "Novara")]
    registry, meta = build_fixture(mic=mic, osm=osm)
    assert not any(entry.get("source") == "mic" and entry.get("osm_id") == "node/101" for entry in registry["cinemas"])
    assert any(record["mic_id"] == "mic-lux-torino" for record in meta["unmatched_mic"])


def test_build_registry_notes_ambiguous_osm_candidates():
    mic = [mic_entry("mic-roma-torino", "Roma", "Torino", "Torino", "Piemonte")]
    osm = [
        osm_entry("node/200", "Roma", 45.0703, 7.6869, "Torino", "Torino"),
        osm_entry("node/201", "Roma", 45.0803, 7.6869, "Torino", "Torino"),
    ]
    registry, _ = build_fixture(mic=mic, osm=osm)
    matched = next(entry for entry in registry["cinemas"] if entry.get("source") == "mic")
    assert "dubbio" in matched["note"]


def test_build_registry_keeps_seasonal_and_pending_homonyms():
    osm = [
        osm_entry("node/210", "Arena", 45.0703, 7.6869, "Torino", "Torino", status="seasonal"),
        osm_entry("node/211", "Arena", 45.0704, 7.6870, "Torino", "Torino", status="pending"),
    ]
    registry, meta = build_fixture(osm=osm)
    kept = [entry for entry in registry["cinemas"] if entry.get("osm_id") in {"node/210", "node/211"}]
    assert len(kept) == 2
    assert {entry["osm_id"] for entry in kept} == {"node/210", "node/211"}
    assert meta["match_stats"]["duplicates_removed"] == 0


def test_osm_without_city_does_not_inherit_city_from_mic_name():
    mic = [mic_entry("mic-politeama-ivrea", "Politeama", "Ivrea", "Torino", "Piemonte")]
    osm = [osm_entry("node/300", "Politeama", 45.1898, 7.8842, None, None)]
    registry, meta = build_fixture(mic=mic, osm=osm)
    assert not any(entry.get("city") == "Ivrea" for entry in registry["cinemas"])
    assert any(record["osm_id"] == "node/300" for record in meta["skipped_osm"])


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


def test_check_flags_city_outside_region(tmp_path):
    data = load_registry()
    entry = next(item for item in data["cinemas"] if item["source"] == "osm" and item["region"] == "Umbria")
    entry["city"] = "Lissone"
    broken = tmp_path / "broken.json"
    broken.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    errors = ingest.check_registry(broken)
    assert any("Lissone" in error and ("non in" in error or "fuori" in error) for error in errors)


def test_check_flags_mic_osm_cross_city(tmp_path):
    data = load_registry()
    entry = next(
        item
        for item in data["cinemas"]
        if item["source"] == "mic" and item.get("osm_id") and item["region"] == "Piemonte" and item["city"] != "Novara"
    )
    entry["city"] = "Novara"
    entry["province"] = "Novara"
    broken = tmp_path / "broken.json"
    broken.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    errors = ingest.check_registry(broken)
    assert any("osm_id di un'altra città" in error for error in errors)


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


def test_lookup_city_and_cap_do_not_fall_back_to_another_region():
    comuni = ingest.load_comuni()
    assert ingest.lookup_city(comuni, "Lissone", "Umbria") is None
    assert ingest.lookup_cap(comuni, "20851", "Umbria") is None
    assert ingest.lookup_city(comuni, "Lissone", "Lombardia") is not None
    assert ingest.lookup_cap(comuni, "20851", "Lombardia") is not None


def test_name_score_does_not_match_concatenated_substrings():
    assert ingest.name_score("Cinelux", "Cinema Teatro Lux") < MATCH_SCORE_UNIQUE_MIN
    assert ingest.name_score("Multisala Oz", "The Space Cinema - Rozzano") < MATCH_SCORE_UNIQUE_MIN
    assert ingest.name_score("Politeama", "Politeama Clarici") >= 0.9


def test_name_normalization_and_distance_helpers():
    assert ingest.slugify("Cinema Città di Castello") == "cinema-citta-di-castello"
    assert ingest.normalize_name("CINEMA TEATRO AL DUOMO") == "duomo"
    assert ingest.name_score("Cinema Metropolis", "Cinema Metroplis") > 0.9
    assert ingest.haversine_m(43.1129, 12.3933, 43.1129, 12.3933) == 0

"""Fusione di MiC, OSM e delle 26 sale manuali, deduplica e verifica."""

from __future__ import annotations

import json
from pathlib import Path

from scraper.config import MANUAL_CINEMA_LOCATIONS
from scraper.tools.registry_data import (
    ACCESS_DATE,
    AMBIGUOUS_MARGIN,
    COMUNI_LICENSE,
    COMUNI_URL,
    COVERED_COUNT,
    ENTRY_OVERRIDES,
    ITALY_BOUNDS,
    MASTER_JSON,
    MATCH_SCORE_MIN,
    MAX_DISTANCE_MANUAL_OSM_M,
    MAX_DISTANCE_SAME_NAME_M,
    MAX_INFERENCE_CITY_M,
    MAX_INFERENCE_PROVINCE_M,
    MIC_LICENSE,
    MIC_URL,
    MIN_REGISTRY_SIZE,
    OSM_LICENSE,
    OSM_URL,
    PLATFORM_COVERED,
    REGION_NAMES,
    REGIONS,
    REQUIRED_FIELDS,
    SCHEMA_VERSION,
    SOURCES,
    STATUSES,
    city_regions,
    haversine_m,
    load_comuni,
    lookup_cap,
    lookup_city,
    name_score,
    normalize_name,
    normalize_text,
    slugify,
)
from scraper.tools.registry_sources import load_osm_cache


def _city_key(record: dict) -> str:
    return normalize_text(record.get("city") or "")


def _region_key(record: dict) -> str:
    return record.get("region") or ""


def _distance(first: dict, second: dict) -> float:
    return haversine_m(first["lat"], first["lon"], second["lat"], second["lon"])


def _optional_distance(first: dict, second: dict) -> float:
    if "lat" not in first or "lon" not in first:
        return 0.0
    return _distance(first, second)


def _mic_city_index(mic_records: list[dict]) -> dict[tuple[str, str], list[dict]]:
    index: dict[tuple[str, str], list[dict]] = {}
    for record in mic_records:
        index.setdefault((record["region"], _city_key(record)), []).append(record)
    return index


def _osm_city_index(osm_records: list[dict]) -> dict[tuple[str, str], list[dict]]:
    index: dict[tuple[str, str], list[dict]] = {}
    for record in osm_records:
        if record.get("city"):
            index.setdefault((record["region"], _city_key(record)), []).append(record)
    return index


def _pick_osm(
    source: dict,
    candidates: list[dict],
    consumed: set[str],
    min_score: float = MATCH_SCORE_MIN,
    max_distance: float | None = None,
) -> tuple[dict | None, str | None]:
    scored = []
    for candidate in candidates:
        if candidate["osm_id"] in consumed:
            continue
        score = name_score(source["name"], candidate["name"])
        distance = _optional_distance(source, candidate)
        if score < min_score:
            continue
        if max_distance is not None and distance > max_distance:
            continue
        scored.append((score, distance, candidate))
    if not scored:
        return None, None
    scored.sort(key=lambda item: (-item[0], item[1], item[2]["osm_id"]))
    best_score, _, best = scored[0]
    note = None
    if len(scored) > 1 and best_score - scored[1][0] < AMBIGUOUS_MARGIN:
        note = f"match OSM dubbio: {scored[1][2]['name']} ({scored[1][2]['osm_id']})"
    return best, note


def _pick_mic(source: dict, candidates: list[dict], consumed: set[str]) -> tuple[dict | None, str | None]:
    scored = []
    for candidate in candidates:
        if candidate["mic_id"] in consumed:
            continue
        score = name_score(source["name"], candidate["name"])
        if score < MATCH_SCORE_MIN:
            continue
        scored.append((score, candidate))
    if not scored:
        return None, None
    scored.sort(key=lambda item: (-item[0], item[1]["mic_id"]))
    best_score, best = scored[0]
    note = None
    if len(scored) > 1 and best_score - scored[1][0] < AMBIGUOUS_MARGIN:
        note = f"match MiC dubbio: {scored[1][1]['name']}"
    return best, note


def _nearest_anchor(record: dict, entries: list[dict]) -> dict | None:
    """Sala già georeferenziata più vicina, usata solo per comune/provincia."""
    anchors = [entry for entry in entries if entry.get("city") and entry.get("province")]
    if not anchors:
        return None
    return min(anchors, key=lambda entry: _distance(record, entry))


def _skipped_record(osm: dict, reason: str) -> dict:
    return {
        "osm_id": osm["osm_id"],
        "name": osm["name"],
        "region": osm["region"],
        "reason": reason,
    }


def _entry_from_mic(mic: dict, osm: dict | None, note: str | None) -> dict:
    status = "pending"
    if osm and osm["status"] in ("seasonal", "excluded"):
        status = osm["status"]
    elif "arena" in normalize_text(mic["name"]) or "all aperto" in normalize_text(mic["name"]):
        status = "seasonal"
    entry = {
        "slug": "",
        "name": mic["name"],
        "city": mic["city"],
        "province": mic["province"],
        "region": mic["region"],
        "lat": osm["lat"] if osm else None,
        "lon": osm["lon"] if osm else None,
        "status": status,
        "source": "mic",
        "mic_id": mic["mic_id"],
        "osm_id": osm["osm_id"] if osm else None,
        "address": osm.get("address") if osm else None,
        "website": osm.get("website") if osm else None,
        "phone": osm.get("phone") if osm else None,
        "chain": osm.get("chain") if osm else None,
        "verified_at": None,
        "note": note or (osm.get("note") if osm else None),
    }
    return {key: value for key, value in entry.items() if value not in (None, "")}


def _entry_from_osm(osm: dict, note: str | None) -> dict:
    entry = {key: value for key, value in osm.items() if not key.startswith("_") and value not in (None, "")}
    entry["slug"] = ""
    entry["verified_at"] = None
    if note:
        existing = entry.get("note")
        entry["note"] = f"{existing}; {note}" if existing else note
    return entry


def _entry_from_manual(manual: dict, osm: dict | None, mic: dict | None, note: str | None) -> dict:
    entry = dict(manual)
    entry["osm_id"] = osm["osm_id"] if osm else None
    entry["mic_id"] = mic["mic_id"] if mic else None
    if note:
        entry["note"] = note
    if osm:
        entry["address"] = entry.get("address") or osm.get("address")
        entry["website"] = entry.get("website") or osm.get("website")
        entry["phone"] = entry.get("phone") or osm.get("phone")
    return {key: value for key, value in entry.items() if value not in (None, "")}


def _deduplicate(entries: list[dict]) -> tuple[list[dict], int]:
    """Toglie i doppioni con stesso nome, città e distanza < 150 m."""
    priority = {"manual": 3, "mic": 2, "osm": 1}
    groups: dict[tuple[str, str], list[dict]] = {}
    for entry in entries:
        groups.setdefault((_city_key(entry), normalize_name(entry["name"])), []).append(entry)
    removed = 0
    kept: list[dict] = []
    for group in groups.values():
        if len(group) < 2:
            kept.extend(group)
            continue
        survivors: list[dict] = []
        for candidate in group:
            duplicate_of = None
            for survivor in survivors:
                if (candidate["status"] == "seasonal") != (survivor["status"] == "seasonal"):
                    continue
                if _distance(candidate, survivor) >= MAX_DISTANCE_SAME_NAME_M:
                    continue
                duplicate_of = survivor
                break
            if duplicate_of is None:
                survivors.append(candidate)
                continue
            removed += 1
            candidate_priority = priority.get(candidate["source"], 0)
            survivor_priority = priority.get(duplicate_of["source"], 0)
            if candidate["status"] != "excluded" and duplicate_of["status"] == "excluded":
                survivors[survivors.index(duplicate_of)] = candidate
            elif candidate["status"] == "excluded" and duplicate_of["status"] != "excluded":
                continue
            elif candidate_priority > survivor_priority:
                survivors[survivors.index(duplicate_of)] = candidate
            elif candidate_priority == survivor_priority:
                candidate_fields = sum(1 for value in candidate.values() if value)
                survivor_fields = sum(1 for value in duplicate_of.values() if value)
                if candidate_fields > survivor_fields:
                    survivors[survivors.index(duplicate_of)] = candidate
        kept.extend(survivors)
    return kept, removed


def _assign_slugs(entries: list[dict]) -> None:
    used = {entry["slug"] for entry in entries if entry.get("slug")}
    for entry in entries:
        if entry.get("slug"):
            continue
        base = slugify(f"{entry['name']} {entry['city']}")
        candidate = base
        suffix = 2
        while candidate in used:
            candidate = f"{base}-{suffix}"
            suffix += 1
        entry["slug"] = candidate
        used.add(candidate)


def _apply_platform_covered(entries: list[dict]) -> None:
    """Promuove a coperte le sale con connettore di piattaforma verificato.

    La fonte anagrafica resta quella del registro (OSM/MiC): si aggiornano solo
    stato, data di verifica e una nota che cita il connettore, senza cancellare
    le note di deduzione già presenti.
    """
    for entry in entries:
        platform = PLATFORM_COVERED.get(entry["slug"])
        if platform is None:
            continue
        entry["status"] = "covered"
        entry["verified_at"] = platform["verified_at"]
        note = f"connettore {platform['connector']} verificato il {platform['verified_at']}"
        existing = entry.get("note")
        entry["note"] = f"{existing}; {note}" if existing else note


def _sort_entries(entries: list[dict]) -> list[dict]:
    order = {region["name"]: index for index, region in enumerate(REGIONS)}
    return sorted(
        entries,
        key=lambda entry: (
            order.get(entry["region"], len(REGIONS)),
            normalize_text(entry["city"]),
            normalize_text(entry["name"]),
            entry["slug"],
        ),
    )


def _counts(entries: list[dict]) -> dict:
    counts = {"total": len(entries), "covered": 0, "pending": 0, "excluded": 0, "seasonal": 0}
    for entry in entries:
        counts[entry["status"]] += 1
    return counts


def _by_region(entries: list[dict]) -> dict:
    result = {}
    for region in REGIONS:
        name = region["name"]
        region_entries = [entry for entry in entries if entry["region"] == name]
        result[name] = {
            "total": len(region_entries),
            "covered": sum(1 for entry in region_entries if entry["status"] == "covered"),
            "pending": sum(1 for entry in region_entries if entry["status"] == "pending"),
            "excluded": sum(1 for entry in region_entries if entry["status"] == "excluded"),
            "seasonal": sum(1 for entry in region_entries if entry["status"] == "seasonal"),
        }
    return result


def build_registry(
    mic_records: list[dict],
    osm_records: list[dict],
    manual_records: list[dict],
    osm_meta: dict,
    mic_meta: dict,
    comuni: dict,
) -> tuple[dict, dict]:
    """Fonde MiC, OSM e le 26 sale manuali in un unico registro."""
    incoherent_mic: list[dict] = []
    incoherent_ids: set[str] = set()
    for mic in mic_records:
        city_match = lookup_city(comuni, mic["city"], mic["region"])
        if city_match:
            mic["province"] = city_match["province"]
            continue
        regions = city_regions(comuni, mic["city"])
        if regions and mic["region"] not in regions:
            incoherent_mic.append(
                {
                    "mic_id": mic["mic_id"],
                    "name": mic["name"],
                    "city": mic["city"],
                    "province": mic.get("province"),
                    "region": mic["region"],
                    "reason": f"comune fuori dalla regione dichiarata: {', '.join(sorted(regions))}",
                }
            )
            incoherent_ids.add(mic["mic_id"])
    mic_city_index = _mic_city_index([mic for mic in mic_records if mic["mic_id"] not in incoherent_ids])
    osm_city_index = _osm_city_index(osm_records)
    consumed_osm: set[str] = set()
    consumed_mic: set[str] = set()
    entries: list[dict] = []
    unmatched_mic: list[dict] = []
    skipped_osm: list[dict] = []
    deferred_osm: list[dict] = []
    manual_notes = 0
    osm_only = 0

    for manual in manual_records:
        osm_candidates = osm_city_index.get((manual["region"], _city_key(manual)), [])
        osm, osm_note = _pick_osm(manual, osm_candidates, consumed_osm, max_distance=MAX_DISTANCE_MANUAL_OSM_M)
        if osm is None:
            nearby = [
                candidate
                for candidate in osm_records
                if candidate["region"] == manual["region"] and _distance(manual, candidate) <= MAX_DISTANCE_MANUAL_OSM_M
            ]
            osm, osm_note = _pick_osm(manual, nearby, consumed_osm, max_distance=MAX_DISTANCE_MANUAL_OSM_M)
        if osm:
            consumed_osm.add(osm["osm_id"])
        mic_candidates = mic_city_index.get((manual["region"], _city_key(manual)), [])
        mic, mic_note = _pick_mic(manual, mic_candidates, consumed_mic)
        if mic:
            consumed_mic.add(mic["mic_id"])
        note = "; ".join(part for part in (osm_note, mic_note) if part) or None
        if note:
            manual_notes += 1
        entries.append(_entry_from_manual(manual, osm, mic, note))

    for mic in mic_records:
        if mic["mic_id"] in consumed_mic or mic["mic_id"] in incoherent_ids:
            continue
        candidates = osm_city_index.get((mic["region"], _city_key(mic)), [])
        osm, note = _pick_osm(mic, candidates, consumed_osm, min_score=MATCH_SCORE_MIN)
        if osm is None:
            unmatched_mic.append(mic)
            continue
        consumed_osm.add(osm["osm_id"])
        entries.append(_entry_from_mic(mic, osm, note))

    for osm in osm_records:
        if osm["osm_id"] in consumed_osm:
            continue
        city = osm.get("city")
        province = osm.get("province")
        note = None
        if not city:
            cap_match = lookup_cap(comuni, osm.get("_postcode"), osm["region"])
            if cap_match:
                city = cap_match.get("city")
                province = province or cap_match.get("province")
                note = "comune/provincia dedotti dal CAP"
        if city and not province:
            city_match = lookup_city(comuni, city, osm["region"])
            if city_match:
                province = city_match["province"]
                note = f"provincia dedotta dal comune ({city_match['sigla']})"
        if not province and city:
            city_candidates = mic_city_index.get((osm["region"], _city_key(osm)), [])
            if city_candidates:
                province = city_candidates[0]["province"]
                note = f"provincia dalla città MiC ({city})"
        if not city or not province:
            deferred_osm.append(osm)
            continue
        osm["city"] = city
        osm["province"] = province
        entries.append(_entry_from_osm(osm, note))
        osm_only += 1

    for osm in deferred_osm:
        nearest = _nearest_anchor(osm, entries)
        if nearest is None:
            skipped_osm.append(_skipped_record(osm, "nessuna sala georeferenziata vicina"))
            continue
        distance = _distance(osm, nearest)
        city = osm.get("city")
        province = osm.get("province")
        notes = []
        if not city:
            if distance > MAX_INFERENCE_CITY_M:
                skipped_osm.append(_skipped_record(osm, f"comune assente; sala più vicina a {distance:.0f} m"))
                continue
            city = nearest["city"]
            notes.append(f"comune dedotto dalla sala più vicina ({nearest['name']}, {distance:.0f} m)")
        if not province:
            if distance > MAX_INFERENCE_PROVINCE_M:
                skipped_osm.append(_skipped_record(osm, f"provincia assente; sala più vicina a {distance:.0f} m"))
                continue
            province = nearest["province"]
            notes.append(f"provincia dedotta dalla sala più vicina ({nearest['name']}, {distance:.0f} m)")
        osm["city"] = city
        osm["province"] = province
        entries.append(_entry_from_osm(osm, "; ".join(notes)))
        osm_only += 1

    entries, duplicates = _deduplicate(entries)
    overrides_applied = 0
    for entry in entries:
        override = ENTRY_OVERRIDES.get(entry.get("osm_id"))
        if override:
            entry.update(override)
            overrides_applied += 1
    _assign_slugs(entries)
    _apply_platform_covered(entries)
    entries = _sort_entries(entries)
    counts = _counts(entries)
    registry = {
        "meta": {
            "schema_version": SCHEMA_VERSION,
            "generated_at": ACCESS_DATE,
            "access_date": ACCESS_DATE,
            "sources": {
                "mic": {
                    "url": MIC_URL,
                    "license": MIC_LICENSE,
                    "file": "data/raw/mic-sale-storiche-2026-06.csv",
                    "pdf": "data/raw/mic-sale-storiche-2026-06.pdf",
                    **mic_meta,
                },
                "osm": {
                    "url": OSM_URL,
                    "license": OSM_LICENSE,
                    "regions": len(osm_meta["by_region"]),
                    "missing_regions": osm_meta["missing_regions"],
                    "elements_by_region": osm_meta["by_region"],
                    "raw_elements": sum(osm_meta["by_region"].values()),
                    "records_by_region": osm_meta.get("records_by_region", {}),
                    "records": len(osm_records),
                },
                "manual": {
                    "file": "scraper/scraper/config.py",
                    "entries": len(manual_records),
                },
                "support": {
                    "comuni": {
                        "url": COMUNI_URL,
                        "license": COMUNI_LICENSE,
                        "file": "data/raw/comuni-italiani.json",
                        "entries": comuni.get("entries", 0),
                    }
                },
            },
            "counts": counts,
            "platform_covered": sorted(PLATFORM_COVERED),
            "by_region": _by_region(entries),
            "match_stats": {
                "mic_unique": len(mic_records),
                "mic_consumed": len(mic_records) - len(unmatched_mic) - len(incoherent_mic),
                "mic_unmatched": len(unmatched_mic),
                "mic_incoherent": len(incoherent_mic),
                "osm_records": len(osm_records),
                "osm_consumed": len(consumed_osm),
                "osm_only": osm_only,
                "osm_skipped": len(skipped_osm),
                "duplicates_removed": duplicates,
            },
            "unmatched_mic": unmatched_mic,
            "incoherent_mic": incoherent_mic,
            "skipped_osm": skipped_osm,
            "duplicates_removed": duplicates,
            "overrides_applied": overrides_applied,
            "manual_matches_with_note": manual_notes,
        },
        "cinemas": entries,
    }
    return registry, registry["meta"]


def _validate_entry(entry: dict, index: int, errors: list[str]) -> None:
    where = f"voce {index} ({entry.get('slug', '?')})"
    for field in REQUIRED_FIELDS:
        if entry.get(field) in (None, ""):
            errors.append(f"{where}: campo obbligatorio mancante: {field}")
    if entry.get("region") not in REGION_NAMES:
        errors.append(f"{where}: regione non valida: {entry.get('region')!r}")
    if entry.get("status") not in STATUSES:
        errors.append(f"{where}: stato non valido: {entry.get('status')!r}")
    if entry.get("source") not in SOURCES:
        errors.append(f"{where}: fonte non valida: {entry.get('source')!r}")
    try:
        lat = float(entry["lat"])
        lon = float(entry["lon"])
    except (KeyError, TypeError, ValueError):
        errors.append(f"{where}: coordinate non numeriche")
        return
    if not (ITALY_BOUNDS["lat_min"] <= lat <= ITALY_BOUNDS["lat_max"]):
        errors.append(f"{where}: latitudine fuori dall'Italia: {lat}")
    if not (ITALY_BOUNDS["lon_min"] <= lon <= ITALY_BOUNDS["lon_max"]):
        errors.append(f"{where}: longitudine fuori dall'Italia: {lon}")


def _validate_duplicates(entries: list[dict], errors: list[str]) -> None:
    for field in ("slug", "osm_id", "mic_id"):
        seen: dict[str, str] = {}
        for entry in entries:
            value = entry.get(field)
            if not value:
                continue
            if value in seen:
                errors.append(f"{field} duplicato: {value} ({seen[value]} e {entry['slug']})")
            seen[value] = entry["slug"]


def _validate_manual(entries: list[dict], errors: list[str]) -> None:
    by_slug = {entry["slug"]: entry for entry in entries}
    for slug, info in MANUAL_CINEMA_LOCATIONS.items():
        entry = by_slug.get(slug)
        if entry is None:
            errors.append(f"manca la sala manuale: {slug}")
            continue
        if entry["name"] != info["name"]:
            errors.append(f"{slug}: nome {entry['name']!r} != {info['name']!r}")
        if entry["city"] != info["city"]:
            errors.append(f"{slug}: città {entry['city']!r} != {info['city']!r}")
        try:
            distance = haversine_m(float(entry["lat"]), float(entry["lon"]), float(info["lat"]), float(info["lon"]))
        except (TypeError, ValueError):
            errors.append(f"{slug}: coordinate manuali illeggibili")
            continue
        if distance > 50:
            errors.append(f"{slug}: coordinate a {distance:.1f} m (oltre 50 m)")


def _validate_dedup(entries: list[dict], errors: list[str]) -> None:
    groups: dict[tuple[str, str], list[dict]] = {}
    for entry in entries:
        groups.setdefault((_city_key(entry), normalize_name(entry["name"])), []).append(entry)
    for group in groups.values():
        for first_index, first in enumerate(group):
            for second in group[first_index + 1 :]:
                if (first["status"] == "seasonal") != (second["status"] == "seasonal"):
                    continue
                distance = _distance(first, second)
                if distance < MAX_DISTANCE_SAME_NAME_M:
                    errors.append(
                        f"doppione: {first['slug']} e {second['slug']} a {distance:.1f} m "
                        f"({first['city']}, {first['name']})"
                    )


def _validate_platform_covered(entries: list[dict], meta: dict, errors: list[str]) -> None:
    """Le sale di piattaforma dichiarate in meta devono essere coperte e datate."""
    declared = meta.get("platform_covered")
    expected = sorted(PLATFORM_COVERED)
    if declared != expected:
        errors.append(f"meta.platform_covered non torna: {declared!r} != {expected!r}")
    by_slug = {entry["slug"]: entry for entry in entries}
    for slug, info in PLATFORM_COVERED.items():
        entry = by_slug.get(slug)
        if entry is None:
            errors.append(f"manca la sala di piattaforma: {slug}")
            continue
        if entry.get("status") != "covered":
            errors.append(f"{slug}: sala di piattaforma con stato {entry.get('status')!r}")
        if entry.get("verified_at") != info["verified_at"]:
            errors.append(f"{slug}: verified_at {entry.get('verified_at')!r} != {info['verified_at']!r}")
        expected_note = f"connettore {info['connector']} verificato il {info['verified_at']}"
        if expected_note not in (entry.get("note") or ""):
            errors.append(f"{slug}: nota senza «{expected_note}»")


def _validate_city_region(entries: list[dict], comuni: dict, errors: list[str]) -> None:
    """Rifiuta le voci il cui comune non appartiene alla regione dichiarata."""
    for entry in entries:
        regions = city_regions(comuni, entry["city"])
        if not regions or entry["region"] in regions:
            continue
        errors.append(
            f"{entry['slug']}: città {entry['city']} è in {', '.join(sorted(regions))}, non in {entry['region']}"
        )


def _validate_mic_osm_city(entries: list[dict], osm_records: list[dict], errors: list[str]) -> None:
    """Rifiuta i match MiC→OSM in cui l'OSM è di un'altra città."""
    osm_cities = {record["osm_id"]: record["city"] for record in osm_records if record.get("city")}
    for entry in entries:
        if entry.get("source") != "mic" or not entry.get("mic_id") or not entry.get("osm_id"):
            continue
        osm_city = osm_cities.get(entry["osm_id"])
        if osm_city is None:
            continue
        if normalize_text(entry["city"]) != normalize_text(osm_city):
            errors.append(f"{entry['slug']}: osm_id di un'altra città (MiC {entry['city']}, OSM {osm_city})")


def check_registry(
    path: Path = MASTER_JSON,
    osm_records: list[dict] | None = None,
    comuni: dict | None = None,
) -> list[str]:
    """Ritorna la lista degli errori; vuota se il registro è coerente."""
    errors: list[str] = []
    if not path.exists():
        return [f"manca il registro: {path}"]
    if osm_records is None:
        osm_records = load_osm_cache()[0]
    if comuni is None:
        comuni = load_comuni()
    try:
        registry = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        return [f"JSON non valido: {exc}"]
    entries = registry.get("cinemas")
    if not isinstance(entries, list):
        return ["campo 'cinemas' mancante o non è una lista"]
    if len(entries) < MIN_REGISTRY_SIZE:
        errors.append(f"registro troppo piccolo: {len(entries)} sale (minimo {MIN_REGISTRY_SIZE})")
    for index, entry in enumerate(entries):
        _validate_entry(entry, index, errors)
    _validate_city_region(entries, comuni, errors)
    _validate_mic_osm_city(entries, osm_records, errors)
    _validate_duplicates(entries, errors)
    _validate_manual(entries, errors)
    _validate_dedup(entries, errors)
    counts = _counts(entries)
    meta = registry.get("meta", {})
    _validate_platform_covered(entries, meta, errors)
    stats = meta.get("match_stats", {})
    if stats:
        if stats.get("mic_consumed", 0) + stats.get("mic_unmatched", 0) + stats.get("mic_incoherent", 0) != stats.get(
            "mic_unique", 0
        ):
            errors.append("match_stats MiC incoerenti")
        if stats.get("osm_consumed", 0) + stats.get("osm_only", 0) + stats.get("osm_skipped", 0) != stats.get(
            "osm_records", 0
        ):
            errors.append("match_stats OSM incoerenti")
    if counts["covered"] != COVERED_COUNT:
        errors.append(f"covered={counts['covered']}, atteso {COVERED_COUNT}")
    if meta.get("counts") != counts:
        errors.append(f"meta.counts non torna: {meta.get('counts')} != {counts}")
    by_region = _by_region(entries)
    if meta.get("by_region") != by_region:
        errors.append("meta.by_region non torna con le voci")
    present_regions = {entry["region"] for entry in entries}
    missing_regions = REGION_NAMES - present_regions
    if missing_regions:
        errors.append(f"regioni senza sale: {', '.join(sorted(missing_regions))}")
    return errors

"""CLI del registro nazionale delle sale cinematografiche.

La logica ? divisa in:
- `registry_data.py`: costanti, normalizzazione, lettura di MiC/comuni/26 sale;
- `registry_sources.py`: cache Overpass e caricamento OSM;
- `registry_merge.py`: fusione, deduplica e validazione.

Comandi:
    python -m scraper.tools.ingest_cinemas --source mic
    python -m scraper.tools.ingest_cinemas --source osm --region Umbria
    python -m scraper.tools.ingest_cinemas --source all
    python -m scraper.tools.ingest_cinemas --check

La cache dei sorgenti vive in `data/raw/`: con la cache presente il comando
non esce in rete. `--fetch-missing` scarica una regione alla volta le cache
mancanti, con attesa esponenziale; non ? il comportamento predefinito.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import requests

from scraper.tools import registry_sources
from scraper.tools.registry_data import (
    COMUNI_JSON,
    COVERED_COUNT,
    ITALY_BOUNDS,
    MASTER_JSON,
    MAX_DISTANCE_SAME_NAME_M,
    MIC_CSV,
    MIC_PDF,
    MIN_REGISTRY_SIZE,
    RAW_DIR,
    REGION_NAMES,
    REGIONS,
    REQUIRED_FIELDS,
    SOURCES,
    STATUSES,
    haversine_m,
    load_comuni,
    load_manual,
    load_mic,
    lookup_cap,
    lookup_city,
    name_score,
    normalize_name,
    normalize_text,
    slugify,
)
from scraper.tools.registry_merge import _by_region, _counts, build_registry, check_registry
from scraper.tools.registry_sources import (
    fetch_missing_regions,
    fetch_osm_region,
    load_osm_cache,
    osm_cache_path,
)

__all__ = [
    "COMUNI_JSON",
    "COVERED_COUNT",
    "ITALY_BOUNDS",
    "MAX_DISTANCE_SAME_NAME_M",
    "MIC_CSV",
    "MIC_PDF",
    "MIN_REGISTRY_SIZE",
    "RAW_DIR",
    "REGIONS",
    "REGION_NAMES",
    "REQUIRED_FIELDS",
    "SOURCES",
    "STATUSES",
    "_by_region",
    "_counts",
    "build_registry",
    "check_registry",
    "fetch_osm_region",
    "haversine_m",
    "load_comuni",
    "lookup_cap",
    "lookup_city",
    "main",
    "name_score",
    "normalize_name",
    "normalize_text",
    "registry_sources",
    "slugify",
]


def write_registry(registry: dict, path: Path = MASTER_JSON) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(registry, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def _build_from_sources(source: str, fetch: bool) -> tuple[dict, dict]:
    manual_records = load_manual()
    mic_records: list[dict] = []
    mic_meta: dict = {"rows": 0, "unique": 0, "duplicates": 0}
    osm_records: list[dict] = []
    osm_meta: dict = {"by_region": {}, "missing_regions": []}

    if source in ("mic", "all", "osm"):
        if MIC_CSV.exists():
            mic_records, mic_meta = load_mic()
        elif source == "mic":
            raise FileNotFoundError(f"manca il grezzo MiC: {MIC_CSV}")

    if source in ("osm", "all"):
        osm_records, osm_meta = load_osm_cache()
        if osm_meta["missing_regions"] and fetch:
            fetch_missing_regions(osm_meta["missing_regions"])
            osm_records, osm_meta = load_osm_cache()
    else:
        osm_records, osm_meta = [], {"by_region": {}, "missing_regions": []}

    comuni = load_comuni()
    registry, meta = build_registry(mic_records, osm_records, manual_records, osm_meta, mic_meta, comuni)
    return registry, meta


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Registro nazionale delle sale cinematografiche")
    parser.add_argument("--source", choices=("mic", "osm", "all"), default="all")
    parser.add_argument("--region", help="una sola regione (solo con --source osm)")
    parser.add_argument("--fetch-missing", action="store_true", help="scarica le cache Overpass mancanti")
    parser.add_argument("--force", action="store_true", help="riscarica la regione richiesta")
    parser.add_argument("--check", action="store_true", help="verifica il registro e esce 1 se incoerente")
    parser.add_argument("--master", type=Path, default=MASTER_JSON, help="percorso del registro")
    args = parser.parse_args(argv)

    if args.check:
        errors = check_registry(args.master)
        if errors:
            for error in errors:
                print(f"[check] {error}")
            return 1
        print(f"[check] registro coerente: {args.master}")
        return 0

    if args.region and args.source != "osm":
        parser.error("--region richiede --source osm")

    try:
        if args.source == "osm" and args.region:
            if args.force:
                fetch_osm_region(args.region, force=True)
            elif not osm_cache_path(args.region).exists():
                fetch_osm_region(args.region)
            registry, meta = _build_from_sources("all", fetch=False)
        else:
            registry, meta = _build_from_sources(args.source, fetch=args.fetch_missing)
    except (FileNotFoundError, RuntimeError, ValueError, requests.RequestException) as exc:
        print(f"[ingest] errore: {exc}", file=sys.stderr)
        return 1

    write_registry(registry, args.master)
    counts = meta["counts"]
    by_region = meta["by_region"]
    print(
        f"[ingest] registro scritto: {counts['total']} sale, "
        f"{counts['covered']} coperte, {counts['pending']} in attesa, "
        f"{counts['excluded']} escluse, {counts['seasonal']} stagionali"
    )
    print(f"[ingest] regioni: {len(by_region)}; MiC: {meta['sources']['mic'].get('unique', 0)} righe uniche")
    if meta["sources"]["osm"]["missing_regions"]:
        print(f"[ingest] cache OSM mancanti: {', '.join(meta['sources']['osm']['missing_regions'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

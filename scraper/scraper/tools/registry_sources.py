"""Cache Overpass e caricamento degli elementi OpenStreetMap."""

from __future__ import annotations

import json
from pathlib import Path
import time

import requests

from scraper.tools.registry_data import (
    OSM_URL,
    OVERPASS_BACKOFF_S,
    OVERPASS_RETRIES,
    OVERPASS_TIMEOUT_S,
    RAW_DIR,
    REGIONS,
    USER_AGENT,
)


def _osm_value(tags: dict, *keys: str) -> str | None:
    for key in keys:
        value = tags.get(key)
        if value:
            return str(value).strip()
    return None


def _osm_coordinates(element: dict) -> tuple[float, float] | None:
    if "lat" in element and "lon" in element:
        return float(element["lat"]), float(element["lon"])
    center = element.get("center")
    if center and "lat" in center and "lon" in center:
        return float(center["lat"]), float(center["lon"])
    return None


def _osm_status(tags: dict) -> tuple[str, str | None]:
    closed = any(key in tags for key in ("disused:amenity", "abandoned:amenity", "was:amenity"))
    if not closed and str(tags.get("opening_hours", "")).strip().lower() == "closed":
        closed = True
    if closed:
        return "excluded", "chiusa"
    seasonal = tags.get("open_air") == "yes" or tags.get("outdoor") == "yes" or tags.get("drive_in") == "yes"
    if seasonal:
        return "seasonal", "arena o drive-in all'aperto"
    return "pending", None


def load_osm_region(path: Path, region: str) -> list[dict]:
    """Legge la cache Overpass di una regione e normalizza gli elementi."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    records = []
    for element in payload.get("elements", []):
        tags = element.get("tags", {})
        name = " ".join(str(tags.get("name", "")).split())
        coordinates = _osm_coordinates(element)
        if not name or coordinates is None:
            continue
        lat, lon = coordinates
        status, note = _osm_status(tags)
        street = tags.get("addr:street")
        house_number = tags.get("addr:housenumber")
        address = " ".join(part for part in (street, house_number) if part)
        records.append(
            {
                "osm_id": f"{element.get('type')}/{element.get('id')}",
                "name": name,
                "city": _osm_value(tags, "addr:city", "addr:village", "addr:town", "addr:hamlet", "is_in:city"),
                "province": _osm_value(tags, "addr:province"),
                "region": region,
                "lat": lat,
                "lon": lon,
                "status": status,
                "source": "osm",
                "address": address or None,
                "website": _osm_value(tags, "website", "contact:website"),
                "phone": _osm_value(tags, "phone", "contact:phone"),
                "chain": _osm_value(tags, "brand"),
                "note": note,
                "_postcode": _osm_value(tags, "addr:postcode"),
            }
        )
    return records


def load_osm_cache() -> tuple[list[dict], dict]:
    """Legge tutte le cache regionali presenti; segnala quelle mancanti.

    `by_region` conta gli elementi grezzi (F3), `records_by_region` i record
    normalizzati: il file viene riletto, sono venti cache piccole.
    """
    records: list[dict] = []
    by_region: dict[str, int] = {}
    records_by_region: dict[str, int] = {}
    missing: list[str] = []
    for region in REGIONS:
        path = RAW_DIR / f"osm-{region['slug']}.json"
        if not path.exists():
            missing.append(region["name"])
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        by_region[region["name"]] = len(payload.get("elements", []))
        loaded = load_osm_region(path, region["name"])
        records.extend(loaded)
        records_by_region[region["name"]] = len(loaded)
    return records, {
        "by_region": by_region,
        "records_by_region": records_by_region,
        "missing_regions": missing,
    }


# ---------------------------------------------------------------------------
# Overpass: una regione alla volta
# ---------------------------------------------------------------------------


def osm_cache_path(region: str) -> Path:
    for item in REGIONS:
        if item["name"] == region:
            return RAW_DIR / f"osm-{item['slug']}.json"
    raise ValueError(f"regione sconosciuta: {region!r}")


def fetch_osm_region(region: str, force: bool = False) -> Path:
    """Scarica una sola regione. Se la cache esiste non esce in rete."""
    path = osm_cache_path(region)
    if path.exists() and not force:
        return path
    item = next(entry for entry in REGIONS if entry["name"] == region)
    query = f"""[out:json][timeout:300];
area["ISO3166-2"="{item["iso"]}"]["admin_level"="4"]->.a;
(node["amenity"="cinema"](area.a);
 way["amenity"="cinema"](area.a);
 relation["amenity"="cinema"](area.a););
out center tags;"""
    response = requests.post(
        OSM_URL,
        data={"data": query},
        headers={"User-Agent": USER_AGENT},
        timeout=OVERPASS_TIMEOUT_S,
    )
    if response.status_code != 200:
        raise RuntimeError(f"Overpass {region}: HTTP {response.status_code}")
    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError(f"Overpass {region}: risposta non JSON") from exc
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path


def fetch_missing_regions(missing: list[str]) -> None:
    """Scarica le regioni mancanti una alla volta, con attesa esponenziale."""
    for index, region in enumerate(missing):
        last_error: Exception | None = None
        for attempt in range(OVERPASS_RETRIES):
            if attempt:
                wait = OVERPASS_BACKOFF_S * (2 ** (attempt - 1))
                print(f"[ingest] Overpass {region}: attesa {wait}s prima del tentativo {attempt + 1}")
                time.sleep(wait)
            try:
                path = fetch_osm_region(region)
                print(f"[ingest] Overpass {region}: cache in {path.name}")
                last_error = None
                break
            except (RuntimeError, requests.RequestException) as exc:
                last_error = exc
                print(f"[ingest] Overpass {region}: {exc}")
        if last_error is not None:
            print(f"[ingest] Overpass {region}: non disponibile, si riprende in una prossima run")
        if index < len(missing) - 1:
            time.sleep(2)

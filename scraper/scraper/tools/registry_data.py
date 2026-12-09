"""Costanti, normalizzazione e lettura delle fonti del registro delle sale."""

from __future__ import annotations

import csv
from difflib import SequenceMatcher
import hashlib
import json
import math
from pathlib import Path
import re
import unicodedata

from scraper.config import BASE_DIR, MANUAL_CINEMA_LOCATIONS

DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
MASTER_JSON = DATA_DIR / "cinemas_master.json"
MIC_CSV = RAW_DIR / "mic-sale-storiche-2026-06.csv"
MIC_PDF = RAW_DIR / "mic-sale-storiche-2026-06.pdf"
COMUNI_JSON = RAW_DIR / "comuni-italiani.json"
COMUNI_URL = "https://raw.githubusercontent.com/matteocontrini/comuni-json/master/comuni.json"
COMUNI_LICENSE = (
    "Tabella di supporto ISTAT/ANCI (adattamento comuni-json): usata solo per "
    "comune, provincia e CAP; non è una fonte di sale"
)
MIC_URL = "https://cinema.cultura.gov.it/wp-content/uploads/2026/07/Elenco-Sale-Storiche-Attive_06-26.pdf"
MIC_LICENSE = (
    "Documento pubblico della PA: la pagina non dichiara una licenza; "
    "riuso con attribuzione a MiC - Direzione generale Cinema e audiovisivo"
)
OSM_URL = "https://overpass-api.de/api/interpreter"
OSM_LICENSE = "OpenStreetMap contributors, ODbL 1.0"
USER_AGENT = "CinePosto/1.0 (+https://github.com/Jysek/CinePosto; 55837328+Jysek@users.noreply.github.com)"
ACCESS_DATE = "2026-12-08"
SCHEMA_VERSION = 1
STATUSES = ("covered", "pending", "excluded", "seasonal")
SOURCES = ("mic", "osm", "manual")
# Correzioni manuali e datate: il dato grezzo non sa esprimere lo stato verificato a mano.
ENTRY_OVERRIDES = {
    "node/1942098827": {
        "status": "excluded",
        "verified_at": "2026-12-01",
        "note": "attività cinematografica cessata (verifica 2026-12-01); la presenza in OSM non prova che sia attivo",
    },
}
# Sale coperte da un connettore di piattaforma, verificate dal censimento del
# 2026-12-09: il registro le promuove a "covered" senza toccare la fonte
# anagrafica (OSM/MiC), che resta quella del dato.
PLATFORM_COVERED: dict[str, dict] = {
    "cinema-moretto-brescia": {
        "connector": "RegnoDelCinemaConnector",
        "verified_at": "2026-12-09",
    },
    "multisala-oz-brescia": {
        "connector": "RegnoDelCinemaConnector",
        "verified_at": "2026-12-09",
    },
    "notorious-cinemas-cagliari-cagliari": {
        "connector": "NotoriousCinemasConnector",
        "verified_at": "2026-12-09",
    },
    "notorious-cinemas-rovigo-rovigo": {
        "connector": "NotoriousCinemasConnector",
        "verified_at": "2026-12-09",
    },
}
REQUIRED_FIELDS = ("slug", "name", "city", "province", "region", "lat", "lon", "status", "source")
MIN_REGISTRY_SIZE = 800
COVERED_COUNT = len(MANUAL_CINEMA_LOCATIONS) + len(PLATFORM_COVERED)
MAX_DISTANCE_SAME_NAME_M = 150
MAX_DISTANCE_MANUAL_OSM_M = 250
MAX_INFERENCE_CITY_M = 3000
MAX_INFERENCE_PROVINCE_M = 15000
MATCH_SCORE_MIN = 0.55
MATCH_SCORE_UNIQUE_MIN = 0.8
AMBIGUOUS_MARGIN = 0.05
OVERPASS_TIMEOUT_S = 330
OVERPASS_RETRIES = 3
OVERPASS_BACKOFF_S = 30
EARTH_RADIUS_M = 6_371_000
ITALY_BOUNDS = {"lat_min": 35.0, "lat_max": 47.5, "lon_min": 6.0, "lon_max": 19.0}

REGIONS: tuple[dict[str, str], ...] = (
    {"name": "Valle d'Aosta", "iso": "IT-23", "slug": "valle-d-aosta", "mic_prefix": "01"},
    {"name": "Piemonte", "iso": "IT-21", "slug": "piemonte", "mic_prefix": "02"},
    {"name": "Lombardia", "iso": "IT-25", "slug": "lombardia", "mic_prefix": "03"},
    {"name": "Trentino-Alto Adige", "iso": "IT-32", "slug": "trentino-alto-adige", "mic_prefix": "05"},
    {"name": "Veneto", "iso": "IT-34", "slug": "veneto", "mic_prefix": "07"},
    {"name": "Friuli-Venezia Giulia", "iso": "IT-36", "slug": "friuli-venezia-giulia", "mic_prefix": "06"},
    {"name": "Liguria", "iso": "IT-42", "slug": "liguria", "mic_prefix": "04"},
    {"name": "Emilia-Romagna", "iso": "IT-45", "slug": "emilia-romagna", "mic_prefix": "08"},
    {"name": "Toscana", "iso": "IT-52", "slug": "toscana", "mic_prefix": "10"},
    {"name": "Umbria", "iso": "IT-55", "slug": "umbria", "mic_prefix": "11"},
    {"name": "Marche", "iso": "IT-57", "slug": "marche", "mic_prefix": "09"},
    {"name": "Lazio", "iso": "IT-62", "slug": "lazio", "mic_prefix": "12"},
    {"name": "Abruzzo", "iso": "IT-65", "slug": "abruzzo", "mic_prefix": "13"},
    {"name": "Molise", "iso": "IT-67", "slug": "molise", "mic_prefix": "14"},
    {"name": "Campania", "iso": "IT-72", "slug": "campania", "mic_prefix": "15"},
    {"name": "Puglia", "iso": "IT-75", "slug": "puglia", "mic_prefix": "16"},
    {"name": "Basilicata", "iso": "IT-77", "slug": "basilicata", "mic_prefix": "17"},
    {"name": "Calabria", "iso": "IT-78", "slug": "calabria", "mic_prefix": "18"},
    {"name": "Sicilia", "iso": "IT-82", "slug": "sicilia", "mic_prefix": "19"},
    {"name": "Sardegna", "iso": "IT-88", "slug": "sardegna", "mic_prefix": "20"},
)
REGION_NAMES = {region["name"] for region in REGIONS}
REGION_BY_SLUG = {region["slug"]: region["name"] for region in REGIONS}
MIC_REGION_LABELS = {
    "VAL D'AOSTA": "Valle d'Aosta",
    "PIEMONTE": "Piemonte",
    "LOMBARDIA": "Lombardia",
    "TRENTINO ALTO ADIGE": "Trentino-Alto Adige",
    "VENETO": "Veneto",
    "FRIULI VENEZIA GIULIA": "Friuli-Venezia Giulia",
    "LIGURIA": "Liguria",
    "EMILIA ROMAGNA": "Emilia-Romagna",
    "TOSCANA": "Toscana",
    "UMBRIA": "Umbria",
    "MARCHE": "Marche",
    "LAZIO": "Lazio",
    "ABRUZZO": "Abruzzo",
    "MOLISE": "Molise",
    "CAMPANIA": "Campania",
    "PUGLIA": "Puglia",
    "BASILICATA": "Basilicata",
    "CALABRIA": "Calabria",
    "SICILIA": "Sicilia",
    "SARDEGNA": "Sardegna",
}
COMUNE_REGION_FIXES = {
    "Trentino-Alto Adige/Südtirol": "Trentino-Alto Adige",
    "Valle d'Aosta/Vallée d'Aoste": "Valle d'Aosta",
}

TITLE_SMALL_WORDS = {
    "a",
    "al",
    "alla",
    "alle",
    "agli",
    "allo",
    "con",
    "da",
    "dal",
    "dalla",
    "dei",
    "del",
    "della",
    "delle",
    "degli",
    "di",
    "e",
    "ed",
    "fra",
    "gli",
    "i",
    "il",
    "in",
    "l",
    "la",
    "le",
    "lo",
    "per",
    "su",
    "tra",
}
CITY_FIXES = {
    "citta di castello": "Città di Castello",
    "citta' di castello": "Città di Castello",
    "sant angelo": "Sant'Angelo",
}
PROVINCE_FIXES = {
    "sudsardegna": "Sud Sardegna",
    "sud sardegna": "Sud Sardegna",
    "monza brianza": "Monza Brianza",
    "monzabrianza": "Monza Brianza",
    "valle d aosta vallee d aoste": "Aosta",
    "bolzano bozen": "Bolzano",
}
PROVINCE_BY_CITY = {
    "perugia": "Perugia",
    "corciano": "Perugia",
    "terni": "Terni",
    "bastia umbra": "Perugia",
    "todi": "Perugia",
    "foligno": "Perugia",
    "gubbio": "Perugia",
    "castiglione del lago": "Perugia",
    "spoleto": "Perugia",
    "narni": "Terni",
    "gualdo tadino": "Perugia",
    "orvieto": "Terni",
    "magione": "Perugia",
    "san giustino": "Perugia",
    "montone": "Perugia",
    "assisi": "Perugia",
    "citta di castello": "Perugia",
    "marsciano": "Perugia",
    "umbertide": "Perugia",
}
NAME_NOISE = {
    "cinema",
    "cinemas",
    "cinematografo",
    "teatro",
    "teatrale",
    "multisala",
    "multiplex",
    "sala",
    "sale",
    "nuovo",
    "nuova",
    "nuovi",
    "nuove",
    "spazio",
    "cityplex",
    "d",
    "l",
    "the",
    "di",
    "del",
    "della",
    "dei",
    "delle",
    "degli",
    "la",
    "il",
    "lo",
    "le",
    "al",
    "alla",
    "allo",
    "ai",
    "alle",
    "e",
    "ed",
    "essai",
}
CHAIN_KEYWORDS = {
    "the space": "The Space Cinema",
    "uci": "UCI Cinemas",
    "cinelandia": "Cinelandia",
    "comingsoon": "Comingsoon",
}


# ---------------------------------------------------------------------------
# Normalizzazione e confronto
# ---------------------------------------------------------------------------


def strip_accents(value: str) -> str:
    """Rimuove gli accenti senza toccare l'ordine delle lettere."""
    return "".join(char for char in unicodedata.normalize("NFKD", value) if not unicodedata.combining(char))


def normalize_text(value: str) -> str:
    """Forma confrontabile: minuscolo, senza punteggiatura, spazi singoli."""
    value = strip_accents(value).lower().replace("’", "'").replace("‘", "'")
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())


def normalize_name(value: str) -> str:
    """Toglie le parole generiche che non distinguono una sala dall'altra."""
    normalized = normalize_text(value)
    tokens = [token for token in normalized.split() if token not in NAME_NOISE]
    return " ".join(tokens) or normalized


def name_tokens(value: str) -> set[str]:
    return set(normalize_name(value).split())


def name_score(first: str, second: str) -> float:
    """Similarità lessicale fra due nomi, robusta a ordine e parole generiche."""
    first_tokens = name_tokens(first)
    second_tokens = name_tokens(second)
    if not first_tokens or not second_tokens:
        return 0.0
    if first_tokens == second_tokens:
        return 1.0
    intersection = first_tokens & second_tokens
    union = first_tokens | second_tokens
    jaccard = len(intersection) / len(union)
    sorted_first = " ".join(sorted(first_tokens))
    sorted_second = " ".join(sorted(second_tokens))
    sequence = SequenceMatcher(None, sorted_first, sorted_second).ratio()
    contained = 0.9 if first_tokens <= second_tokens or second_tokens <= first_tokens else 0.0
    return max(jaccard, sequence, contained)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distanza in metri fra due punti geografici."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def _capitalize_word(word: str) -> str:
    parts = re.split(r"([-'])", word)
    return "".join(part if part in ("-", "'") else part[:1].upper() + part[1:] for part in parts)


def title_case_it(value: str) -> str:
    """Maiuscole all'inizio delle parole, minuscole per gli articoli interni."""
    words = value.lower().split()
    result = []
    for index, word in enumerate(words):
        if index > 0 and word in TITLE_SMALL_WORDS:
            result.append(word)
        else:
            result.append(_capitalize_word(word))
    return " ".join(result)


def clean_name(value: str) -> str:
    value = re.sub(r"'\s+", "'", " ".join(value.split()))
    return title_case_it(value)


def clean_city(value: str) -> str:
    value = re.sub(r"'\s+", "'", " ".join(value.split()))
    key = normalize_text(value)
    return CITY_FIXES.get(key, title_case_it(value))


def clean_province(value: str) -> str:
    key = normalize_text(value)
    return PROVINCE_FIXES.get(key, title_case_it(value))


def slugify(value: str) -> str:
    value = strip_accents(value).lower().replace("'", "")
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-") or "cinema"


def region_name_from_mic(value: str) -> str:
    _, _, label = value.partition("-")
    key = " ".join(label.upper().split())
    try:
        return MIC_REGION_LABELS[key]
    except KeyError as exc:
        raise ValueError(f"regione MiC sconosciuta: {value!r}") from exc


# ---------------------------------------------------------------------------
# Lettura dei sorgenti
# ---------------------------------------------------------------------------


def load_mic(path: Path = MIC_CSV) -> tuple[list[dict], dict]:
    """Legge l'estratto CSV del PDF MiC e normalizza le righe."""
    if not path.exists():
        raise FileNotFoundError(f"manca il grezzo MiC: {path}")
    rows = list(csv.DictReader(path.read_text(encoding="utf-8").splitlines()))
    seen: set[tuple[str, str, str, str]] = set()
    records: list[dict] = []
    duplicates = 0
    for row in rows:
        name = clean_name(row.get("name", ""))
        city = clean_city(row.get("city", ""))
        province = clean_province(row.get("province", ""))
        region = region_name_from_mic(row.get("region", ""))
        if not name or not city or not province:
            continue
        key = (normalize_name(name), normalize_text(city), normalize_text(province), region)
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        digest = hashlib.sha1(f"{name}|{city}|{province}|{region}".encode()).hexdigest()[:12]
        records.append(
            {
                "mic_id": f"mic-{digest}",
                "name": name,
                "city": city,
                "province": province,
                "region": region,
            }
        )
    return records, {"rows": len(rows), "unique": len(records), "duplicates": duplicates}


def load_comuni(path: Path = COMUNI_JSON) -> dict:
    """Tabella di supporto comune -> provincia/regione e CAP -> provincia.

    Non è una fonte di sale: serve solo a normalizzare `addr:city` e
    `addr:postcode` di OSM nei campi obbligatori del registro.
    """
    if not path.exists():
        return {"city": {}, "cap": {}, "entries": 0}
    data = json.loads(path.read_text(encoding="utf-8"))
    city_index: dict[str, list[dict]] = {}
    cap_index: dict[str, list[dict]] = {}
    for item in data:
        name = clean_city(item.get("nome", ""))
        if not name:
            continue
        province = (
            (item.get("provincia") or {}).get("nome") or (item.get("cm") or {}).get("nome") or item.get("sigla", "")
        )
        region = _comune_region((item.get("regione") or {}).get("nome", ""))
        record = {
            "city": name,
            "province": clean_province(province) if province else "",
            "region": region,
            "sigla": item.get("sigla", ""),
        }
        city_index.setdefault(normalize_text(name), []).append(record)
        for cap in item.get("cap", []):
            normalized_cap = str(cap).strip()
            if normalized_cap:
                cap_index.setdefault(normalized_cap, []).append(record)
    return {"city": city_index, "cap": cap_index, "entries": len(data)}


def _comune_region(value: str) -> str:
    return COMUNE_REGION_FIXES.get(value, value)


def _filter_by_region(records: list[dict], region: str) -> list[dict]:
    return [record for record in records if record["region"] == region]


def lookup_city(comuni: dict, city: str, region: str) -> dict | None:
    records = comuni.get("city", {}).get(normalize_text(city))
    if not records:
        return None
    filtered = _filter_by_region(records, region)
    provinces = {record["province"] for record in filtered if record["province"]}
    if len(provinces) == 1:
        return filtered[0]
    return None


def lookup_cap(comuni: dict, postcode: str | None, region: str) -> dict | None:
    if not postcode:
        return None
    records = comuni.get("cap", {}).get(str(postcode).strip())
    if not records:
        return None
    filtered = _filter_by_region(records, region)
    provinces = {record["province"] for record in filtered if record["province"]}
    if len(provinces) != 1:
        return None
    cities = {record["city"] for record in filtered}
    return {
        "city": filtered[0]["city"] if len(cities) == 1 else None,
        "province": filtered[0]["province"],
        "region": filtered[0]["region"],
    }


def city_regions(comuni: dict, city: str) -> set[str]:
    """Regioni in cui esiste un comune con questo nome (vuoto se non risolve)."""
    records = comuni.get("city", {}).get(normalize_text(city), [])
    return {record["region"] for record in records if record.get("region")}


def load_manual() -> list[dict]:
    """Le 26 sale già coperte: slug e coordinate restano quelli di config.py."""
    records = []
    for slug, info in MANUAL_CINEMA_LOCATIONS.items():
        city = info["city"]
        province = PROVINCE_BY_CITY.get(normalize_text(city), "")
        records.append(
            {
                "slug": slug,
                "name": info["name"],
                "city": city,
                "province": province,
                "region": info.get("region", "Umbria"),
                "lat": float(info["lat"]),
                "lon": float(info["lon"]),
                "status": "covered",
                "source": "manual",
                "address": info.get("address"),
                "website": info.get("website"),
                "chain": _chain_from_name(info["name"]),
            }
        )
    return records


def _chain_from_name(name: str) -> str | None:
    """Catena dichiarata dal nome, solo su parole intere.

    Il confronto per sottostringa marcava «Cityplex Politeama Lucioli» come UCI
    (l-UCI-oli) e avrebbe mandato la sala al connettore sbagliato nei filtri per
    catena: qui il nome è già normalizzato in token e la keyword deve combaciare
    con una sequenza intera di token.
    """
    tokens = normalize_text(name).split()
    for keyword, chain in CHAIN_KEYWORDS.items():
        keyword_tokens = keyword.split()
        width = len(keyword_tokens)
        if any(tokens[index : index + width] == keyword_tokens for index in range(len(tokens) - width + 1)):
            return chain
    return None

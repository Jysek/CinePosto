"""Test del campo maps_place_url: ogni cinema manuale di CINEMA_LOCATIONS porta la
place URL di Google Maps e finisce — senza modifiche ai serializer — in
cinemas.json e nella validazione dell'output. Le sale di piattaforma del registro
non hanno la place URL: il campo resta opzionale.

Il campo è nato per aprire dall'app la scheda del **luogo salvato** su Maps (nome,
foto, recensioni) invece del pin di coordinate. Le URL sono state raccolte a mano
il 2026-09-25; le 7 schede allineate il 2026-12-03 portano nel segmento `/place/`
il nome ufficiale della pagina del cinema (per il Ridotto, che non ha una scheda
propria, il nome del Teatro Metastasio che lo ospita).
"""

import json
from pathlib import Path
import sys
import unicodedata
from urllib.parse import unquote_plus

import pytest

from scraper.config import CINEMA_LOCATIONS, MANUAL_CINEMA_LOCATIONS
from scraper.models import cinemas_to_json
from scraper.tools.registry_data import PLATFORM_COVERED
from validate_output import ERRORS, WARNINGS, validate_cinemas

# La validazione gira su un cinemas.json reale in output/: la si punta a una
# fixture temporanea per non dipendere dal file committato.
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"
CINEMAS_JSON = OUTPUT_DIR / "cinemas.json"

# Nome ufficiale che deve comparire nel segmento `/place/` della URL. Per il
# Ridotto il luogo su Maps è il Teatro Metastasio, che lo ospita.
OFFICIAL_MAPS_PLACE_NAMES = {
    "cinema-astra-gubbio": "Cinema Astra Gubbio",
    "cinema-sala-frau": "Cinema Sala Frau",
    "cinema-sala-pegasus": "Cinéma Sala Pegasus",
    "cinema-ridotto-assisi": "Teatro Metastasio",
    "multisala-corso": "Multisala Corso Orvieto",
    "multisala-politeama-clarici": "Multisala Politeama",
    "multisala-supercinema-clarici": "Multisala Supercinema",
}


def _ascii_lower(text: str) -> str:
    """Confronta i nomi senza dipendere da accenti e maiuscole."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(char for char in decomposed if not unicodedata.combining(char)).lower()


def _maps_place_name(url: str) -> str:
    """Estrae il nome del luogo dal segmento `/place/<nome>/@<lat>,<lon>`."""
    return unquote_plus(url.split("/place/", 1)[1].split("/@", 1)[0])


def test_cinemas_to_json_includes_maps_place_url_for_every_manual_cinema():
    """Le 26 sale manuali hanno una place URL che finisce intatta in cinemas.json.

    `cinemas_to_json` fa `{"slug": slug, **data}`: ogni chiave nuova in
    CINEMA_LOCATIONS si propaga da sola — il test lo garantisce, così nessuna
    evoluzione di contratto resta indietro per un filtro dimenticato.
    """
    result = cinemas_to_json(MANUAL_CINEMA_LOCATIONS)

    cinema_entries = result["cinemas"]
    slugs = [c["slug"] for c in cinema_entries]
    assert len(cinema_entries) == 26
    assert set(slugs) == set(MANUAL_CINEMA_LOCATIONS)

    for entry in cinema_entries:
        expected = MANUAL_CINEMA_LOCATIONS[entry["slug"]]["maps_place_url"]
        assert entry["maps_place_url"] == expected
        assert entry["maps_place_url"].startswith("https://www.google.com/maps/place/")


def test_cinemas_to_json_appends_platform_sales_without_maps_place_url():
    """Le 4 sale di piattaforma entrano in cinemas.json senza place URL.

    Il campo resta opzionale: nessuna URL Maps inventata per sale che non hanno
    una scheda luogo verificata.
    """
    result = cinemas_to_json(CINEMA_LOCATIONS)

    cinema_entries = result["cinemas"]
    assert len(cinema_entries) == 30
    by_slug = {entry["slug"]: entry for entry in cinema_entries}
    assert set(PLATFORM_COVERED) <= set(by_slug)
    for slug in PLATFORM_COVERED:
        assert "maps_place_url" not in by_slug[slug]


@pytest.mark.parametrize(("slug", "official_name"), OFFICIAL_MAPS_PLACE_NAMES.items())
def test_maps_place_url_contains_the_official_place_name(slug, official_name):
    """Le 7 schede allineate aprono il luogo con il nome ufficiale della pagina."""
    place_name = _maps_place_name(CINEMA_LOCATIONS[slug]["maps_place_url"])
    assert _ascii_lower(official_name) in _ascii_lower(place_name), (
        f"{slug}: atteso «{official_name}» in «{place_name}»"
    )


def test_validate_output_accepts_the_committed_cinemas_except_known_platform_warnings():
    """Il cinemas.json committato è valido: nessun errore.

    Delle 30 sale, le 4 di piattaforma non hanno una place URL curata a mano: la
    mancanza è un warning dichiarato (docs/scraper/architecture.md). Per le 26
    manuali il warning non deve comparire.
    """
    WARNINGS.clear()
    ERRORS.clear()
    validate_cinemas()

    assert ERRORS == []
    platform_warnings = {
        f"Cinema '{CINEMA_LOCATIONS[slug]['name']}': maps_place_url mancante" for slug in PLATFORM_COVERED
    }
    url_warnings = {w for w in WARNINGS if "maps_place_url" in w}
    assert url_warnings == platform_warnings


def test_validate_output_warns_when_maps_place_url_missing(tmp_path):
    """Un cinema senza maps_place_url è un warning, non un errore: il campo è
    opzionale (un cinema senza URL non è un dato rotto) ma la mancanza si segnala."""
    data = {
        "cinemas": [
            {
                "slug": "test-sala",
                "name": "Sala Test",
                "lat": 43.0,
                "lon": 12.0,
                "website": "https://example.com",
                "province": "Perugia",
            }
        ]
    }
    fake = tmp_path / "cinemas.json"
    fake.write_text(json.dumps(data), encoding="utf-8")

    real = sys.modules["validate_output"].CINEMAS_JSON
    sys.modules["validate_output"].CINEMAS_JSON = fake
    try:
        WARNINGS.clear()
        ERRORS.clear()
        validate_cinemas()

        assert any("maps_place_url mancante" in w for w in WARNINGS)
        assert ERRORS == []
    finally:
        sys.modules["validate_output"].CINEMAS_JSON = real


def test_validate_output_errors_when_maps_place_url_is_malformed(tmp_path):
    """Una URL di altra forma (per esempio una ricerca per coordinate) invierebbe
    l'utente al pin senza scheda del luogo: è un errore critico, non un stile."""
    data = {
        "cinemas": [
            {
                "slug": "sala-rotta",
                "name": "Sala Rotta",
                "lat": 43.0,
                "lon": 12.0,
                "website": "https://example.com",
                "province": "Perugia",
                "maps_place_url": "https://www.google.com/maps/search/?api=1&query=43.0,12.0",
            }
        ]
    }
    fake = tmp_path / "cinemas.json"
    fake.write_text(json.dumps(data), encoding="utf-8")

    real = sys.modules["validate_output"].CINEMAS_JSON
    sys.modules["validate_output"].CINEMAS_JSON = fake
    try:
        WARNINGS.clear()
        ERRORS.clear()
        validate_cinemas()

        assert any("maps_place_url malformata" in e for e in ERRORS)
    finally:
        sys.modules["validate_output"].CINEMAS_JSON = real

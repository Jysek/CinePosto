"""Test degli asset PWA committati in `deploy/web`.

Vivono in `deploy/tests` perche' e' l'unica suite che vede la cartella `deploy`
montata nel container (`make deploy-test`, stesso mount della CI). Leggono i
file veri del repository (manifest, icone, immagine social, pagina offline,
service worker) e verificano quello che vede un utente o un crawler.
"""

import json
from pathlib import Path
import struct

import pytest

WEB_DIR = Path(__file__).resolve().parents[1] / "web"


def _png_size(path: Path) -> tuple[int, int]:
    """Larghezza e altezza dall'header IHDR: niente Pillow, si verifica il file vero."""
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"{path.name}: non e' un PNG"
    assert data[12:16] == b"IHDR", f"{path.name}: manca il chunk IHDR"
    width, height = struct.unpack(">II", data[16:24])
    return width, height


@pytest.fixture(scope="module")
def manifest() -> dict:
    """Manifest deserializzato una volta: ogni test asserisce un gruppo di campi."""
    with (WEB_DIR / "manifest.json").open(encoding="utf-8") as handle:
        return json.load(handle)


def test_manifest_declares_installable_app_fields(manifest):
    assert manifest["name"] == "CinePosto"
    assert manifest["short_name"] == "CinePosto"
    assert manifest["description"].strip()
    assert manifest["start_url"] == "/"
    assert manifest["scope"] == "/"
    assert manifest["display"] == "standalone"
    assert manifest["orientation"] == "portrait"
    assert manifest["background_color"] == "#141414"
    assert manifest["theme_color"] == "#141414"
    assert manifest["lang"] == "it"


def test_manifest_description_names_italy_and_not_umbria(manifest):
    """La descrizione installabile parla del prodotto nazionale, non della sola Umbria."""
    description = manifest["description"]

    assert "Italia" in description
    assert "umbria" not in description.lower()


def test_manifest_icons_are_png_with_the_declared_real_sizes(manifest):
    icons = manifest["icons"]
    assert len(icons) == 2
    assert {icon["sizes"] for icon in icons} == {"192x192", "512x512"}

    for icon in icons:
        assert icon["type"] == "image/png"
        # Il manifest e' servito da /: i percorsi sono assoluti.
        assert icon["src"].startswith("/")
        expected = tuple(int(value) for value in icon["sizes"].split("x"))
        icon_path = WEB_DIR / icon["src"].lstrip("/")
        assert icon_path.is_file(), f"manca {icon_path}"
        assert _png_size(icon_path) == expected


def test_social_preview_is_1200_by_630():
    assert _png_size(WEB_DIR / "og.png") == (1200, 630)


def test_social_preview_svg_copy_names_italy_and_not_umbria():
    """Titolo, tagline e riga grande dell'SVG dicono lo stesso perimetro nazionale del PNG."""
    svg = (WEB_DIR / "og.svg").read_text(encoding="utf-8")

    assert "CinePosto - La programmazione dei cinema in Italia" in svg
    # Il titolo e la riga grande ripetono la stessa frase; la tagline e' maiuscola
    # e sfuggirebbe a un controllo case-sensitive.
    assert svg.count("La programmazione dei cinema in Italia") == 2
    assert "TROVA IL TUO CINEMA IN ITALIA" in svg
    assert "umbria" not in svg.lower()


def test_offline_page_has_the_message_and_a_retry_button():
    html = (WEB_DIR / "offline.html").read_text(encoding="utf-8")
    assert "Sei offline" in html
    assert "location.reload()" in html
    # Nessuna risorsa esterna: la pagina deve reggere davvero senza rete.
    assert "<link" not in html
    assert "<script" not in html


def test_service_worker_is_network_first_for_navigation_and_never_precaches_html():
    source = (WEB_DIR / "sw.js").read_text(encoding="utf-8")
    assert "addEventListener('fetch'" in source
    assert "request.mode === 'navigate'" in source
    assert "'/offline.html'" in source
    assert "skipWaiting()" in source
    assert "clients.claim()" in source
    # L'HTML non deve mai essere servito da una copia vecchia: non sta nel precache.
    assert "/index.html" not in source

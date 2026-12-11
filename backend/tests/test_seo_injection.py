"""Test dell'iniezione SEO nel `spa_fallback`: HTML trasformato, asset intatti.

L'app si costruisce con `create_app()` dopo aver puntato `WEB_DIST` a una cartella
temporanea che imita l'export di Expo: cosi' si prova il vero catch-all senza
dipendere da `app/dist` ne' dal DB di produzione. Il DB resta quello in-memory
della fixture `engine`, iniettato con l'override di `get_db`.
"""

import json
import re
from urllib.parse import quote, urlsplit

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import sessionmaker

from app.config import get_settings
from app.database import get_db
from app.main import create_app
from app.services import seo_service

BASE_URL = "https://test.example"

# L'export reale di Expo dichiara `lang="en"` (`app/dist/index.html`): la fixture
# imita quell'export, non un HTML gia' corretto, altrimenti il difetto non si vede.
INDEX_HTML = (
    "<!doctype html>"
    '<html lang="en">'
    "<head>"
    '<meta charset="utf-8" />'
    "<title>CinePosto</title>"
    "</head>"
    "<body>"
    '<div id="root">MARKER-SPA</div>'
    "</body>"
    "</html>"
)

ASSET_JS = "console.log('asset-intatto');\n"


@pytest.fixture
def web_dist(tmp_path, monkeypatch):
    """Cartella `WEB_DIST` temporanea: index.html e un asset sotto /_expo."""
    root = tmp_path / "web"
    (root / "_expo").mkdir(parents=True)
    (root / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    (root / "_expo" / "app.js").write_text(ASSET_JS, encoding="utf-8")
    (root / "manifest.json").write_text('{"name": "CinePosto"}', encoding="utf-8")
    (root / "sw.js").write_text("self.addEventListener('fetch', function () {});", encoding="utf-8")
    monkeypatch.setenv("WEB_DIST", str(root))
    monkeypatch.setenv("PUBLIC_BASE_URL", BASE_URL)
    monkeypatch.setenv("ANALYTICS_SRC", "")
    return root


@pytest.fixture
def seo_client(engine, web_dist):
    """TestClient sull'app ricostruita con la WEB_DIST temporanea e il DB in-memory.

    Niente `with TestClient(...)`: il lifespan addestrato alla produzione
    (migrazioni sul DB della CWD) non serve a questi test e non deve toccarlo.
    Il rate limiter assente e' gestito dal middleware (nessun limite applicato).
    """
    get_settings.cache_clear()
    seo_app = create_app()
    TestSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    def _override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    seo_app.dependency_overrides[get_db] = _override_get_db
    yield TestClient(seo_app)
    seo_app.dependency_overrides.clear()
    get_settings.cache_clear()


def _json_ld_blocks(html: str) -> list[dict]:
    """Estrae e decodifica i blocchi JSON-LD: asserire sul dato, non sulla stringa."""
    payloads = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, flags=re.DOTALL)
    return [json.loads(payload) for payload in payloads]


def test_film_route_injects_title_og_meta_and_json_ld(seo_client, session, sample_film):
    response = seo_client.get(f"/film/{sample_film.id}")

    assert response.status_code == 200
    body = response.text
    # L'export Expo ha gia' un <title>CinePosto</title>: se restasse, il documento
    # avrebbe due titoli e i crawler leggerebbero il primo (quello generico).
    assert body.count("<title") == 1
    assert "<title>CinePosto</title>" not in body
    assert f"<title>{sample_film.title}" in body
    # L'HTML servito dichiara la lingua italiana anche sui deep link.
    assert '<html lang="it">' in body
    assert 'property="og:title"' in body
    assert f'content="{BASE_URL}/film/{sample_film.id}"' in body
    blocks = _json_ld_blocks(body)
    assert len(blocks) == 1
    assert blocks[0]["@type"] == "Movie"
    assert blocks[0]["name"] == sample_film.title
    # Il corpo della SPA resta quello dell'export: l'iniezione sta solo nella testa.
    assert 'id="root">MARKER-SPA</div>' in body
    assert body.index("MARKER-SPA") > body.index("</head>")


def test_film_og_image_is_served_from_our_host(seo_client, sample_film):
    """og:image e twitter:image puntano al proxy sul nostro dominio, non al CDN del poster."""
    response = seo_client.get(f"/film/{sample_film.id}")

    og_image = re.search(r'<meta property="og:image" content="([^"]+)">', response.text)
    twitter_image = re.search(r'<meta name="twitter:image" content="([^"]+)">', response.text)
    assert og_image is not None
    assert twitter_image is not None
    assert og_image.group(1) == twitter_image.group(1)

    parsed = urlsplit(og_image.group(1))
    assert parsed.netloc == "test.example"
    assert parsed.path == "/api/v1/img/poster"
    assert parsed.query == f"u={quote(sample_film.poster_url, safe='')}"


def test_served_html_declares_italian_language(seo_client):
    """L'export dichiara `lang="en"`: l'HTML servito deve dire italiano, una volta sola."""
    body = seo_client.get("/").text

    html_tags = re.findall(r"<html\b[^>]*>", body, flags=re.IGNORECASE)
    assert html_tags == ['<html lang="it">']
    assert 'lang="en"' not in body


def test_inject_head_is_idempotent_on_language():
    """Due passaggi di `inject_head` non duplicano l'attributo e restano identici."""
    once = seo_service.inject_head(INDEX_HTML, "<title>CinePosto</title>")
    twice = seo_service.inject_head(once, "<title>CinePosto</title>")

    assert twice == once
    assert twice.count('lang="it"') == 1
    assert 'lang="en"' not in twice


def test_inject_head_adds_language_when_html_tag_has_none():
    """Un `<html>` senza `lang` riceve l'attributo italiano."""
    document = "<!doctype html><html><head><title>CinePosto</title></head><body>MARKER</body></html>"

    result = seo_service.inject_head(document, "")

    assert result.startswith('<!doctype html><html lang="it">')
    assert result.count("lang=") == 1


def test_inject_head_without_html_tag_does_not_invent_it():
    """Senza tag `<html>` il documento resta com'e': non si aggiunge una struttura."""
    document = "<!doctype html><head><title>CinePosto</title></head><body>MARKER</body>"

    result = seo_service.inject_head(document, '<meta name="description" content="x">')

    assert "<html" not in result
    assert '<meta name="description" content="x">' in result


def test_cinema_route_injects_movie_theater_json_ld(seo_client, session, sample_cinema):
    response = seo_client.get(f"/cinema/{sample_cinema.slug}")

    assert response.status_code == 200
    assert sample_cinema.name in response.text
    blocks = _json_ld_blocks(response.text)
    assert blocks[0]["@type"] == "MovieTheater"


def test_home_route_has_manifest_theme_color_and_service_worker(seo_client):
    response = seo_client.get("/")

    assert response.status_code == 200
    body = response.text
    assert 'rel="manifest" href="/manifest.json"' in body
    assert 'name="theme-color" content="#141414"' in body
    assert "'serviceWorker' in navigator" in body
    assert "serviceWorker.register('/sw.js')" in body
    # I tag iOS chiudono il pacchetto "installabile come app".
    assert 'name="apple-mobile-web-app-capable" content="yes"' in body
    assert 'name="apple-mobile-web-app-title" content="CinePosto"' in body


def test_html_has_short_cache_control_and_weak_etag(seo_client):
    response = seo_client.get("/")

    assert response.headers["cache-control"] == "public, max-age=60"
    assert response.headers["etag"].startswith('W/"')


def test_second_request_with_if_none_match_returns_304(seo_client):
    first = seo_client.get("/film/1")
    etag = first.headers["etag"]

    second = seo_client.get("/film/1", headers={"If-None-Match": etag})

    assert second.status_code == 304
    assert second.content == b""
    assert second.headers["etag"] == etag
    assert second.headers["cache-control"] == "public, max-age=60"


def test_expo_asset_is_served_identical(seo_client):
    response = seo_client.get("/_expo/app.js")

    assert response.status_code == 200
    assert response.text == ASSET_JS
    assert response.headers["content-type"].startswith("text/javascript")


def test_unknown_film_route_is_home_with_noindex(seo_client):
    response = seo_client.get("/film/999999")

    assert response.status_code == 200
    assert 'content="noindex,follow"' in response.text


def test_manifest_and_service_worker_are_served_with_the_right_mime(seo_client):
    manifest = seo_client.get("/manifest.json")
    service_worker = seo_client.get("/sw.js")

    assert manifest.status_code == 200
    assert manifest.headers["content-type"] == "application/manifest+json"
    assert manifest.headers["cache-control"] == "public, max-age=3600"
    assert service_worker.status_code == 200
    assert service_worker.headers["content-type"].startswith("text/javascript")
    assert service_worker.headers["cache-control"] == "no-cache"


def test_missing_pwa_files_return_404(seo_client, web_dist):
    (web_dist / "manifest.json").unlink()
    (web_dist / "sw.js").unlink()

    assert seo_client.get("/manifest.json").status_code == 404
    assert seo_client.get("/sw.js").status_code == 404


def test_pwa_files_are_404_without_web_dist(engine, monkeypatch):
    """Sulla VM con Caddy davanti non c'e' export: le rotte non inventano file."""
    monkeypatch.delenv("WEB_DIST", raising=False)
    monkeypatch.setenv("PUBLIC_BASE_URL", BASE_URL)
    get_settings.cache_clear()
    client = _client_for_engine(engine)

    assert client.get("/manifest.json").status_code == 404
    assert client.get("/sw.js").status_code == 404
    # robots e sitemap sono generati: esistono anche senza un export da servire.
    assert client.get("/robots.txt").status_code == 200
    assert client.get("/sitemap.xml").status_code == 200
    get_settings.cache_clear()


def _client_for_engine(engine) -> TestClient:
    """App nuova con `get_db` puntato al DB in-memory del test (lifespan non eseguito)."""
    seo_app = create_app()
    TestSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    def _override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    seo_app.dependency_overrides[get_db] = _override_get_db
    return TestClient(seo_app)


def test_head_for_path_returns_a_cache_version(session, web_dist):
    """La versione e' quella della run (o `no-run`): la cache del padre la usa come chiave."""
    _head, version = seo_service.head_for_path(session, "/", BASE_URL, "")

    assert version == "no-run"

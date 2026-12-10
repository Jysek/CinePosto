"""Test dell'analisi condizionale (passo 8) e della validazione in Settings.

Il brief vieta cookie e tracker: con `ANALYTICS_SRC` vuota non si inietta nulla,
con un valore si inietta un solo `<script async>`. Il fornitore lo sceglie chi
configura: il codice non ne nomina nessuno.
"""

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest
from sqlalchemy.orm import sessionmaker

from app.config import Settings, get_settings
from app.database import get_db
from app.main import create_app

BASE_URL = "https://test.example"

INDEX_HTML = '<!doctype html><html><head><title>CinePosto</title></head><body><div id="root"></div></body></html>'


@pytest.fixture
def web_dist(tmp_path, monkeypatch):
    root = tmp_path / "web"
    root.mkdir()
    (root / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    monkeypatch.setenv("WEB_DIST", str(root))
    monkeypatch.setenv("PUBLIC_BASE_URL", BASE_URL)
    return root


@pytest.fixture
def analytics_client(engine, web_dist, monkeypatch):
    """Factory: un'app nuova per ogni valore di ANALYTICS_SRC da provare."""

    def _build(src: str) -> TestClient:
        monkeypatch.setenv("ANALYTICS_SRC", src)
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
        return TestClient(seo_app)

    yield _build
    get_settings.cache_clear()


def test_empty_analytics_source_injects_no_script(analytics_client):
    client = analytics_client("")

    body = client.get("/").text

    assert "<script async" not in body
    assert "document.cookie" not in body


def test_analytics_source_injects_exactly_one_async_script(analytics_client):
    client = analytics_client("https://example.com/a.js")

    body = client.get("/").text

    assert body.count("<script async") == 1
    assert 'src="https://example.com/a.js"' in body
    assert "document.cookie" not in body


def test_analytics_source_is_escaped_in_the_src_attribute(analytics_client):
    client = analytics_client('https://example.com/a.js?x="<script>')

    body = client.get("/").text

    assert body.count("<script async") == 1
    assert 'src="https://example.com/a.js?x=&quot;&lt;script&gt;"' in body


def test_settings_accept_an_empty_analytics_source():
    settings = Settings(_env_file=None, analytics_src="   ")

    assert settings.analytics_src == ""


def test_settings_refuse_a_non_https_analytics_source():
    with pytest.raises(ValidationError, match="ANALYTICS_SRC"):
        Settings(_env_file=None, analytics_src="http://example.com/a.js")


def test_settings_normalize_the_public_base_url():
    settings = Settings(_env_file=None, public_base_url="https://cineposto.fly.dev/")

    assert settings.public_base_url == "https://cineposto.fly.dev"


def test_settings_refuse_a_relative_public_base_url():
    with pytest.raises(ValidationError, match="PUBLIC_BASE_URL"):
        Settings(_env_file=None, public_base_url="cineposto.fly.dev")

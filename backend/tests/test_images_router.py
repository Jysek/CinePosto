"""Test del router `GET /api/v1/img/poster`, senza rete.

`fetch_poster` è sempre sostituito con uno spy nei percorsi che arrivano al
servizio: l'unica richiesta reale del test è quella al TestClient ASGI.
"""

from app.config import Settings
from app.main import app
from app.middleware.ratelimit import RateLimiter
from app.models import Film
from app.routers import images as images_router
from app.services import poster_proxy

POSTER_URL = "https://images.example/p.jpg"
BODY = b"\xff\xd8\xff\xe0locandina"


def _configure(monkeypatch, cache_dir) -> Settings:
    """Sostituisce le Settings del router: cache temporanea e allowlist vuota."""
    settings = Settings(
        _env_file=None,
        env="development",
        admin_token="t" * 32,
        poster_allowed_hosts="",
        poster_cache_dir=cache_dir,
    )
    monkeypatch.setattr(images_router, "get_settings", lambda: settings)
    return settings


def test_empty_allowlist_is_403(client, tmp_path, monkeypatch):
    _configure(monkeypatch, tmp_path)

    response = client.get("/api/v1/img/poster", params={"u": "https://example.org/x.jpg"})

    assert response.status_code == 403


def test_missing_url_is_422(client):
    response = client.get("/api/v1/img/poster")

    assert response.status_code == 422


def test_poster_from_a_db_host_is_served_with_immutable_cache_headers(client, session, tmp_path, monkeypatch):
    session.add(
        Film(
            title="Film con locandina",
            title_normalized="film con locandina",
            year=2026,
            poster_url=POSTER_URL,
        )
    )
    session.commit()
    settings = _configure(monkeypatch, tmp_path)
    seen: dict = {}

    async def fake_fetch(url, *, allowlist, cache_dir, timeout, max_bytes, max_cache_bytes, transport=None):
        seen.update(
            url=url,
            allowlist=set(allowlist),
            cache_dir=cache_dir,
            timeout=timeout,
            max_bytes=max_bytes,
            max_cache_bytes=max_cache_bytes,
        )
        return BODY, "image/jpeg"

    monkeypatch.setattr(poster_proxy, "fetch_poster", fake_fetch)

    response = client.get("/api/v1/img/poster", params={"u": POSTER_URL})

    assert response.status_code == 200
    assert response.content == BODY
    assert response.headers["content-type"] == "image/jpeg"
    assert response.headers["cache-control"] == "public, max-age=2592000, immutable"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert "etag" not in response.headers
    assert seen["url"] == POSTER_URL
    assert "images.example" in seen["allowlist"]
    assert seen["cache_dir"] == settings.resolved_poster_cache_dir
    assert seen["timeout"] == settings.poster_timeout_seconds
    assert seen["max_bytes"] == settings.poster_max_bytes
    assert seen["max_cache_bytes"] == settings.poster_cache_max_bytes


def test_missing_poster_is_404_with_empty_body(client, tmp_path, monkeypatch):
    _configure(monkeypatch, tmp_path)

    async def fake_fetch(url, *, allowlist, cache_dir, timeout, max_bytes, max_cache_bytes, transport=None):
        raise poster_proxy.PosterNotFound("non raggiungibile")

    monkeypatch.setattr(poster_proxy, "fetch_poster", fake_fetch)

    response = client.get("/api/v1/img/poster", params={"u": POSTER_URL})

    assert response.status_code == 404
    assert response.content == b""


def test_poster_does_not_consume_the_rate_limit_and_has_no_etag(client, tmp_path, monkeypatch):
    _configure(monkeypatch, tmp_path)

    async def fake_fetch(url, *, allowlist, cache_dir, timeout, max_bytes, max_cache_bytes, transport=None):
        return BODY, "image/png"

    monkeypatch.setattr(poster_proxy, "fetch_poster", fake_fetch)
    app.state.rate_limiter = RateLimiter(1, 60)

    assert client.get("/api/v1/cinema").status_code == 200

    response = client.get("/api/v1/img/poster", params={"u": POSTER_URL})

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert "etag" not in response.headers

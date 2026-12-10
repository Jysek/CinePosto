"""Test per ETag debole e Cache-Control sulle letture pubbliche.

Copre anche l'ordine dei middleware: l'ETag deve nascere dal JSON non
compresso e CORS deve restare lo strato più esterno (header sui 304).
"""

from app.models import Cinema

# Contratto del brief (B7): 60 s di copia fresca + 300 s di stale-while-revalidate.
CACHE_CONTROL = "public, max-age=60, stale-while-revalidate=300"


def _add_many_cinemas(session, count: int = 12) -> None:
    """Supera la soglia gzip (1024 byte) per provare l'ordine ETag/GZip."""
    for index in range(count):
        session.add(
            Cinema(
                slug=f"cinema-{index}",
                name=f"Cinema {index}",
                city="Perugia",
                address="Via Test 1",
                region="Umbria",
                lat=43.1,
                lon=12.4,
            )
        )
    session.commit()


def test_two_identical_gets_share_etag_and_cache_control(client, sample_cinema):
    url = f"/api/v1/cinema/{sample_cinema.slug}"

    first = client.get(url)
    second = client.get(url)

    assert first.status_code == second.status_code == 200
    assert first.headers["etag"] == second.headers["etag"]
    assert first.headers["etag"].startswith('W/"')
    assert first.headers["cache-control"] == CACHE_CONTROL
    assert second.headers["cache-control"] == CACHE_CONTROL


def test_if_none_match_returns_304_with_empty_body_and_headers(client, sample_cinema):
    url = f"/api/v1/cinema/{sample_cinema.slug}"
    etag = client.get(url).headers["etag"]

    cached = client.get(url, headers={"If-None-Match": etag})

    assert cached.status_code == 304
    assert cached.content == b""
    assert cached.headers["etag"] == etag
    assert cached.headers["cache-control"] == CACHE_CONTROL


def test_if_none_match_accepts_list_and_wildcard(client, sample_cinema):
    url = f"/api/v1/cinema/{sample_cinema.slug}"
    etag = client.get(url).headers["etag"]

    listed = client.get(url, headers={"If-None-Match": f'W/"altro", {etag}'})
    assert listed.status_code == 304

    wildcard = client.get(url, headers={"If-None-Match": "*"})
    assert wildcard.status_code == 304


def test_non_matching_if_none_match_returns_full_response(client, sample_cinema):
    url = f"/api/v1/cinema/{sample_cinema.slug}"

    resp = client.get(url, headers={"If-None-Match": 'W/"diverso"'})

    assert resp.status_code == 200
    assert resp.json()["slug"] == sample_cinema.slug


def test_etag_is_identical_with_and_without_gzip(client, session):
    _add_many_cinemas(session)

    identity = client.get("/api/v1/cinema", headers={"Accept-Encoding": "identity"})
    gzipped = client.get("/api/v1/cinema", headers={"Accept-Encoding": "gzip"})

    assert identity.status_code == gzipped.status_code == 200
    # GZip è attivo sopra l'ETag: la risposta grande viene davvero compressa...
    assert "content-encoding" not in identity.headers
    assert gzipped.headers["content-encoding"] == "gzip"
    # ...ma l'hash è calcolato sul JSON non compresso: ETag identico.
    assert identity.headers["etag"] == gzipped.headers["etag"]


def test_health_has_no_cache_headers(client):
    resp = client.get("/health")

    assert resp.status_code == 200
    assert "etag" not in resp.headers
    assert "cache-control" not in resp.headers


def test_image_proxy_has_no_etag(client):
    # Con l'allowlist vuota il proxy risponde 403: l'importante è che non sia cachato.
    resp = client.get("/api/v1/img/poster", params={"u": "https://example.org/x.jpg"})

    assert resp.status_code == 403
    assert "etag" not in resp.headers
    assert "cache-control" not in resp.headers


def test_admin_post_has_no_etag(client):
    resp = client.post("/api/v1/admin/reimport", headers={"X-Admin-Token": "sbagliato"})

    assert resp.status_code == 403
    assert "etag" not in resp.headers
    assert "cache-control" not in resp.headers


def test_different_endpoints_have_different_etags(client, sample_cinema):
    list_response = client.get("/api/v1/cinema")
    detail_response = client.get(f"/api/v1/cinema/{sample_cinema.slug}")

    assert list_response.status_code == detail_response.status_code == 200
    assert list_response.headers["etag"] != detail_response.headers["etag"]


def test_304_keeps_cors_headers(client, sample_cinema):
    origin = "http://localhost:8081"
    url = f"/api/v1/cinema/{sample_cinema.slug}"
    etag = client.get(url, headers={"Origin": origin}).headers["etag"]

    resp = client.get(url, headers={"Origin": origin, "If-None-Match": etag})

    assert resp.status_code == 304
    assert resp.headers["access-control-allow-origin"] == origin

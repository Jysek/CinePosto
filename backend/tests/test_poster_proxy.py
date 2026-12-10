"""Test del proxy locandine: allowlist, guardia SSRF, cache e limiti.

Nessuna richiesta esce in rete: ogni test usa `httpx.MockTransport`, e gli host
finti hanno la risoluzione DNS sostituita con `monkeypatch`. I test degli IP
privati usano indirizzi letterali, che non richiedono nemmeno il DNS.
"""

import asyncio
import hashlib
import os
from pathlib import Path
import time

import httpx
import pytest

from app.config import Settings
from app.models import Film
from app.services import poster_proxy

URL = "https://images.example/poster.jpg"
BODY = b"\xff\xd8\xff\xe0locandina"


async def _allow_every_host(host: str) -> None:
    """Sostituto della risoluzione DNS: nessun test deve uscire in rete."""
    return None


def _settings(**overrides) -> Settings:
    """Settings ermetiche: niente .env, token esplicito per non stampare nulla."""
    return Settings(_env_file=None, env="development", admin_token="t" * 32, **overrides)


def _image_handler(content: bytes = BODY, content_type: str = "image/jpeg"):
    """Handler MockTransport che risponde sempre con un'immagine e conta le chiamate."""
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, headers={"content-type": content_type}, content=content)

    return handler, calls


async def _fetch(
    url: str,
    tmp_path: Path,
    handler,
    *,
    allowlist: set[str] | None = None,
    max_bytes: int = 5 * 1024 * 1024,
    max_cache_bytes: int = 64 * 1024 * 1024,
    timeout: float = 1.0,
):
    """Scorciatoia: `fetch_poster` con transport finto e cache temporanea."""
    return await poster_proxy.fetch_poster(
        url,
        allowlist=allowlist or {"images.example"},
        cache_dir=tmp_path,
        timeout=timeout,
        max_bytes=max_bytes,
        max_cache_bytes=max_cache_bytes,
        transport=httpx.MockTransport(handler),
    )


@pytest.mark.asyncio
async def test_returns_bytes_and_media_type_for_an_allowed_host(tmp_path, monkeypatch):
    monkeypatch.setattr(poster_proxy, "_assert_public_host", _allow_every_host)
    handler, calls = _image_handler()

    content, media_type = await _fetch(URL, tmp_path, handler)

    assert content == BODY
    assert media_type == "image/jpeg"
    assert len(calls) == 1
    assert calls[0].headers["user-agent"] == poster_proxy.USER_AGENT


@pytest.mark.asyncio
async def test_rejects_http_urls(tmp_path):
    handler, calls = _image_handler()

    with pytest.raises(poster_proxy.PosterHostNotAllowed):
        await _fetch("http://images.example/poster.jpg", tmp_path, handler)

    assert calls == []


@pytest.mark.asyncio
async def test_rejects_a_host_outside_the_allowlist(tmp_path):
    handler, calls = _image_handler()

    with pytest.raises(poster_proxy.PosterHostNotAllowed):
        await _fetch(URL, tmp_path, handler, allowlist={"altro.example"})

    assert calls == []


@pytest.mark.asyncio
async def test_rejects_a_private_ip_even_if_allowlisted(tmp_path):
    handler, calls = _image_handler()

    with pytest.raises(poster_proxy.PosterHostNotAllowed):
        await _fetch("https://127.0.0.1/poster.jpg", tmp_path, handler, allowlist={"127.0.0.1"})

    assert calls == []


@pytest.mark.asyncio
async def test_rejects_localhost_resolving_to_a_loopback_address(tmp_path, monkeypatch):
    monkeypatch.setattr(poster_proxy, "_resolve_addresses", lambda host: ["127.0.0.1"])
    handler, calls = _image_handler()

    with pytest.raises(poster_proxy.PosterHostNotAllowed):
        await _fetch("https://localhost/poster.jpg", tmp_path, handler, allowlist={"localhost"})

    assert calls == []


@pytest.mark.asyncio
async def test_failed_dns_resolution_is_a_missing_poster(tmp_path, monkeypatch):
    def _fail(host: str) -> list[str]:
        raise OSError("host sconosciuto")

    monkeypatch.setattr(poster_proxy, "_resolve_addresses", _fail)
    handler, calls = _image_handler()

    with pytest.raises(poster_proxy.PosterNotFound):
        await _fetch(URL, tmp_path, handler)

    assert calls == []


@pytest.mark.asyncio
async def test_second_call_uses_the_disk_cache_with_one_network_request(tmp_path, monkeypatch):
    monkeypatch.setattr(poster_proxy, "_assert_public_host", _allow_every_host)
    handler, calls = _image_handler()

    first = await _fetch(URL, tmp_path, handler)
    second = await _fetch(URL, tmp_path, handler)

    assert first == second == (BODY, "image/jpeg")
    assert len(calls) == 1
    cached = tmp_path / f"{hashlib.sha256(URL.encode('utf-8')).hexdigest()}.jpg"
    assert cached.read_bytes() == BODY


@pytest.mark.asyncio
async def test_cache_hit_does_not_resolve_or_call_the_network(tmp_path, monkeypatch):
    monkeypatch.setattr(poster_proxy, "_assert_public_host", _allow_every_host)
    handler, calls = _image_handler()
    first = await _fetch(URL, tmp_path, handler)
    assert len(calls) == 1

    async def _fail_public_host(host: str) -> None:
        raise AssertionError(f"DNS non deve essere chiamato per un hit di cache: {host}")

    def _fail_resolution(host: str) -> list[str]:
        raise AssertionError(f"il resolver non deve essere chiamato per un hit di cache: {host}")

    monkeypatch.setattr(poster_proxy, "_assert_public_host", _fail_public_host)
    monkeypatch.setattr(poster_proxy, "_resolve_addresses", _fail_resolution)

    second = await _fetch(URL, tmp_path, handler)

    assert second == first == (BODY, "image/jpeg")
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_urls_differing_only_by_fragment_share_one_cache_file(tmp_path, monkeypatch):
    monkeypatch.setattr(poster_proxy, "_assert_public_host", _allow_every_host)
    handler, calls = _image_handler()

    first = await _fetch(f"{URL}#primo", tmp_path, handler)
    second = await _fetch(f"{URL}#secondo", tmp_path, handler)

    assert first == second == (BODY, "image/jpeg")
    assert len(calls) == 1
    assert [path.name for path in tmp_path.iterdir()] == [f"{hashlib.sha256(URL.encode('utf-8')).hexdigest()}.jpg"]


@pytest.mark.asyncio
async def test_redirect_is_not_followed(tmp_path, monkeypatch):
    monkeypatch.setattr(poster_proxy, "_assert_public_host", _allow_every_host)
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(302, headers={"location": "https://images.example/altro.jpg"})

    with pytest.raises(poster_proxy.PosterNotFound):
        await _fetch(URL, tmp_path, handler)

    assert len(calls) == 1


@pytest.mark.asyncio
async def test_non_image_content_type_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(poster_proxy, "_assert_public_host", _allow_every_host)
    handler, _ = _image_handler(content=b"<html></html>", content_type="text/html")

    with pytest.raises(poster_proxy.PosterNotFound):
        await _fetch(URL, tmp_path, handler)


@pytest.mark.asyncio
async def test_oversized_image_is_rejected_and_not_cached(tmp_path, monkeypatch):
    monkeypatch.setattr(poster_proxy, "_assert_public_host", _allow_every_host)
    handler, _ = _image_handler(content=b"x" * 11)

    with pytest.raises(poster_proxy.PosterNotFound):
        await _fetch(URL, tmp_path, handler, max_bytes=10)

    assert list(tmp_path.iterdir()) == []


@pytest.mark.asyncio
async def test_cache_evicts_oldest_files_to_stay_under_the_cap(tmp_path, monkeypatch):
    monkeypatch.setattr(poster_proxy, "_assert_public_host", _allow_every_host)
    content = b"x" * 1024
    handler, calls = _image_handler(content=content)
    urls = [f"https://images.example/{name}.jpg" for name in ("uno", "due", "tre")]

    for url in urls:
        await _fetch(url, tmp_path, handler, max_cache_bytes=1024)

    sizes = [path.stat().st_size for path in tmp_path.iterdir() if not path.name.startswith(".")]
    assert len(calls) == 3
    assert sum(sizes) <= 1024
    newest = tmp_path / f"{hashlib.sha256(urls[-1].encode('utf-8')).hexdigest()}.jpg"
    assert newest.read_bytes() == content


@pytest.mark.asyncio
async def test_write_removes_orphan_temp_files_older_than_one_hour(tmp_path, monkeypatch):
    monkeypatch.setattr(poster_proxy, "_assert_public_host", _allow_every_host)
    handler, _ = _image_handler()
    orphan = tmp_path / ".poster.jpg.vecchio.tmp"
    orphan.write_bytes(b"scrittura interrotta")
    old = time.time() - poster_proxy._ORPHAN_TEMP_MAX_AGE_SECONDS - 60
    os.utime(orphan, (old, old))

    await _fetch(URL, tmp_path, handler)

    assert not orphan.exists()


@pytest.mark.asyncio
async def test_write_leaves_recent_temp_files_alone(tmp_path, monkeypatch):
    monkeypatch.setattr(poster_proxy, "_assert_public_host", _allow_every_host)
    handler, _ = _image_handler()
    recent = tmp_path / ".poster.jpg.recente.tmp"
    recent.write_bytes(b"scrittura in corso")

    await _fetch(URL, tmp_path, handler)

    assert recent.exists()


@pytest.mark.asyncio
async def test_write_error_still_serves_the_downloaded_poster(tmp_path, monkeypatch):
    monkeypatch.setattr(poster_proxy, "_assert_public_host", _allow_every_host)

    def _fail_write(*args, **kwargs):
        raise OSError("disco pieno simulato")

    monkeypatch.setattr(poster_proxy, "_write_cached", _fail_write)
    handler, calls = _image_handler()

    content, media_type = await _fetch(URL, tmp_path, handler)

    assert (content, media_type) == (BODY, "image/jpeg")
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_httpx_error_becomes_a_missing_poster(tmp_path, monkeypatch):
    monkeypatch.setattr(poster_proxy, "_assert_public_host", _allow_every_host)

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("timeout simulato", request=request)

    with pytest.raises(poster_proxy.PosterNotFound):
        await _fetch(URL, tmp_path, handler)


@pytest.mark.asyncio
async def test_total_timeout_is_a_not_found(tmp_path, monkeypatch):
    monkeypatch.setattr(poster_proxy, "_assert_public_host", _allow_every_host)

    async def slow_handler(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(0.2)
        return httpx.Response(200, headers={"content-type": "image/jpeg"}, content=BODY)

    with pytest.raises(poster_proxy.PosterNotFound):
        await _fetch(URL, tmp_path, slow_handler, timeout=0.01)

    assert list(tmp_path.iterdir()) == []


@pytest.mark.asyncio
async def test_dns_resolution_is_covered_by_the_total_timeout(tmp_path, monkeypatch):
    def _slow_resolution(host: str) -> list[str]:
        time.sleep(1)
        return ["93.184.216.34"]

    monkeypatch.setattr(poster_proxy, "_resolve_addresses", _slow_resolution)
    handler, calls = _image_handler()

    started = time.monotonic()
    with pytest.raises(poster_proxy.PosterNotFound):
        await _fetch(URL, tmp_path, handler, timeout=0.05)
    elapsed = time.monotonic() - started

    assert elapsed < 0.5
    assert calls == []


def test_allowed_hosts_from_db_uses_poster_urls_and_ignores_nulls(session):
    session.add_all(
        [
            Film(
                title="Uno",
                title_normalized="uno",
                year=2024,
                poster_url="https://Images.Example/p.jpg",
            ),
            Film(
                title="Due",
                title_normalized="due",
                year=2024,
                poster_url="http://altro.example/q.png",
            ),
            Film(title="Tre", title_normalized="tre", year=2024, poster_url=None),
            Film(title="Quattro", title_normalized="quattro", year=2024, poster_url="ftp://ignorato.example/r.jpg"),
        ]
    )
    session.commit()

    assert poster_proxy.allowed_hosts_from_db(session) == {"images.example", "altro.example"}


def test_allowed_hosts_set_normalizes_the_csv():
    settings = _settings(poster_allowed_hosts=" Images.Example ,, CDN.Example ")

    assert settings.poster_allowed_hosts_set == {"images.example", "cdn.example"}


def test_cache_dir_derives_from_an_absolute_sqlite_path():
    settings = _settings(database_url="sqlite:////data/cineposto.db")

    assert settings.resolved_poster_cache_dir == Path("/data/poster_cache").resolve()


def test_cache_dir_derives_from_the_default_relative_database():
    settings = _settings(database_url="sqlite:///./cineposto.db")

    assert settings.resolved_poster_cache_dir == (Path.cwd() / "data" / "poster_cache").resolve()


def test_explicit_cache_dir_wins(tmp_path):
    settings = _settings(poster_cache_dir=tmp_path)

    assert settings.resolved_poster_cache_dir == tmp_path.resolve()

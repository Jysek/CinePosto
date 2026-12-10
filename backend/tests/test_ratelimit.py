"""Test del rate limit per IP: chiave dietro proxy, RateLimiter e comportamento HTTP.

Nessuno sleep reale: il limiter accetta un clock iniettabile e i test lo
avanzano a mano. Il fixture `client` entra nel lifespan a ogni test, quindi
i limiter di default vengono ricreati e non c'è accumulo fra test.
"""

import ipaddress
from types import SimpleNamespace

from app.main import app
from app.middleware.ratelimit import RateLimiter, _client_key


class FakeClock:
    """Orologio manuale condiviso fra test e limiter."""

    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def _exhaust(client, limit: int) -> None:
    """Consuma il budget API con richieste che devono passare."""
    for _ in range(limit):
        assert client.get("/api/v1/cinema").status_code == 200


def _stub_request(
    peer: str,
    forwarded_for: str | None = None,
    headers: dict[str, str] | None = None,
) -> SimpleNamespace:
    """Richiesta minima: solo gli attributi letti da `_client_key`.

    I nomi degli header sono normalizzati in minuscolo, come fa Starlette: la
    ricerca dell'header esplicito non deve dipendere dal caso del nome.
    """
    merged = {name.lower(): value for name, value in (headers or {}).items()}
    if forwarded_for is not None:
        merged["x-forwarded-for"] = forwarded_for
    return SimpleNamespace(client=SimpleNamespace(host=peer), headers=merged)


_LOOPBACK = (ipaddress.ip_network("127.0.0.1/32"),)
_BRIDGE_AND_LOOPBACK = (
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("127.0.0.1/32"),
)


# ============ Unit: chiave del limiter dietro proxy ============


def test_trusted_peer_uses_the_forwarded_client_address():
    request = _stub_request("127.0.0.1", "203.0.113.9")

    assert _client_key(request, _LOOPBACK) == "203.0.113.9"


def test_trusted_peer_gives_different_keys_for_different_forwarded_clients():
    first = _stub_request("127.0.0.1", "203.0.113.9")
    second = _stub_request("127.0.0.1", "203.0.113.10")

    assert _client_key(first, _LOOPBACK) != _client_key(second, _LOOPBACK)


def test_untrusted_peer_ignores_the_forwarded_header():
    first = _stub_request("198.51.100.7", "203.0.113.9")
    second = _stub_request("198.51.100.7", "203.0.113.10")

    assert _client_key(first, _LOOPBACK) == "198.51.100.7"
    assert _client_key(second, _LOOPBACK) == "198.51.100.7"


def test_forwarded_chain_walks_back_past_trusted_hops():
    request = _stub_request("127.0.0.1", "203.0.113.9, 172.18.0.5")

    assert _client_key(request, _BRIDGE_AND_LOOPBACK) == "203.0.113.9"


def test_non_ip_peer_is_its_own_key_without_raising():
    request = _stub_request("testclient", "203.0.113.9")

    assert _client_key(request, _LOOPBACK) == "testclient"


def test_trusted_peer_with_all_hops_trusted_keeps_the_peer():
    request = _stub_request("127.0.0.1", "172.18.0.5")

    assert _client_key(request, _BRIDGE_AND_LOOPBACK) == "127.0.0.1"


def test_trusted_peer_without_forwarded_header_keeps_the_peer():
    assert _client_key(_stub_request("127.0.0.1"), _LOOPBACK) == "127.0.0.1"


# ============ Unit: header esplicito del deployment (Fly) ============
# Su Fly il peer è 172.16.26.18 (IPv4 privato) e l'ultimo X-Forwarded-For è
# l'IP pubblico del proxy, uguale per tutti: serve `Fly-Client-IP`, che il
# proxy sovrascrive e che il client non può scegliere.


def test_trusted_peer_uses_the_explicit_client_ip_header():
    request = _stub_request("172.16.26.18", headers={"fly-client-ip": "203.0.113.9"})

    assert _client_key(request, _BRIDGE_AND_LOOPBACK, "fly-client-ip") == "203.0.113.9"


def test_explicit_client_ip_header_gives_different_keys_for_different_clients():
    first = _stub_request("172.16.26.18", headers={"fly-client-ip": "203.0.113.9"})
    second = _stub_request("172.16.26.18", headers={"fly-client-ip": "203.0.113.10"})

    assert _client_key(first, _BRIDGE_AND_LOOPBACK, "fly-client-ip") == "203.0.113.9"
    assert _client_key(second, _BRIDGE_AND_LOOPBACK, "fly-client-ip") == "203.0.113.10"


def test_invalid_explicit_client_ip_header_falls_back_to_the_forwarded_chain():
    request = _stub_request(
        "172.16.26.18",
        "198.51.100.7",
        {"fly-client-ip": "non-un-indirizzo"},
    )

    assert _client_key(request, _BRIDGE_AND_LOOPBACK, "fly-client-ip") == "198.51.100.7"


def test_missing_explicit_client_ip_header_falls_back_to_the_forwarded_chain():
    request = _stub_request("172.16.26.18", "198.51.100.7")

    assert _client_key(request, _BRIDGE_AND_LOOPBACK, "fly-client-ip") == "198.51.100.7"


def test_untrusted_peer_ignores_the_explicit_client_ip_header():
    request = _stub_request("198.51.100.7", headers={"fly-client-ip": "203.0.113.9"})

    assert _client_key(request, _BRIDGE_AND_LOOPBACK, "fly-client-ip") == "198.51.100.7"


def test_explicit_client_ip_header_name_is_case_insensitive():
    request = _stub_request("172.16.26.18", headers={"FLY-CLIENT-IP": "203.0.113.9"})

    assert _client_key(request, _BRIDGE_AND_LOOPBACK, "Fly-Client-IP") == "203.0.113.9"


def test_explicit_client_ip_header_value_is_normalized():
    request = _stub_request(
        "172.16.26.18",
        headers={"fly-client-ip": " 2001:0db8:0000::0001 "},
    )

    assert _client_key(request, _BRIDGE_AND_LOOPBACK, "fly-client-ip") == "2001:db8::1"


# ============ Unit: RateLimiter ============


def test_limiter_allows_up_to_limit_then_denies():
    limiter = RateLimiter(3, 60, clock=FakeClock())

    assert [limiter.check("ip")[0] for _ in range(3)] == [True, True, True]

    allowed, retry_after = limiter.check("ip")
    assert allowed is False
    assert retry_after == 60


def test_limiter_retry_after_counts_down_inside_window():
    clock = FakeClock()
    limiter = RateLimiter(2, 60, clock=clock)
    limiter.check("ip")
    limiter.check("ip")

    clock.advance(20)
    allowed, retry_after = limiter.check("ip")

    assert allowed is False
    assert retry_after == 40


def test_limiter_allows_again_when_the_window_has_passed():
    clock = FakeClock()
    limiter = RateLimiter(2, 60, clock=clock)
    limiter.check("ip")
    limiter.check("ip")

    clock.advance(60)

    assert limiter.check("ip") == (True, 0)


def test_limiter_keeps_keys_independent():
    limiter = RateLimiter(1, 60, clock=FakeClock())

    assert limiter.check("primo")[0] is True
    assert limiter.check("secondo")[0] is True
    assert limiter.check("primo")[0] is False
    assert limiter.check("secondo")[0] is False


def test_limiter_prunes_expired_keys():
    clock = FakeClock()
    limiter = RateLimiter(1, 60, clock=clock)
    limiter.check("vecchia")

    clock.advance(61)
    limiter.check("nuova")

    assert "vecchia" not in limiter._requests
    assert list(limiter._requests) == ["nuova"]


# ============ HTTP: middleware montata sull'app ============


def test_third_request_gets_429_with_retry_after(client):
    app.state.rate_limiter = RateLimiter(2, 60, clock=FakeClock())

    _exhaust(client, 2)
    rejected = client.get("/api/v1/cinema")

    assert rejected.status_code == 429
    assert rejected.headers["retry-after"] == "60"
    assert rejected.json()["detail"] == "Troppe richieste: riprova tra 60 secondi"


def test_default_limiter_rejects_the_121st_request(client):
    # Contratto del brief: 120 al minuto. Il clock è quello reale, ma 121
    # richieste locali durano millisecondi, quindi la finestra non scade.
    _exhaust(client, 120)

    assert client.get("/api/v1/cinema").status_code == 429


def test_health_is_exempt_after_the_limit(client):
    app.state.rate_limiter = RateLimiter(2, 60, clock=FakeClock())
    _exhaust(client, 2)
    assert client.get("/api/v1/cinema").status_code == 429

    assert client.get("/health").status_code == 200


def test_exhausted_api_budget_does_not_touch_posters(client):
    # Le locandine hanno un secchio dedicato: esaurire le API non le respinge.
    app.state.rate_limiter = RateLimiter(1, 60, clock=FakeClock())
    app.state.poster_rate_limiter = RateLimiter(60, 60, clock=FakeClock())
    _exhaust(client, 1)

    resp = client.get("/api/v1/img/poster", params={"u": "https://example.org/x.jpg"})

    # Allowlist vuota: 403, comunque non 429.
    assert resp.status_code == 403


def test_61st_poster_request_in_a_minute_gets_429(client):
    # Contratto del brief: 60 locandine al minuto per IP, separate dalle API.
    app.state.poster_rate_limiter = RateLimiter(60, 60, clock=FakeClock())
    params = {"u": "https://example.org/x.jpg"}

    for _ in range(60):
        assert client.get("/api/v1/img/poster", params=params).status_code == 403

    rejected = client.get("/api/v1/img/poster", params=params)

    assert rejected.status_code == 429
    assert rejected.headers["retry-after"] == "60"


def test_options_is_exempt_after_the_limit(client):
    # Senza Access-Control-Request-Method non è un preflight: CORS lascia
    # passare e il router risponde 405. Se il limiter lo contasse, sarebbe 429.
    app.state.rate_limiter = RateLimiter(1, 60, clock=FakeClock())
    _exhaust(client, 1)

    assert client.options("/api/v1/cinema").status_code == 405


def test_request_allowed_again_after_the_window(client):
    clock = FakeClock()
    app.state.rate_limiter = RateLimiter(2, 60, clock=clock)
    _exhaust(client, 2)
    assert client.get("/api/v1/cinema").status_code == 429

    clock.advance(60)

    assert client.get("/api/v1/cinema").status_code == 200


def test_429_keeps_cors_headers(client):
    origin = "http://localhost:8081"
    app.state.rate_limiter = RateLimiter(1, 60, clock=FakeClock())
    assert client.get("/api/v1/cinema", headers={"Origin": origin}).status_code == 200

    rejected = client.get("/api/v1/cinema", headers={"Origin": origin})

    assert rejected.status_code == 429
    assert rejected.headers["access-control-allow-origin"] == origin

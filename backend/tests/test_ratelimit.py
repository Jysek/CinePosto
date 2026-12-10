"""Test del rate limit per IP: unit del RateLimiter e comportamento HTTP.

Nessuno sleep reale: il limiter accetta un clock iniettabile e i test lo
avanzano a mano. Il fixture `client` entra nel lifespan a ogni test, quindi
il limiter di default viene ricreato e non c'è accumulo fra test.
"""

from app.main import app
from app.middleware.ratelimit import RateLimiter


class FakeClock:
    """Orologio manuale condiviso fra test e limiter."""

    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def _exhaust(client, limit: int) -> None:
    """Consuma il budget con richieste che devono passare."""
    for _ in range(limit):
        assert client.get("/api/v1/cinema").status_code == 200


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


def test_image_proxy_is_exempt_after_the_limit(client):
    app.state.rate_limiter = RateLimiter(1, 60, clock=FakeClock())
    _exhaust(client, 1)

    resp = client.get("/api/v1/img/poster", params={"u": "https://example.org/x.jpg"})

    # Il router arriva al passo 9: 404, comunque non 429.
    assert resp.status_code == 404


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

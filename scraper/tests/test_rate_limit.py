"""Test del rate limit per host: 1 richiesta al secondo condivisa tra connettori."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
import requests

import scraper.http as http
from scraper.http import HostRateLimiter, retry_request


class FakeClock:
    """Orologio finto: `sleep` avanza `now` invece di dormire davvero."""

    def __init__(self) -> None:
        self.now = 0.0

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds


class RecordingLimiter:
    """Doppio del limiter: registra gli URL passati a `wait` e non dorme mai."""

    def __init__(self) -> None:
        self.urls: list[str] = []

    def wait(self, url: str) -> float:
        self.urls.append(url)
        return 0.0


def _limiter(clock: FakeClock, min_interval: float = 1.0) -> HostRateLimiter:
    return HostRateLimiter(min_interval=min_interval, clock=clock.clock, sleep=clock.sleep)


def _mock_response(status_code: int) -> MagicMock:
    resp = MagicMock(spec=requests.Response)
    resp.status_code = status_code
    if status_code >= 400:
        resp.raise_for_status.side_effect = requests.HTTPError(response=resp)
    else:
        resp.raise_for_status.return_value = None
    return resp


# --- HostRateLimiter ---


def test_first_request_to_host_does_not_sleep():
    clock = FakeClock()
    limiter = _limiter(clock)

    slept = limiter.wait("https://example.com/one")

    assert slept == 0.0
    assert clock.now == 0.0


def test_two_calls_on_same_host_share_the_same_queue():
    clock = FakeClock()
    limiter = _limiter(clock)
    limiter.wait("https://example.com/one")

    clock.now += 0.25
    slept = limiter.wait("https://EXAMPLE.com/two")

    assert slept == pytest.approx(0.75)
    assert clock.now == pytest.approx(1.0)


def test_request_after_full_interval_does_not_sleep():
    clock = FakeClock()
    limiter = _limiter(clock)
    limiter.wait("https://example.com/one")

    clock.now += 1.5
    slept = limiter.wait("https://example.com/two")

    assert slept == 0.0
    assert clock.now == pytest.approx(1.5)


def test_different_hosts_do_not_wait_for_each_other():
    clock = FakeClock()
    limiter = _limiter(clock)
    limiter.wait("https://example.com/one")

    clock.now += 0.25
    slept = limiter.wait("https://other.example/one")

    assert slept == 0.0
    assert clock.now == pytest.approx(0.25)


def test_reset_forgets_host_state():
    clock = FakeClock()
    limiter = _limiter(clock)
    limiter.wait("https://example.com/one")

    limiter.reset()
    clock.now += 0.1

    assert limiter.wait("https://example.com/two") == 0.0


def test_wait_without_host_or_with_disabled_limit_does_not_sleep():
    clock = FakeClock()
    limiter = _limiter(clock)
    assert limiter.wait("not-a-url") == 0.0

    disabled = _limiter(clock, min_interval=0.0)
    disabled.wait("https://example.com/one")
    clock.now += 0.1
    assert disabled.wait("https://example.com/one") == 0.0
    assert clock.now == pytest.approx(0.1)


# --- retry_request usa il limiter ---


def test_retry_request_calls_limiter_before_each_attempt(monkeypatch):
    session = MagicMock()
    session.get.side_effect = [_mock_response(500), _mock_response(200)]
    limiter = RecordingLimiter()
    monkeypatch.setattr(http, "RATE_LIMITER", limiter)

    with patch("scraper.http.time.sleep"):
        resp = retry_request("get", "https://example.com/one", session)

    assert resp.status_code == 200
    assert limiter.urls == ["https://example.com/one", "https://example.com/one"]


def test_403_calls_limiter_once_and_does_not_retry(monkeypatch):
    session = MagicMock()
    session.get.return_value = _mock_response(403)
    limiter = RecordingLimiter()
    monkeypatch.setattr(http, "RATE_LIMITER", limiter)

    with pytest.raises(requests.HTTPError):
        retry_request("get", "https://example.com/blocked", session)

    assert limiter.urls == ["https://example.com/blocked"]
    assert session.get.call_count == 1

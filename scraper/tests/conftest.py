"""Fixture condivise da tutti i test dello scraper."""

from __future__ import annotations

import pytest

from scraper import http


@pytest.fixture(autouse=True)
def disable_host_rate_limit(monkeypatch):
    """Disattiva il pacing reale: nei test la rete è mockata e i secondi non verificano nulla.

    I test del limiter (`test_rate_limit.py`) costruiscono un'istanza propria con
    orologio finto, quindi questa fixture non nasconde la logica sotto test.
    """
    limiter = http.RATE_LIMITER
    monkeypatch.setattr(limiter, "min_interval", 0.0)
    limiter.reset()
    yield
    limiter.reset()

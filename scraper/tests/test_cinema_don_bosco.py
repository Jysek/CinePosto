"""Comportamento di Cinema Teatro Don Bosco, coperto da CineMap come fonte indiretta.

Il sito ufficiale è un Google Sites senza dati strutturati: la fixture reale della
scheda CineMap non contiene `ScreeningEvent`, quindi una settimana senza eventi è
un esito legittimo (`[]`), non un errore.
"""

from __future__ import annotations

from pathlib import Path

import requests

from scraper.connectors.cinema_don_bosco import CinemaDonBoscoConnector
import scraper.connectors.cinemap as cinemap_module
from scraper.connectors.cinemap import clear_movie_cache

FIXTURES = Path(__file__).resolve().parent / "fixtures"
DON_BOSCO_HTML = (FIXTURES / "donbosco_cinemap.html").read_text(encoding="utf-8")


class _FakeResponse:
    def __init__(self, text: str) -> None:
        self.text = text


def _fake_request(*args, **kwargs):
    return _FakeResponse(DON_BOSCO_HTML)


def test_exposes_the_configured_cinema_identity():
    connector = CinemaDonBoscoConnector()

    assert connector.cinema_name == "Cinema Teatro Don Bosco"
    assert connector.cinema_slug == "cinema-don-bosco"


def test_returns_empty_list_when_the_cinemap_page_has_no_events(monkeypatch):
    clear_movie_cache()
    monkeypatch.setattr(cinemap_module, "retry_request", _fake_request)

    result = CinemaDonBoscoConnector().scrape("2026-12-02", dates=["2026-12-02"])

    assert result.films == []
    assert result.errors == []


def test_records_the_error_without_raising_when_cinemap_is_unreachable(monkeypatch):
    def failing_request(*args, **kwargs):
        raise requests.ConnectionError("CineMap irraggiungibile")

    monkeypatch.setattr(cinemap_module, "retry_request", failing_request)

    result = CinemaDonBoscoConnector().scrape("2026-12-02", dates=["2026-12-02"])

    assert result.films == []
    assert len(result.errors) == 2
    assert all(error.cinema == "Cinema Teatro Don Bosco" for error in result.errors)
    assert all(error.exception == "ConnectionError" for error in result.errors)

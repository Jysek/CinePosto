"""Comportamento del connettore Carpine: adattatore CineMap a fonte indiretta.

La fixture reale è una scheda CineMap **senza eventi** (il cinema non sempre
pubblica la settimana). Il caso centrale è quindi che una settimana vuota
produca `[]` senza eccezioni: «nessuna programmazione osservata», non un errore.
"""

from __future__ import annotations

from pathlib import Path

import requests

from scraper.connectors.cinema_nuovo_carpine import NuovoCinemaCarpineConnector
import scraper.connectors.cinemap as cinemap_module
from scraper.connectors.cinemap import clear_movie_cache

FIXTURES = Path(__file__).resolve().parent / "fixtures"
CARPINE_HTML = (FIXTURES / "cinemap_carpine.html").read_text(encoding="utf-8")


class _FakeResponse:
    def __init__(self, text: str) -> None:
        self.text = text


def _serve_fixture(monkeypatch) -> None:
    """Risponde con la fixture a ogni GET e neutralizza le pause fra schede film."""

    def fake_request(*args, **kwargs):
        return _FakeResponse(CARPINE_HTML)

    monkeypatch.setattr(cinemap_module, "retry_request", fake_request)
    monkeypatch.setattr(cinemap_module.time, "sleep", lambda _seconds: None)
    clear_movie_cache()


def test_exposes_the_carpine_identity():
    connector = NuovoCinemaCarpineConnector()

    assert connector.cinema_name == "Nuovo Cinema Carpine"
    assert connector.cinema_slug == "nuovo-cinema-carpine"


def test_returns_empty_list_for_a_week_without_events(monkeypatch):
    _serve_fixture(monkeypatch)

    result = NuovoCinemaCarpineConnector().scrape("2026-12-02", dates=["2026-12-02"])

    # Scheda senza `ScreeningEvent`: zero film e zero errori, nessuna eccezione.
    assert result.films == []
    assert result.errors == []


def test_returns_empty_list_for_a_full_week_without_events(monkeypatch):
    _serve_fixture(monkeypatch)

    week = [f"2026-12-{day:02d}" for day in range(1, 9)]

    result = NuovoCinemaCarpineConnector().scrape("2026-12-01", dates=week)

    assert result.films == []
    assert result.errors == []


def test_records_the_error_without_raising_when_cinemap_is_unreachable(monkeypatch):
    def failing_request(*args, **kwargs):
        raise requests.ConnectionError("CineMap irraggiungibile")

    monkeypatch.setattr(cinemap_module, "retry_request", failing_request)

    result = NuovoCinemaCarpineConnector().scrape("2026-12-02", dates=["2026-12-02"])

    assert result.films == []
    # La pagina «oggi» e il blocco settimanale falliscono entrambi: due voci, mai un'eccezione.
    assert len(result.errors) == 2
    assert all(error.cinema == "Nuovo Cinema Carpine" for error in result.errors)
    assert all(error.exception == "ConnectionError" for error in result.errors)

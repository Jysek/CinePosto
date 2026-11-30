"""Comportamento del connettore Lucioli: adattatore CineMap a fonte indiretta.

La fixture reale contiene i 40 `ScreeningEvent` della scheda (`startDate` in UTC):
il test verifica l'identità della sala, la conversione in Europe/Rome che eredita
da `scrape_cinemap` e la politica errori (rete rotta → voce in `errors`, mai
un'eccezione).
"""

from __future__ import annotations

from pathlib import Path

import requests

from scraper.connectors.cinema_politeama_lucioli import PoliteamaLucioliConnector
import scraper.connectors.cinemap as cinemap_module
from scraper.connectors.cinemap import clear_movie_cache

FIXTURES = Path(__file__).resolve().parent / "fixtures"
LUCIOLI_HTML = (FIXTURES / "cinemap_lucioli.html").read_text(encoding="utf-8")


class _FakeResponse:
    def __init__(self, text: str) -> None:
        self.text = text


def _serve_fixture(monkeypatch) -> None:
    """Risponde con la fixture a ogni GET e neutralizza le pause fra schede film."""

    def fake_request(*args, **kwargs):
        return _FakeResponse(LUCIOLI_HTML)

    monkeypatch.setattr(cinemap_module, "retry_request", fake_request)
    monkeypatch.setattr(cinemap_module.time, "sleep", lambda _seconds: None)
    clear_movie_cache()


def test_exposes_the_lucioli_identity():
    connector = PoliteamaLucioliConnector()

    assert connector.cinema_name == "Cityplex Politeama Lucioli"
    assert connector.cinema_slug == "politeama-lucioli"


def test_converts_the_utc_start_date_to_rome_local_time(monkeypatch):
    _serve_fixture(monkeypatch)

    result = PoliteamaLucioliConnector().scrape("2026-12-02", dates=["2026-12-02"])

    # 2026-12-02T20:00:00Z → 21:00 a Roma (CET), non 20:00.
    bellissima = next(film for film in result.films if film.title == "Bellissima")
    assert bellissima.present_in[0].date == "2026-12-02"
    assert bellissima.present_in[0].times == ["21:00"]


def test_tags_every_showing_with_the_lucioli_name_and_slug(monkeypatch):
    _serve_fixture(monkeypatch)

    result = PoliteamaLucioliConnector().scrape("2026-12-02", dates=["2026-12-02"])

    showings = [showing for film in result.films for showing in film.present_in]
    assert showings
    assert {showing.cinema for showing in showings} == {"Cityplex Politeama Lucioli"}
    assert {showing.cinema_slug for showing in showings} == {"politeama-lucioli"}


def test_returns_empty_list_when_no_event_falls_in_the_window(monkeypatch):
    _serve_fixture(monkeypatch)

    result = PoliteamaLucioliConnector().scrape("2026-01-01", dates=["2026-01-01"])

    assert result.films == []
    assert result.errors == []


def test_records_the_error_without_raising_when_cinemap_is_unreachable(monkeypatch):
    def failing_request(*args, **kwargs):
        raise requests.ConnectionError("CineMap irraggiungibile")

    monkeypatch.setattr(cinemap_module, "retry_request", failing_request)

    result = PoliteamaLucioliConnector().scrape("2026-12-02", dates=["2026-12-02"])

    assert result.films == []
    # La pagina «oggi» e il blocco settimanale falliscono entrambi: due voci, mai un'eccezione.
    assert len(result.errors) == 2
    assert all(error.cinema == "Cityplex Politeama Lucioli" for error in result.errors)
    assert all(error.exception == "ConnectionError" for error in result.errors)

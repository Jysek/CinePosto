"""Comportamento dell'adattatore CineMap usato come fonte indiretta dichiarata.

Il test gira su una fixture reale di una scheda CineMap (JSON-LD con `startDate`
in UTC) e verifica la conversione in Europe/Rome, il filtro per data e la politica
errori (una rete rotta diventa una voce in `ScrapeResult.errors`, mai un'eccezione).
La fixture è una registrazione storica usata come campione: dal 2026-12-01 nessuna
delle sale del registro la usa più come fonte primaria, tranne Don Bosco.
"""

from __future__ import annotations

from pathlib import Path

import requests

import scraper.connectors.cinemap as cinemap_module
from scraper.connectors.cinemap import clear_movie_cache
from scraper.connectors.cinemap_primary import CineMapPrimaryConnector

FIXTURES = Path(__file__).resolve().parent / "fixtures"
LUCIOLI_HTML = (FIXTURES / "cinemap_primary_sample.html").read_text(encoding="utf-8")


class _FakeResponse:
    def __init__(self, text: str) -> None:
        self.text = text


def _connector() -> CineMapPrimaryConnector:
    return CineMapPrimaryConnector(
        "https://www.cinemap.it/terni/cinema/politeama-lucioli-terni",
        "Cityplex Politeama Lucioli",
        "politeama-lucioli",
        label="LUCIOLI",
    )


def test_exposes_the_configured_cinema_identity():
    connector = _connector()

    assert connector.cinema_name == "Cityplex Politeama Lucioli"
    assert connector.cinema_slug == "politeama-lucioli"


def test_converts_utc_start_date_to_rome_local_time(monkeypatch):
    clear_movie_cache()

    def fake_request(*args, **kwargs):
        return _FakeResponse(LUCIOLI_HTML)

    monkeypatch.setattr(cinemap_module, "retry_request", fake_request)

    result = _connector().scrape("2026-12-02", dates=["2026-12-02"])

    # 2026-12-02T20:00:00Z → 21:00 a Roma (CET), non 20:00.
    bellissima = next(film for film in result.films if film.title == "Bellissima")
    assert bellissima.present_in[0].date == "2026-12-02"
    assert bellissima.present_in[0].times == ["21:00"]


def test_returns_empty_list_when_no_event_falls_in_the_window(monkeypatch):
    clear_movie_cache()

    def fake_request(*args, **kwargs):
        return _FakeResponse(LUCIOLI_HTML)

    monkeypatch.setattr(cinemap_module, "retry_request", fake_request)

    result = _connector().scrape("2026-01-01", dates=["2026-01-01"])

    assert result.films == []
    assert result.errors == []


def test_records_the_error_without_raising_when_cinemap_is_unreachable(monkeypatch):
    def failing_request(*args, **kwargs):
        raise requests.ConnectionError("CineMap irraggiungibile")

    monkeypatch.setattr(cinemap_module, "retry_request", failing_request)

    result = _connector().scrape("2026-12-02", dates=["2026-12-02"])

    assert result.films == []
    # La pagina «oggi» e il blocco settimanale falliscono entrambi: due voci, mai un'eccezione.
    assert len(result.errors) == 2
    assert all(error.cinema == "Cityplex Politeama Lucioli" for error in result.errors)
    assert all(error.exception == "ConnectionError" for error in result.errors)

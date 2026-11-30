"""Comportamento di Cinéma Sala Pegasus, coperta da CineMap come fonte indiretta.

Il sito ufficiale è escluso da `robots.txt` (`Disallow: /`): la fixture reale è la
scheda CineMap, con `startDate` in UTC. I test verificano identità, parsing della
fixture, filtro per data e politica errori (mai un'eccezione).
"""

from __future__ import annotations

from pathlib import Path

import requests

from scraper.connectors.cinema_sala_pegasus import CinemaSalaPegasusConnector
import scraper.connectors.cinemap as cinemap_module
from scraper.connectors.cinemap import clear_movie_cache

FIXTURES = Path(__file__).resolve().parent / "fixtures"
PEGASUS_HTML = (FIXTURES / "pegasus_cinemap.html").read_text(encoding="utf-8")


class _FakeResponse:
    def __init__(self, text: str) -> None:
        self.text = text


def _fake_request(*args, **kwargs):
    return _FakeResponse(PEGASUS_HTML)


def test_exposes_the_configured_cinema_identity():
    connector = CinemaSalaPegasusConnector()

    assert connector.cinema_name == "Cinéma Sala Pegasus"
    assert connector.cinema_slug == "cinema-sala-pegasus"


def test_parses_screenings_from_the_cinemap_fixture(monkeypatch):
    clear_movie_cache()
    monkeypatch.setattr(cinemap_module, "retry_request", _fake_request)

    result = CinemaSalaPegasusConnector().scrape("2026-12-02", dates=["2026-12-02"])

    # 2026-12-02T17:00:00Z e 20:00:00Z → 18:00 e 21:00 a Roma (CET).
    fjord = next(film for film in result.films if film.title == "Fjord")
    fjord_date = [showing for showing in fjord.present_in if showing.date == "2026-12-02"]
    assert sorted(time for showing in fjord_date for time in showing.times) == ["18:00", "21:00"]
    assert result.errors == []


def test_returns_empty_list_when_no_event_falls_in_the_window(monkeypatch):
    clear_movie_cache()
    monkeypatch.setattr(cinemap_module, "retry_request", _fake_request)

    result = CinemaSalaPegasusConnector().scrape("2026-01-01", dates=["2026-01-01"])

    assert result.films == []
    assert result.errors == []


def test_records_the_error_without_raising_when_cinemap_is_unreachable(monkeypatch):
    def failing_request(*args, **kwargs):
        raise requests.ConnectionError("CineMap irraggiungibile")

    monkeypatch.setattr(cinemap_module, "retry_request", failing_request)

    result = CinemaSalaPegasusConnector().scrape("2026-12-02", dates=["2026-12-02"])

    assert result.films == []
    assert len(result.errors) == 2
    assert all(error.cinema == "Cinéma Sala Pegasus" for error in result.errors)
    assert all(error.exception == "ConnectionError" for error in result.errors)

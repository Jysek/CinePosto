"""Comportamento del connettore Multisala Corso sulla fixture reale di CineTuscia.

La home `/mco` elenca i film in cartellone; la scheda film porta la tabella con i
giorni e gli orari. Il test fa parlare il parser sull'HTML vero committato: rete
sostituita da un doppio di `retry_request`, nessuna richiesta live.
"""

from __future__ import annotations

from pathlib import Path

import requests

from scraper.config import (
    MULTISALA_CORSO_NAME,
    MULTISALA_CORSO_SLUG,
    MULTISALA_CORSO_URL,
    PROJECT_USER_AGENT,
)
import scraper.connectors.cinema_multisala_corso as corso_module
from scraper.connectors.cinema_multisala_corso import MultisalaCorsoConnector

FIXTURES = Path(__file__).resolve().parent / "fixtures"
HOME_HTML = (FIXTURES / "multisala_corso_home.html").read_text(encoding="utf-8")
FILM_HTML = (FIXTURES / "multisala_corso_film.html").read_text(encoding="utf-8")

FRAGOLE_URL = "https://www.cinetusciavillage.it/film/multisala-corso-orvieto/la-notte-delle-fragole"
EMPTY_PAGE = "<html><body>nessuna scheda</body></html>"


class _FakeResponse:
    def __init__(self, text: str) -> None:
        self.text = text


def _install(monkeypatch, routes: dict, calls: list | None = None) -> None:
    """Sostituisce `retry_request`: le URL in `routes` rispondono, le altre pagina vuota."""

    def fake_request(method, url, session, label="", **kwargs):
        if calls is not None:
            calls.append({"url": url, "session": session})
        outcome = routes.get(url, EMPTY_PAGE)
        if isinstance(outcome, Exception):
            raise outcome
        return _FakeResponse(outcome)

    monkeypatch.setattr(corso_module, "retry_request", fake_request)


def _connector() -> MultisalaCorsoConnector:
    return MultisalaCorsoConnector()


def _only_film(result):
    assert len(result.films) == 1
    return result.films[0]


def test_exposes_the_configured_cinema_identity():
    connector = _connector()

    assert connector.cinema_name == MULTISALA_CORSO_NAME == "Multisala Corso"
    assert connector.cinema_slug == MULTISALA_CORSO_SLUG == "multisala-corso"


def test_parses_the_real_week_schedule_from_the_film_page(monkeypatch):
    _install(monkeypatch, {MULTISALA_CORSO_URL: HOME_HTML, FRAGOLE_URL: FILM_HTML})

    result = _connector().scrape("2026-11-27", dates=["2026-11-27", "2026-11-28"])

    film = _only_film(result)
    assert film.title == "La notte delle fragole"
    by_date = {showing.date: showing.times for showing in film.present_in}
    assert by_date == {
        "2026-11-27": ["18:00", "20:00"],
        "2026-11-28": ["16:00", "18:00", "20:00"],
    }


def test_skips_closed_and_not_yet_scheduled_days(monkeypatch):
    _install(monkeypatch, {MULTISALA_CORSO_URL: HOME_HTML, FRAGOLE_URL: FILM_HTML})

    # Il 25/11 è «DA VENERDI' 27», il 30/11 è «CHIUSO»: nessuno dei due ha orari.
    result = _connector().scrape("2026-11-25", dates=["2026-11-25", "2026-11-30"])

    assert result.films == []
    assert result.errors == []


def test_filters_out_dates_outside_the_requested_window(monkeypatch):
    _install(monkeypatch, {MULTISALA_CORSO_URL: HOME_HTML, FRAGOLE_URL: FILM_HTML})

    result = _connector().scrape("2026-12-03", dates=["2026-12-03"])

    assert result.films == []


def test_reads_film_metadata_from_the_film_page(monkeypatch):
    _install(monkeypatch, {MULTISALA_CORSO_URL: HOME_HTML, FRAGOLE_URL: FILM_HTML})

    result = _connector().scrape("2026-11-28", dates=["2026-11-28"])

    film = _only_film(result)
    assert film.director == "Alessandro Genovesi"
    assert film.duration == "92 min"
    assert film.genres == ["commedia"]
    assert film.year == 2026
    assert "Valentino" in (film.description or "")
    assert (film.source_poster or "").startswith("https://www.cinetusciavillage.it/")


def test_sends_the_project_user_agent(monkeypatch):
    calls: list = []
    _install(monkeypatch, {MULTISALA_CORSO_URL: HOME_HTML, FRAGOLE_URL: FILM_HTML}, calls=calls)

    _connector().scrape("2026-11-28", dates=["2026-11-28"])

    assert calls[0]["url"] == MULTISALA_CORSO_URL
    assert calls[0]["session"].headers["User-Agent"] == PROJECT_USER_AGENT


def test_records_the_error_without_raising_when_the_homepage_fails(monkeypatch):
    _install(monkeypatch, {MULTISALA_CORSO_URL: requests.ConnectionError("rete giù")})

    result = _connector().scrape("2026-11-28", dates=["2026-11-28"])

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].cinema == "Multisala Corso"
    assert result.errors[0].phase == "scrape"
    assert result.errors[0].url == MULTISALA_CORSO_URL


def test_keeps_the_other_films_when_a_film_page_fails(monkeypatch):
    _install(
        monkeypatch,
        {
            MULTISALA_CORSO_URL: HOME_HTML,
            FRAGOLE_URL: requests.ConnectionError("scheda giù"),
        },
    )

    result = _connector().scrape("2026-11-28", dates=["2026-11-28"])

    # Le altre due schede arrivano vuote: la sala resta senza film, ma l'errore è
    # circoscritto alla scheda rotta e non fa fallire la run.
    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].phase == "detail"
    assert result.errors[0].url == FRAGOLE_URL


def test_returns_empty_list_when_the_homepage_has_no_film_cards(monkeypatch):
    _install(monkeypatch, {MULTISALA_CORSO_URL: EMPTY_PAGE})

    result = _connector().scrape("2026-11-28", dates=["2026-11-28"])

    assert result.films == []
    assert result.errors == []

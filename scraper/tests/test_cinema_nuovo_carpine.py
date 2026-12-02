"""Comportamento del connettore Carpine: pagina ufficiale CineGatti.

La fixture `cinegatti_carpine.html` è la pagina `/sale/nuovo-cinema-carpine/` del
2026-12-01: la sala ha annunciato un film per il 3-8 dicembre ma non ha ancora
pubblicato gli orari, quindi la pagina non contiene `ScreeningEvent`. Il caso
centrale è che una settimana senza orari produca `[]` senza eccezioni.
"""

from __future__ import annotations

from pathlib import Path
from unittest import mock

import responses

from scraper.config import CINEGATTI_BASE_URL, CINEGATTI_CARPINE_URL, PROJECT_USER_AGENT
from scraper.connectors.cinema_nuovo_carpine import NuovoCinemaCarpineConnector

FIXTURES = Path(__file__).parent / "fixtures"
CARPINE_HTML = (FIXTURES / "cinegatti_carpine.html").read_text(encoding="utf-8")


@responses.activate
def test_exposes_the_carpine_identity():
    connector = NuovoCinemaCarpineConnector()

    assert connector.cinema_name == "Nuovo Cinema Carpine"
    assert connector.cinema_slug == "nuovo-cinema-carpine"


def test_uses_the_official_sale_page_not_a_cinemap_fallback():
    assert CINEGATTI_CARPINE_URL == f"{CINEGATTI_BASE_URL}/sale/nuovo-cinema-carpine/"


@responses.activate
def test_returns_empty_list_for_a_week_without_screenings():
    responses.add(responses.GET, CINEGATTI_CARPINE_URL, body=CARPINE_HTML, status=200)

    result = NuovoCinemaCarpineConnector().scrape("2026-12-01", dates=[f"2026-12-{day:02d}" for day in range(1, 9)])

    assert result.films == []
    assert result.errors == []


@responses.activate
def test_sends_the_project_user_agent_with_one_request():
    responses.add(responses.GET, CINEGATTI_CARPINE_URL, body=CARPINE_HTML, status=200)

    NuovoCinemaCarpineConnector().scrape("2026-12-01", dates=["2026-12-01"])

    assert [call.request.url for call in responses.calls] == [CINEGATTI_CARPINE_URL]
    assert responses.calls[0].request.headers["User-Agent"] == PROJECT_USER_AGENT


@responses.activate
def test_records_the_error_without_raising_when_the_sale_page_is_unreachable():
    responses.add(responses.GET, CINEGATTI_CARPINE_URL, status=503)

    with mock.patch("scraper.http.time.sleep", return_value=None):
        result = NuovoCinemaCarpineConnector().scrape("2026-12-01", dates=["2026-12-01"])

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].cinema == "Nuovo Cinema Carpine"
    assert result.errors[0].phase == "scrape"
    assert result.errors[0].url == CINEGATTI_CARPINE_URL

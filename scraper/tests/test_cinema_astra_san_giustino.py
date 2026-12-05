"""Comportamento del connettore Cinema Teatro Astra (San Giustino).

La fixture `fixtures/astra_san_giustino_eventi_2026-12-05.html` è la pagina reale
`/programmazione/archivio` registrata il 2026-12-05: contiene 8 gruppi `h3` datati e 8
blocchi `.views-field-nothing` con gli eventi del 2025. Serve solo a esercitare il parser
sul markup reale: il connettore resta su `/programmazione/`, che il 2026-12-05 era vuota.

La fixture `fixtures/astra_san_giustino_programmazione.html` è la pagina corrente vuota
(0 gruppi datati): il connettore deve restituire `[]` senza errori.
"""

from __future__ import annotations

from pathlib import Path
from unittest import mock

import pytest
import responses

from scraper.config import (
    ASTRA_SAN_GIUSTINO_NAME,
    ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL,
    ASTRA_SAN_GIUSTINO_SLUG,
    PROJECT_USER_AGENT,
)
from scraper.connectors.cinema_astra_san_giustino import (
    CinemaAstraSanGiustinoConnector,
    parse_astra_programmazione,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures"

TODAY = "2026-12-05"
WEEK = [
    "2026-11-30",
    "2026-12-01",
    "2026-12-02",
    "2026-12-03",
    "2026-12-04",
    "2026-12-05",
    "2026-12-06",
    "2026-12-07",
]
# Finestra che copre i gruppi datati dell'archivio 2025 (16, 5 e 2 dicembre).
EVENTS_FIXTURE = "astra_san_giustino_eventi_2026-12-05.html"
EVENTS_WINDOW = [f"2025-12-{day:02d}" for day in range(1, 21)]

# Markup rotto: un blocco evento senza il gruppo `h3` che porta la data.
BROKEN_MARKUP = """
<html><body>
<div class="view view-eventi-astra">
  <div class="view-content">
    <div class="views-field views-field-nothing">
      <span class="field-content"><h4><a href="/eventi/senza-data">Senza data</a></h4></span>
    </div>
  </div>
</div>
</body></html>
"""


def _load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def _parse(page_html: str, dates: list[str] | None = None):
    return parse_astra_programmazione(
        page_html,
        dates or WEEK,
        cinema_name=ASTRA_SAN_GIUSTINO_NAME,
        cinema_slug=ASTRA_SAN_GIUSTINO_SLUG,
    )


def test_reads_title_date_and_time_from_the_archived_events_fixture():
    films = _parse(_load(EVENTS_FIXTURE), EVENTS_WINDOW)

    film = next(film for film in films if film.title == "Put your soul on your hand and walk")
    showing = film.present_in[0]
    assert showing.date == "2025-12-16"
    assert showing.times == ["21:00"]
    assert showing.cinema == ASTRA_SAN_GIUSTINO_NAME
    assert showing.cinema_slug == ASTRA_SAN_GIUSTINO_SLUG
    assert showing.source_url == "https://www.astrazioni.net/eventi/put-your-soul-your-hand-and-walk"


def test_reads_only_the_dated_groups_inside_the_window():
    films = _parse(_load(EVENTS_FIXTURE), EVENTS_WINDOW)

    dates = {showing.date for film in films for showing in film.present_in}
    assert dates == {"2025-12-02", "2025-12-05", "2025-12-16"}


def test_archived_events_outside_the_window_produce_no_films():
    films = _parse(_load(EVENTS_FIXTURE), WEEK)

    assert films == []


def test_programmazione_without_date_groups_returns_empty_list():
    films = _parse(_load("astra_san_giustino_programmazione.html"), WEEK)

    # Il 2026-12-05 la view corrente non pubblicava gruppi datati: zero film, nessuna eccezione.
    assert films == []


def test_raises_when_event_blocks_have_no_readable_date():
    with pytest.raises(ValueError):
        _parse(BROKEN_MARKUP, WEEK)


@responses.activate
def test_scrape_returns_no_films_and_no_errors_on_the_real_empty_page():
    responses.add(
        responses.GET,
        ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL,
        body=_load("astra_san_giustino_programmazione.html"),
        status=200,
    )

    result = CinemaAstraSanGiustinoConnector().scrape(TODAY, dates=WEEK)

    assert result.films == []
    assert result.errors == []


@responses.activate
def test_reports_parse_error_when_view_container_is_missing():
    responses.add(responses.GET, ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL, body="<html><body></body></html>", status=200)

    result = CinemaAstraSanGiustinoConnector().scrape(TODAY, dates=WEEK)

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].phase == "parse"
    assert result.errors[0].url == ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL


@responses.activate
def test_returns_error_result_when_programmazione_is_unreachable():
    responses.add(responses.GET, ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL, status=503)

    with mock.patch("scraper.http.time.sleep", return_value=None):
        result = CinemaAstraSanGiustinoConnector().scrape(TODAY, dates=WEEK)

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].phase == "scrape"
    assert result.errors[0].url == ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL


@responses.activate
def test_sends_project_user_agent():
    responses.add(
        responses.GET,
        ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL,
        body=_load("astra_san_giustino_programmazione.html"),
        status=200,
    )

    CinemaAstraSanGiustinoConnector().scrape(TODAY, dates=WEEK)

    assert responses.calls
    assert all(call.request.headers["User-Agent"] == PROJECT_USER_AGENT for call in responses.calls)


def test_fetch_film_detail_is_not_needed():
    connector = CinemaAstraSanGiustinoConnector()

    assert connector.fetch_film_detail("https://www.astrazioni.net/eventi/esempio") is None

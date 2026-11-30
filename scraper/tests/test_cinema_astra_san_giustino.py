"""Comportamento del connettore Cinema Teatro Astra (San Giustino).

La fixture `fixtures/astra_san_giustino_programmazione.html` è la pagina reale
`/programmazione/` registrata il 2026-11-30: contiene la view `view-eventi-astra`
**vuota**, quindi la programmazione osservata quella settimana è zero eventi.
Il ramo positivo del parser (titolo, data, orario) è coperto da un campione minimo di
markup Views, dichiarato nel test: se il sito pubblica eventi con un markup diverso,
il campione va sostituito con la riga reale.
"""

from __future__ import annotations

from pathlib import Path
from unittest import mock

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

TODAY = "2026-11-30"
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

# Campione minimo di una riga Views (classi strutturali di Views, non del tema):
# NON è una programmazione reale del cinema, serve solo a esercitare il parser.
VIEW_ROW_SAMPLE = """
<html><body>
<div class="view view-eventi-astra view-id-eventi_astra view-display-id-page_3">
  <div class="views-row views-row-1">
    <div class="views-field views-field-title">
      <span class="field-content"><a href="/eventi/il-ragazzo-e-l-airone">Il ragazzo e l'airone</a></span>
    </div>
    <div class="views-field views-field-field-data-evento">
      <span class="field-content">04/12/2026</span>
    </div>
    <div class="views-field views-field-field-orario">
      <span class="field-content">21:00</span>
    </div>
  </div>
</div>
</body></html>
"""

# Variante con la data in forma lunga e senza anno: deve risolversi nella finestra.
VIEW_ROW_LONG_DATE = """
<html><body>
<div class="view view-eventi-astra">
  <div class="views-row">
    <h3><a href="/eventi/proiezione">Proiezione del giovedì</a></h3>
    <div class="views-field views-field-field-data"><span class="field-content">4 dicembre</span></div>
    <span>18:30</span>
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


def test_real_programmazione_with_empty_view_produces_no_films():
    films = _parse(_load("astra_san_giustino_programmazione.html"), WEEK)

    # Al 2026-11-30 il cinema non pubblicava eventi: zero film, nessuna eccezione.
    assert films == []


def test_ignores_events_outside_the_requested_dates():
    films = _parse(VIEW_ROW_SAMPLE, ["2026-12-05"])

    assert films == []


def test_reads_title_date_and_time_from_a_view_row():
    films = _parse(VIEW_ROW_SAMPLE, ["2026-12-04"])

    assert [film.title for film in films] == ["Il ragazzo e l'airone"]
    showing = films[0].present_in[0]
    assert showing.date == "2026-12-04"
    assert showing.times == ["21:00"]
    assert showing.cinema == ASTRA_SAN_GIUSTINO_NAME
    assert showing.cinema_slug == ASTRA_SAN_GIUSTINO_SLUG
    assert showing.source_url == "https://www.astrazioni.net/eventi/il-ragazzo-e-l-airone"


def test_resolves_long_italian_date_without_year_inside_the_window():
    films = _parse(VIEW_ROW_LONG_DATE, ["2026-12-04"])

    assert [film.title for film in films] == ["Proiezione del giovedì"]
    assert films[0].present_in[0].times == ["18:30"]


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
def test_reports_parse_error_when_rows_have_no_readable_date():
    page = VIEW_ROW_SAMPLE.replace("04/12/2026", "").replace("21:00", "")
    responses.add(responses.GET, ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL, body=page, status=200)

    result = CinemaAstraSanGiustinoConnector().scrape(TODAY, dates=WEEK)

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].phase == "parse"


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

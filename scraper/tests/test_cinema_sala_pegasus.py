"""Comportamento del connettore Sala Pegasus sulla homepage ufficiale.

La fixture `pegasus_home.html` è la pagina `cinemasalapegasus.it` del 2026-12-01:
quattro film con righe `GIO. 26 NOVEMBRE - 18:00` (mese e anno non sempre
coerenti: compaiono anche date della settimana precedente). Il test verifica che
solo le date richieste entrino nel risultato.
"""

from __future__ import annotations

from pathlib import Path
import re

import responses

from scraper.config import PEGASUS_BASE_URL, PEGASUS_URL, PROJECT_USER_AGENT
from scraper.connectors.cinema_sala_pegasus import CinemaSalaPegasusConnector, parse_programming

FIXTURES = Path(__file__).parent / "fixtures"
PEGASUS_HTML = (FIXTURES / "pegasus_home.html").read_text(encoding="utf-8")

TODAY = "2026-12-01"
DATES = [f"2026-12-{day:02d}" for day in range(1, 9)]

FILM_PAGE_RE = re.compile(r"https://cinemasalapegasus\.it/(?!$).+")
FILM_SYNOPSIS = (
    "Una coppia si trasferisce in un villaggio norvegese e stringe amicizia con i vicini, "
    "finché un episodio che coinvolge i figli mette in discussione le convinzioni di tutti. "
    "Il film segue i silenzi, le incomprensioni e le crepe di una comunità che si crede accogliente."
)


def _film_page() -> str:
    return f"<html><body><article><p>{FILM_SYNOPSIS}</p></article></body></html>"


def _by_title(films, title):
    return next(film for film in films if film.title == title)


def _times_by_date(film):
    return {showing.date: showing.times for showing in film.present_in}


@responses.activate
def test_exposes_the_pegasus_identity():
    connector = CinemaSalaPegasusConnector()

    assert connector.cinema_name == "Cinéma Sala Pegasus"
    assert connector.cinema_slug == "cinema-sala-pegasus"


@responses.activate
def test_parses_dates_and_times_from_the_official_homepage():
    responses.add(responses.GET, PEGASUS_URL, body=PEGASUS_HTML, status=200)
    responses.add(responses.GET, FILM_PAGE_RE, body=_film_page(), status=200)

    result = CinemaSalaPegasusConnector().scrape(TODAY, dates=DATES)

    assert result.errors == []
    assert {film.title for film in result.films} == {
        "L’essere amato",
        "Fjord",
        "Bellissima",
        "I figli della scimmia",
    }
    assert _by_title(result.films, "Fjord").description == FILM_SYNOPSIS

    assert _times_by_date(_by_title(result.films, "L’essere amato")) == {"2026-12-01": ["21:00"]}
    assert _times_by_date(_by_title(result.films, "Bellissima")) == {"2026-12-01": ["18:00"]}
    assert _times_by_date(_by_title(result.films, "Fjord")) == {"2026-12-02": ["18:00", "21:00"]}


@responses.activate
def test_excludes_past_dates_printed_on_the_same_page():
    responses.add(responses.GET, PEGASUS_URL, body=PEGASUS_HTML, status=200)
    responses.add(responses.GET, FILM_PAGE_RE, body=_film_page(), status=200)

    result = CinemaSalaPegasusConnector().scrape(TODAY, dates=DATES)

    fjord = _by_title(result.films, "Fjord")
    assert "2026-11-26" not in {showing.date for showing in fjord.present_in}
    assert "2026-11-29" not in {showing.date for showing in fjord.present_in}


@responses.activate
def test_keeps_only_the_requested_window():
    responses.add(responses.GET, PEGASUS_URL, body=PEGASUS_HTML, status=200)
    responses.add(responses.GET, FILM_PAGE_RE, body=_film_page(), status=200)

    result = CinemaSalaPegasusConnector().scrape(TODAY, dates=["2026-12-04"])

    assert {film.title for film in result.films} == {"I figli della scimmia"}
    assert _times_by_date(result.films[0]) == {"2026-12-04": ["18:00"]}


@responses.activate
def test_tags_showings_with_cinema_identity_and_film_page_url():
    responses.add(responses.GET, PEGASUS_URL, body=PEGASUS_HTML, status=200)
    responses.add(responses.GET, FILM_PAGE_RE, body=_film_page(), status=200)

    result = CinemaSalaPegasusConnector().scrape(TODAY, dates=DATES)

    showing = _by_title(result.films, "Fjord").present_in[0]
    assert showing.cinema == "Cinéma Sala Pegasus"
    assert showing.cinema_slug == "cinema-sala-pegasus"
    assert showing.source_url == f"{PEGASUS_BASE_URL}/fjord/"


@responses.activate
def test_sends_the_project_user_agent():
    responses.add(responses.GET, PEGASUS_URL, body=PEGASUS_HTML, status=200)
    responses.add(responses.GET, FILM_PAGE_RE, body=_film_page(), status=200)

    CinemaSalaPegasusConnector().scrape(TODAY, dates=DATES)

    assert responses.calls[0].request.headers["User-Agent"] == PROJECT_USER_AGENT


@responses.activate
def test_records_the_error_without_raising_when_homepage_is_unreachable():
    responses.add(responses.GET, PEGASUS_URL, status=503)

    result = CinemaSalaPegasusConnector().scrape(TODAY, dates=DATES)

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].cinema == "Cinéma Sala Pegasus"
    assert result.errors[0].phase == "scrape"
    assert result.errors[0].url == PEGASUS_URL


def test_fetch_film_detail_is_not_needed():
    assert CinemaSalaPegasusConnector().fetch_film_detail("https://example.test/film") is None


def test_does_not_turn_a_price_line_into_a_showing():
    # «Ingresso 6.00 €» non è la continuazione di un giorno senza orari: senza
    # l'àncora sulla riga successiva diventerebbe lo spettacolo delle 06:00.
    html = """
    <html><body>
      <div class="wpb_text_column">
        <h3>Fjord</h3>
        <p>MAR. 02 DICEMBRE -</p>
        <p>Ingresso 6.00 €</p>
      </div>
    </body></html>
    """

    assert parse_programming(html, ["2026-12-02"]) == []

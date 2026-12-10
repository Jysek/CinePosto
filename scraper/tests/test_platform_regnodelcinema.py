"""Test della piattaforma Creaweb/Webtic su ilregnodelcinema.com.

Le fixture vengono dal censimento del 2026-12-09 (una GET per sala): Moretto e
Oz hanno il palinsesto settimanale, Delfino è la landing senza orari e deve
degradare a lista vuota senza errore.
"""

from __future__ import annotations

from pathlib import Path

import responses

from scraper.config import PROJECT_USER_AGENT
from scraper.connectors.creaweb import parse_schedule
from scraper.connectors.platform_regnodelcinema import RegnoDelCinemaConnector

FIXTURES = Path(__file__).parent / "fixtures" / "census"
TODAY = "2026-12-09"
BEHEMOT_TITLE = "BEHEMOT! UNA VITA. DA RICOMPORRE."

MORETTO_URL = "https://www.ilregnodelcinema.com/moretto/"
OZ_URL = "https://www.ilregnodelcinema.com/multisalaoz/"
DELFINO_URL = "https://www.ilregnodelcinema.com/eliseo/infocinema.php"

# HTML sintetico minimale: un solo film con la riga «Giovedì 01/01», senza anno.
_YEAR_BOUNDARY_HTML = """
<html><body>
<div class="filmContainer">
  <div class="locandina"><img src="../img/capodanno.jpg" /></div>
  <div class="datiFilm">
    <div class="titolo"><span class="newMovie">NEW! </span>Capodanno in sala</div>
    <div class="regia"><strong>Regia:</strong> Anna Bianchi</div>
    <div class="genere"><strong>Genere:</strong> Commedia</div>
    <div class="durata"><strong>Durata:</strong> 95'</div>
  </div>
  <ul class="orari">
    <li><div class="dayName">Gioved&igrave; 01/01</div><span class="orario_">18:00</span></li>
  </ul>
</div>
</body></html>
"""


def _fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def _connector(name: str, slug: str, url: str) -> RegnoDelCinemaConnector:
    return RegnoDelCinemaConnector(name, slug, url)


def _moretto() -> RegnoDelCinemaConnector:
    return _connector("Cinema Moretto", "cinema-moretto-brescia", MORETTO_URL)


def _add_html(url: str, fixture: str) -> None:
    responses.add(
        responses.GET,
        url,
        body=_fixture(fixture),
        status=200,
        content_type="text/html; charset=utf-8",
    )


@responses.activate
def test_moretto_parses_the_weekly_schedule_with_metadata():
    _add_html(MORETTO_URL, "regnodelcinema_moretto_2026-12-09.html")

    result = _moretto().scrape(TODAY)

    assert result.errors == []
    assert len(result.films) >= 5
    titles = {film.title for film in result.films}
    assert BEHEMOT_TITLE in titles
    # Si toglie solo «NEW!»: le code di sala restano nel titolo pubblicato.
    assert "BEHEMOT! UNA VITA. DA RICOMPORRE. | FILM IN INGLESE" in titles

    behemot = next(film for film in result.films if film.title == BEHEMOT_TITLE)
    showings = [showing for showing in behemot.present_in if showing.date == TODAY]
    assert len(showings) == 1
    assert showings[0].times == ["11:00", "16:40", "21:35"]
    assert showings[0].cinema == "Cinema Moretto"
    assert showings[0].cinema_slug == "cinema-moretto-brescia"
    assert showings[0].source_url == MORETTO_URL
    assert behemot.duration == "127 min"
    assert behemot.director == "Tony Gilroy"
    assert "Drammatico" in behemot.genres
    assert behemot.description is None
    assert behemot.poster is not None
    assert behemot.poster.startswith("https://www.ilregnodelcinema.com/")
    assert behemot.source_poster == behemot.poster


@responses.activate
def test_date_filter_keeps_only_the_requested_day():
    _add_html(MORETTO_URL, "regnodelcinema_moretto_2026-12-09.html")

    result = _moretto().scrape(TODAY, dates=["2026-12-10"])

    assert result.errors == []
    assert result.films
    for film in result.films:
        assert {showing.date for showing in film.present_in} == {"2026-12-10"}
    first = result.films[0]
    assert first.title == BEHEMOT_TITLE
    assert first.present_in[0].times == ["12:50", "16:50"]


@responses.activate
def test_three_halls_keep_their_identity_and_the_portal_stays_empty():
    _add_html(MORETTO_URL, "regnodelcinema_moretto_2026-12-09.html")
    _add_html(OZ_URL, "regnodelcinema_oz_2026-12-09.html")
    _add_html(DELFINO_URL, "regnodelcinema_delfino_2026-12-09.html")

    moretto = _moretto().scrape(TODAY)
    oz = _connector("Multisala Oz", "multisala-oz-brescia", OZ_URL).scrape(TODAY)
    delfino = _connector("Cinema Teatro Delfino", "cinema-teatro-delfino-milano", DELFINO_URL).scrape(TODAY)

    assert sum(len(result.films) for result in (moretto, oz, delfino)) >= 5
    showings = [showing for result in (moretto, oz) for film in result.films for showing in film.present_in]
    assert {showing.cinema_slug for showing in showings} == {
        "cinema-moretto-brescia",
        "multisala-oz-brescia",
    }
    for result, expected_slug in (
        (moretto, "cinema-moretto-brescia"),
        (oz, "multisala-oz-brescia"),
    ):
        assert result.errors == []
        assert result.films
        assert {showing.cinema_slug for film in result.films for showing in film.present_in} == {expected_slug}

    # Delfino è il portale senza orari: sala muta, non errore.
    assert delfino.films == []
    assert delfino.errors == []


@responses.activate
def test_forbidden_response_is_one_error_without_retry():
    responses.add(responses.GET, MORETTO_URL, status=403)

    result = _moretto().scrape(TODAY)

    assert result.films == []
    assert len(result.errors) == 1
    error = result.errors[0]
    assert error.phase == "scrape"
    assert error.url == MORETTO_URL
    # Il 403 è un blocco permanente: `retry_request` non insiste, una sola GET.
    assert len(responses.calls) == 1


@responses.activate
def test_request_identifies_the_project_with_its_user_agent():
    _add_html(MORETTO_URL, "regnodelcinema_moretto_2026-12-09.html")

    _moretto().scrape(TODAY)

    request = responses.calls[0].request
    assert request.headers["User-Agent"] == PROJECT_USER_AGENT
    assert request.headers["Accept"] == "text/html"


def test_parse_schedule_resolves_the_year_inside_the_requested_window():
    films = parse_schedule(
        _YEAR_BOUNDARY_HTML,
        cinema_name="Sala Sintetica",
        cinema_slug="sala-sintetica",
        page_url="https://example.com/sala/",
        today="2026-12-31",
        dates=["2027-01-01"],
    )

    assert len(films) == 1
    assert films[0].title == "Capodanno in sala"
    showing = films[0].present_in[0]
    assert showing.date == "2027-01-01"
    assert showing.times == ["18:00"]
    assert films[0].poster == "https://example.com/img/capodanno.jpg"


def test_parse_schedule_returns_empty_list_when_page_has_no_film_blocks():
    films = parse_schedule(
        "<html><body><p>Nessuna programmazione</p></body></html>",
        cinema_name="Sala Muta",
        cinema_slug="sala-muta",
        page_url="https://example.com/sala/",
        today=TODAY,
        dates=[TODAY],
    )

    assert films == []

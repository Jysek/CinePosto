"""Test del connettore Cinema Zenith su pagine reali registrate e risposte HTTP mockate."""

from __future__ import annotations

from pathlib import Path
import re
from unittest import mock

import requests
import responses

from scraper.config import CINEMA_ZENITH_BASE_URL, CINEMA_ZENITH_URL, CINEMA_ZENITH_WEEK_URL, PROJECT_USER_AGENT
from scraper.connectors.base import fill_synopses_from_film_pages
from scraper.connectors.cinema_zenith import CinemaZenithConnector
from scraper.models import Film, Showing

FIXTURES = Path(__file__).parent / "fixtures"

TODAY = "2026-09-20"

FILM_URL_RE = re.compile(r"https://cinemazenith\.it/film/")

# Sinossi finta ma plausibile (oltre MIN_SYNOPSIS_CHARS e più lunga del one-liner
# usato nei test): le fixture non hanno la pagina film, che in produzione è una GET
# per ogni film con trama debole.
FILM_SYNOPSIS = (
    "Una pasticcera di paese e il nipote attraversano l'Umbria per ritrovare il quaderno "
    "delle ricette perdute, tra forni antichi, sagre e rancori di famiglia che si sciolgono "
    "a tavola. Lungo la strada incontrano una banda di musicisti girovaghi, un sindaco che "
    "promette miracoli e un cane che conosce tutte le strade sterrate della valle."
)

# One-liner vero (> MIN_SYNOPSIS_CHARS): debole solo perché inizia con «film del».
ONE_LINER = (
    "film del 2026 diretto da Mario Rossi, con un cast di esordienti e una storia di paese "
    "raccontata in un'ora e mezza: non è una trama, è la scheda sintetica che Wikidata "
    "pubblica per ogni film."
)
ONE_LINER_FILM_URL = "https://cinemazenith.it/film/tic-toc/"
ONE_LINER_HOME = (
    '<script type="application/ld+json">'
    '{"@graph":['
    '{"@type":"Movie","@id":"https://cinemazenith.it/film/tic-toc/","name":"Tic Toc",'
    f'"description":"{ONE_LINER}"}},'
    '{"@type":"ScreeningEvent","name":"Tic Toc",'
    '"workPresented":{"@type":"Movie","@id":"https://cinemazenith.it/film/tic-toc/"},'
    '"startDate":"2026-09-20T18:30:00+02:00"}'
    "]}"
    "</script>"
)


def _load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def _film_page(synopsis: str, og_description: str = "og:description corta") -> str:
    """Pagina film minima: `article p` (vince) + og:description (perde)."""
    return (
        "<html><head>"
        f'<meta property="og:description" content="{og_description}"/>'
        "</head><body>"
        f"<article><p>{synopsis}</p></article>"
        "</body></html>"
    )


def _register_film_pages(synopsis: str = FILM_SYNOPSIS) -> None:
    """Registra la pagina film di ogni film della fixture: una GET per trama debole."""
    responses.add(responses.GET, FILM_URL_RE, body=_film_page(synopsis), status=200)


def _by_title(films: list[Film], title: str) -> Film:
    return next(film for film in films if film.title == title)


@responses.activate
def test_extracts_movie_and_screening_events_from_jsonld_graph():
    responses.add(responses.GET, CINEMA_ZENITH_URL, body=_load("zenith_home.html"), status=200)
    _register_film_pages()

    result = CinemaZenithConnector().scrape(TODAY, dates=[TODAY])

    assert len(result.errors) == 0
    assert {film.title for film in result.films} == {"The Invite – Il piacere è tutto nostro", "Dov’è la Fiesta?"}
    # Con eventi in homepage non deve servire la pagina settimana; le GET extra
    # sono solo le pagine film delle trame deboli.
    urls = [call.request.url for call in responses.calls]
    assert urls.count(CINEMA_ZENITH_URL) == 1
    assert CINEMA_ZENITH_WEEK_URL not in urls
    assert all(url.startswith("https://cinemazenith.it/film/") for url in urls[1:])


@responses.activate
def test_maps_work_presented_id_to_movie_metadata():
    responses.add(responses.GET, CINEMA_ZENITH_URL, body=_load("zenith_home.html"), status=200)
    _register_film_pages()

    result = CinemaZenithConnector().scrape(TODAY, dates=[TODAY])

    film = _by_title(result.films, "Dov’è la Fiesta?")
    assert film.director == "Niccolò Gentili"
    assert film.duration == "102 min"
    assert film.source_poster is not None


@responses.activate
def test_parses_iso_duration_to_minutes():
    responses.add(responses.GET, CINEMA_ZENITH_URL, body=_load("zenith_home.html"), status=200)
    _register_film_pages()

    result = CinemaZenithConnector().scrape(TODAY, dates=[TODAY])

    assert _by_title(result.films, "The Invite – Il piacere è tutto nostro").duration == "107 min"


@responses.activate
def test_tags_showings_with_cinema_name_and_slug():
    responses.add(responses.GET, CINEMA_ZENITH_URL, body=_load("zenith_home.html"), status=200)
    _register_film_pages()

    result = CinemaZenithConnector().scrape(TODAY, dates=[TODAY])

    showing = _by_title(result.films, "Dov’è la Fiesta?").present_in[0]
    assert showing.cinema == "Cinema Zenith"
    assert showing.cinema_slug == "cinema-zenith"


@responses.activate
def test_sends_project_user_agent():
    responses.add(responses.GET, CINEMA_ZENITH_URL, body=_load("zenith_home.html"), status=200)
    _register_film_pages()

    CinemaZenithConnector().scrape(TODAY, dates=[TODAY])

    assert responses.calls[0].request.headers["User-Agent"] == PROJECT_USER_AGENT


@responses.activate
def test_filters_events_outside_requested_dates():
    responses.add(responses.GET, CINEMA_ZENITH_URL, body=_load("zenith_home.html"), status=200)
    _register_film_pages()

    result = CinemaZenithConnector().scrape(TODAY, dates=["2026-09-25"])

    assert [film.title for film in result.films] == ["A Fox Under a Pink Moon"]
    assert result.films[0].present_in[0].times == ["21:00"]


@responses.activate
def test_decodes_html_entities_in_title():
    html = (
        '<script type="application/ld+json">'
        '{"@graph":['
        '{"@type":"Movie","@id":"https://cinemazenith.it/film/paw-patrol/","name":"Paw Patrol &#8211; Missione"},'
        '{"@type":"ScreeningEvent","name":"Paw Patrol &#8211; Missione",'
        '"workPresented":{"@type":"Movie","@id":"https://cinemazenith.it/film/paw-patrol/"},'
        '"startDate":"2026-09-20T15:00:00+02:00"}'
        "]}"
        "</script>"
    )
    responses.add(responses.GET, CINEMA_ZENITH_URL, body=html, status=200)
    _register_film_pages()

    result = CinemaZenithConnector().scrape(TODAY, dates=[TODAY])

    assert result.films[0].title == "Paw Patrol – Missione"


@responses.activate
def test_falls_back_to_week_page_when_homepage_has_no_events():
    responses.add(responses.GET, CINEMA_ZENITH_URL, body="<html><body>vuoto</body></html>", status=200)
    responses.add(responses.GET, CINEMA_ZENITH_WEEK_URL, body=_load("zenith_week.html"), status=200)

    result = CinemaZenithConnector().scrape(TODAY, dates=["2026-09-26"])

    assert {film.title for film in result.films} == {
        "Endless Cookie",
        "Como tú me ves",
        "PerSo Short Award",
        "A Fox Under a Pink Moon",
    }
    assert [call.request.url for call in responses.calls] == [CINEMA_ZENITH_URL, CINEMA_ZENITH_WEEK_URL]


@responses.activate
def test_returns_empty_list_when_page_has_no_screening_events():
    responses.add(responses.GET, CINEMA_ZENITH_URL, body="<html><body>vuoto</body></html>", status=200)
    responses.add(responses.GET, CINEMA_ZENITH_WEEK_URL, body="<html><body>vuoto</body></html>", status=200)

    result = CinemaZenithConnector().scrape(TODAY, dates=[TODAY])

    assert result.films == []
    assert result.errors == []


@responses.activate
def test_returns_error_result_when_both_sources_fail():
    responses.add(responses.GET, CINEMA_ZENITH_URL, body="<html><body>vuoto</body></html>", status=200)
    responses.add(responses.GET, CINEMA_ZENITH_WEEK_URL, status=503)

    with mock.patch("scraper.http.time.sleep", return_value=None):
        result = CinemaZenithConnector().scrape(TODAY, dates=[TODAY])

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].cinema == "Cinema Zenith"
    assert result.errors[0].phase == "scrape"
    assert result.errors[0].url == CINEMA_ZENITH_WEEK_URL


@responses.activate
def test_replaces_one_liner_with_first_article_paragraph_from_film_page():
    responses.add(responses.GET, CINEMA_ZENITH_URL, body=ONE_LINER_HOME, status=200)
    responses.add(
        responses.GET,
        ONE_LINER_FILM_URL,
        body=_film_page(FILM_SYNOPSIS, og_description="Trama da og:description che non deve vincere"),
        status=200,
    )

    result = CinemaZenithConnector().scrape(TODAY, dates=[TODAY])

    assert result.errors == []
    assert result.films[0].description == FILM_SYNOPSIS
    # La richiesta alla pagina film è registrata: una sola, dopo la homepage.
    assert [call.request.url for call in responses.calls] == [CINEMA_ZENITH_URL, ONE_LINER_FILM_URL]


@responses.activate
def test_keeps_one_liner_when_film_page_fails():
    responses.add(responses.GET, CINEMA_ZENITH_URL, body=ONE_LINER_HOME, status=200)
    responses.add(responses.GET, ONE_LINER_FILM_URL, status=500)

    with mock.patch("scraper.http.time.sleep", return_value=None):
        result = CinemaZenithConnector().scrape(TODAY, dates=[TODAY])

    # Errore non fatale: il film resta, con la descrizione originale.
    assert result.films[0].description == ONE_LINER
    assert len(result.errors) == 1
    assert result.errors[0].phase == "detail"
    assert result.errors[0].url == ONE_LINER_FILM_URL


@responses.activate
def test_synopsis_helper_never_fetches_a_host_outside_the_cinema():
    # `source_url` arriva dal markup della fonte: un `@id` ostile non deve far
    # partire una GET verso la rete interna.
    internal = "http://169.254.169.254/latest/meta-data/"
    responses.add(responses.GET, internal, body="<article><p>Trama interna</p></article>", status=200)
    film = Film(
        title="Ostile",
        title_normalized="ostile",
        description=None,
        present_in=[Showing(cinema="Cinema Zenith", cinema_slug="cinema-zenith", date=TODAY, source_url=internal)],
    )

    fill_synopses_from_film_pages(
        requests.Session(),
        [film],
        cinema_name="Cinema Zenith",
        label="ZENITH",
        base_url=CINEMA_ZENITH_BASE_URL,
    )

    assert len(responses.calls) == 0
    assert film.description is None

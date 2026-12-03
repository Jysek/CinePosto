"""Test del connettore CineGatti (Méliès + Sant'Angelo) su pagine reali registrate.

Fixture scaricate **una volta sola** il 2026-11-30 con lo User-Agent del progetto:

- `cinegatti_melies.html`: 6 film, 16 proiezioni, giorni 2026-11-30 → 2026-12-06;
- `cinegatti_santangelo.html`: nessun `ScreeningEvent` (sala senza programmazione
  in quella settimana).

Le pagine espongono microdata `ScreeningEvent` con `startDate` in `content` e il
`Movie` annidato in `workPresented`. Se il sito cambia markup le fixture vanno
ri-registrate.
"""

from __future__ import annotations

from pathlib import Path
import re
from unittest import mock

import requests
import responses

from scraper.config import (
    CINEGATTI_BASE_URL,
    CINEGATTI_MELIES_URL,
    CINEGATTI_SANTANGELO_URL,
    PROJECT_USER_AGENT,
)
from scraper.connectors.cinegatti import CineGattiConnector
from scraper.models import Film

FIXTURES = Path(__file__).parent / "fixtures"

MELIES_NAME = "Nuovo Cinema Méliès"
MELIES_SLUG = "cinema-melies"
SANTANGELO_NAME = "Sant'Angelo Cinematografo"
SANTANGELO_SLUG = "sant-angelo-cinematografo"

TODAY = "2026-11-30"
DATES = ["2026-11-30", "2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-05", "2026-12-06"]

FILM_URL_RE = re.compile(r"https://www\.cinegatti\.it/films/")

# Sinossi finta ma plausibile (oltre MIN_SYNOPSIS_CHARS): le fixture non hanno la
# pagina film, una GET per ogni trama debole.
FILM_SYNOPSIS = (
    "Una pasticcera di paese e il nipote attraversano l'Umbria per ritrovare il quaderno "
    "delle ricette perdute, tra forni antichi, sagre e rancori di famiglia che si sciolgono "
    "a tavola. Lungo la strada incontrano una banda di musicisti girovaghi, un sindaco che "
    "promette miracoli e un cane che conosce tutte le strade sterrate della valle."
)


def _load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def _melies() -> CineGattiConnector:
    return CineGattiConnector(MELIES_NAME, MELIES_SLUG, CINEGATTI_MELIES_URL)


def _santangelo() -> CineGattiConnector:
    return CineGattiConnector(SANTANGELO_NAME, SANTANGELO_SLUG, CINEGATTI_SANTANGELO_URL)


def _film_page(synopsis: str) -> str:
    """Pagina film minima: il primo `article p` è la trama cercata."""
    return f"<html><body><article><p>{synopsis}</p></article></body></html>"


def _register_film_pages() -> None:
    """Registra la pagina film di ogni film: una GET per trama debole."""
    responses.add(responses.GET, FILM_URL_RE, body=_film_page(FILM_SYNOPSIS), status=200)


def _by_title(films: list[Film], title: str) -> Film:
    return next(film for film in films if film.title == title)


@responses.activate
def test_extracts_six_movies_and_sixteen_screenings_from_melies_page():
    responses.add(responses.GET, CINEGATTI_MELIES_URL, body=_load("cinegatti_melies.html"), status=200)
    _register_film_pages()

    result = _melies().scrape(TODAY, dates=DATES)

    assert result.errors == []
    assert {film.title for film in result.films} == {
        "Scrooge e gli Spiriti del Natale",
        "Il canto della foresta",
        "Una giornata maledettamente...",
        "FIDEL DA VICINO",
        "Lei che brilla nella battaglia",
        "Butterfly Jam",
    }
    assert sum(len(showing.times) for film in result.films for showing in film.present_in) == 16


@responses.activate
def test_parses_screening_dates_and_times_from_microdata():
    responses.add(responses.GET, CINEGATTI_MELIES_URL, body=_load("cinegatti_melies.html"), status=200)
    _register_film_pages()

    result = _melies().scrape(TODAY, dates=DATES)
    film = _by_title(result.films, "Scrooge e gli Spiriti del Natale")

    by_date = {showing.date: showing.times for showing in film.present_in}
    assert by_date["2026-11-30"] == ["18:30", "21:30"]
    assert by_date["2026-12-01"] == ["21:30"]
    assert film.duration == "116 min"


@responses.activate
def test_groups_multiple_times_into_the_same_day():
    responses.add(responses.GET, CINEGATTI_MELIES_URL, body=_load("cinegatti_melies.html"), status=200)
    _register_film_pages()

    result = _melies().scrape(TODAY, dates=DATES)
    film = _by_title(result.films, "Butterfly Jam")

    assert [showing.date for showing in film.present_in] == [
        "2026-12-03",
        "2026-12-04",
        "2026-12-05",
        "2026-12-06",
    ]
    assert {showing.date: showing.times for showing in film.present_in}["2026-12-06"] == ["17:00", "21:30"]


@responses.activate
def test_filters_screenings_outside_requested_dates():
    responses.add(responses.GET, CINEGATTI_MELIES_URL, body=_load("cinegatti_melies.html"), status=200)
    _register_film_pages()

    result = _melies().scrape(TODAY, dates=["2026-12-02"])

    assert {film.title for film in result.films} == {"Una giornata maledettamente...", "FIDEL DA VICINO"}
    assert _by_title(result.films, "FIDEL DA VICINO").present_in[0].times == ["21:00"]


@responses.activate
def test_tags_showings_with_the_cinema_name_and_slug_of_the_instance():
    responses.add(responses.GET, CINEGATTI_MELIES_URL, body=_load("cinegatti_melies.html"), status=200)
    responses.add(responses.GET, CINEGATTI_SANTANGELO_URL, body=_load("cinegatti_santangelo.html"), status=200)
    _register_film_pages()

    melies = _melies().scrape(TODAY, dates=DATES)
    santangelo = _santangelo().scrape(TODAY, dates=DATES)

    showing = _by_title(melies.films, "Scrooge e gli Spiriti del Natale").present_in[0]
    assert showing.cinema == MELIES_NAME
    assert showing.cinema_slug == MELIES_SLUG
    # Due istanze distinte non si contaminano: la seconda pagina non produce film.
    assert santangelo.films == []
    assert santangelo.errors == []


@responses.activate
def test_santangelo_page_without_screening_events_returns_empty_list():
    responses.add(responses.GET, CINEGATTI_SANTANGELO_URL, body=_load("cinegatti_santangelo.html"), status=200)

    result = _santangelo().scrape(TODAY, dates=DATES)

    assert result.films == []
    assert result.errors == []
    # Nessun film, quindi nessuna richiesta alla pagina film: solo la pagina sala.
    assert [call.request.url for call in responses.calls] == [CINEGATTI_SANTANGELO_URL]


@responses.activate
def test_sends_project_user_agent():
    responses.add(responses.GET, CINEGATTI_MELIES_URL, body=_load("cinegatti_melies.html"), status=200)
    _register_film_pages()

    _melies().scrape(TODAY, dates=DATES)

    assert responses.calls[0].request.headers["User-Agent"] == PROJECT_USER_AGENT


@responses.activate
def test_returns_error_result_when_page_unreachable():
    responses.add(responses.GET, CINEGATTI_MELIES_URL, status=503)

    with mock.patch("scraper.http.time.sleep", return_value=None):
        result = _melies().scrape(TODAY, dates=DATES)

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].cinema == MELIES_NAME
    assert result.errors[0].phase == "scrape"
    assert result.errors[0].url == CINEGATTI_MELIES_URL


@responses.activate
def test_replaces_weak_description_with_first_article_paragraph_of_film_page():
    responses.add(responses.GET, CINEGATTI_MELIES_URL, body=_load("cinegatti_melies.html"), status=200)
    _register_film_pages()

    result = _melies().scrape(TODAY, dates=["2026-11-30"])

    assert result.errors == []
    assert _by_title(result.films, "Scrooge e gli Spiriti del Natale").description == FILM_SYNOPSIS


@responses.activate
def test_keeps_original_description_when_film_page_fails():
    responses.add(responses.GET, CINEGATTI_MELIES_URL, body=_load("cinegatti_melies.html"), status=200)
    responses.add(responses.GET, FILM_URL_RE, status=500)

    with mock.patch("scraper.http.time.sleep", return_value=None):
        result = _melies().scrape(TODAY, dates=["2026-11-30"])

    # Errore non fatale: il film resta, con la descrizione originale (vuota).
    assert len(result.films) == 1
    assert result.films[0].description is None
    assert len(result.errors) == 1
    assert result.errors[0].phase == "detail"


FULL_XLIV_TITLE = "XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO”"
TRUNCATED_XLIV_TITLE = "XLIV PRIMO PIANO SULL’AUTORE..."


@responses.activate
def test_resolves_truncated_title_from_linked_film_page():
    connector = _melies()
    films = connector._extract(_load("cinegatti_melies_2026-12-03.html"))
    truncated = _by_title(films, TRUNCATED_XLIV_TITLE)
    film_url = truncated.present_in[0].source_url
    responses.add(responses.GET, film_url, body=_load("cinegatti_film_xliv.html"), status=200)

    connector._resolve_truncated_titles(requests.Session(), films, base_url=CINEGATTI_BASE_URL, label="CINEGATTI")

    assert _by_title(films, FULL_XLIV_TITLE).title == FULL_XLIV_TITLE
    # Un solo film è troncato: una sola richiesta alla sua pagina film.
    assert [call.request.url for call in responses.calls] == [film_url]


@responses.activate
def test_does_not_request_film_pages_when_titles_are_complete():
    connector = _melies()
    complete_titles = {"Lei che brilla nella battaglia", "Butterfly Jam"}
    films = [
        film for film in connector._extract(_load("cinegatti_melies_2026-12-03.html")) if film.title in complete_titles
    ]

    connector._resolve_truncated_titles(requests.Session(), films, base_url=CINEGATTI_BASE_URL, label="CINEGATTI")

    assert list(responses.calls) == []
    assert {film.title for film in films} == complete_titles


def test_fetch_film_detail_is_not_needed_for_sale_page_metadata():
    assert _melies().fetch_film_detail(CINEGATTI_MELIES_URL) is None

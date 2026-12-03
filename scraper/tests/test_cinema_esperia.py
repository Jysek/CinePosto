"""Test del connettore Cinema Esperia su pagina reale registrata e HTTP mockato.

Fixture `esperia_home.html` scaricata **una volta sola** (2026-11-30) con lo
User-Agent del progetto: 10 `ScreeningEvent` microdata, 4 film, giorni
2026-12-01 e 2026-12-02. Se il sito cambia markup va ri-registrata.
"""

from __future__ import annotations

from pathlib import Path
import re
from unittest import mock

import responses

from scraper.config import ESPERIA_URL, PROJECT_USER_AGENT
from scraper.connectors.cinema_esperia import CinemaEsperiaConnector
from scraper.connectors.schema_org import filter_films_to_dates
from scraper.models import Film

FIXTURES = Path(__file__).parent / "fixtures"

FILM_URL_RE = re.compile(r"https://www\.cinemaesperiabastia\.it/films/")

# Sinossi finta ma plausibile (oltre MIN_SYNOPSIS_CHARS): le description della
# fixture sono one-liner deboli, quindi `scrape()` chiede una pagina per film.
FILM_SYNOPSIS = (
    "Un soliloquio intimista e spiazzante dove la musica diventa ricerca di senso e "
    "vocazione d'artista, tra prove in sala, silenzi lunghi e un'amicizia che si "
    "riaccende una sera alla volta nel piccolo teatro di provincia."
)


def _load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def _extract() -> list[Film]:
    return CinemaEsperiaConnector()._extract(_load("esperia_home.html"))


def _by_title(films: list[Film], title: str) -> Film:
    return next(film for film in films if film.title == title)


def _film_page(synopsis: str) -> str:
    return f"<html><body><article><p>{synopsis}</p></article></body></html>"


def test_returns_four_films_from_ten_screenings_in_fixture():
    films = _extract()

    assert {film.title for film in films} == {
        "Lorenzo",
        "La notte delle fragole",
        "Hexe",
        "Il rumore delle cose nuove",
    }
    assert sum(len(showing.times) for film in films for showing in film.present_in) == 10


def test_returns_real_times_for_la_notte_delle_fragole_on_both_days():
    film = _by_title(_extract(), "La notte delle fragole")

    assert [(showing.date, showing.times) for showing in film.present_in] == [
        ("2026-12-01", ["18:00", "21:30"]),
        ("2026-12-02", ["18:00", "21:30"]),
    ]


def test_filters_events_outside_requested_dates():
    films = _extract()

    kept = filter_films_to_dates(films, ["2026-12-01"])

    assert len(kept) == 4
    assert all(showing.date == "2026-12-01" for film in kept for showing in film.present_in)
    assert filter_films_to_dates(films, ["2026-12-03"]) == []


def test_tags_showings_with_cinema_name_and_slug():
    showing = _extract()[0].present_in[0]

    assert showing.cinema == "Cinema Esperia"
    assert showing.cinema_slug == "cinema-esperia"


def test_home_2100_stays_home_and_does_not_become_hexe():
    # Fixture del 2026-12-03: l'evento HOME delle 21:00 vive accanto a Hexe.
    # Deve restare HOME e non finire sulla scheda di Hexe.
    films = CinemaEsperiaConnector()._extract(_load("esperia_home_2026-12-03.html"))

    home = _by_title(films, "HOME")
    hexe = _by_title(films, "Hexe")

    assert [(showing.date, showing.times) for showing in home.present_in] == [
        ("2026-12-03", ["21:00"]),
        ("2026-12-04", ["21:00"]),
    ]
    assert home.duration == "19 min"
    assert not any("21:00" in showing.times for showing in hexe.present_in)


def test_returns_no_duration_when_iso_duration_is_malformed():
    # Il sito pubblica "PT84 minM": prefisso ISO con corpo irriconoscibile,
    # quindi meglio nessuna durata che una stringa scartata dal normalizer.
    assert _by_title(_extract(), "Lorenzo").duration is None


@responses.activate
def test_returns_error_result_when_homepage_unreachable():
    responses.add(responses.GET, ESPERIA_URL, status=503)

    with mock.patch("scraper.http.time.sleep", return_value=None):
        result = CinemaEsperiaConnector().scrape("2026-12-01", dates=["2026-12-01"])

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].cinema == "Cinema Esperia"
    assert result.errors[0].phase == "scrape"
    assert result.errors[0].url == ESPERIA_URL


@responses.activate
def test_replaces_weak_synopsis_with_film_page_paragraph():
    responses.add(responses.GET, ESPERIA_URL, body=_load("esperia_home.html"), status=200)
    responses.add(responses.GET, FILM_URL_RE, body=_film_page(FILM_SYNOPSIS), status=200)

    result = CinemaEsperiaConnector().scrape("2026-12-01", dates=["2026-12-01"])

    assert result.errors == []
    assert len(result.films) == 4
    assert all(film.description == FILM_SYNOPSIS for film in result.films)
    # Una richiesta per la home + una per ognuno dei 4 film con trama debole.
    assert len(responses.calls) == 5
    assert responses.calls[0].request.headers["User-Agent"] == PROJECT_USER_AGENT

"""Test del connettore UCI su più teatri: stessa API, identità per istanza.

Il teatro è parametrizzato sullo slug dell'API; nome e slug della sala viaggiano
nell'istanza. Questi test usano risposte inline: nessuna rete.
"""

from __future__ import annotations

import responses

from scraper.config import (
    UCI_BASE_URL,
    UCI_CINEMA_NAME,
    UCI_CINEMA_SLUG,
    UCI_PROGRAMMING_URL,
    UCI_PROGRAMMING_URL_TEMPLATE,
    UCI_THEATRE_API_SLUG,
)
from scraper.connectors.uci import UCIConnector

DATE = "2026-06-12"
# Secondo teatro volutamente fittizio: il test non inventa sale del registro.
SECOND_THEATRE_SLUG = "uci-cinemas-secondo-teatro"
SECOND_CINEMA_NAME = "UCI Cinemas Secondo Teatro"
SECOND_CINEMA_SLUG = "uci-secondo-teatro"


def _programming_url(theatre_slug: str, date: str = DATE) -> str:
    return UCI_PROGRAMMING_URL_TEMPLATE.format(theatre=theatre_slug, date=date)


def _detail_url(film_slug: str) -> str:
    return f"{UCI_BASE_URL}/film/{film_slug}/"


def _movie(title: str, film_slug: str) -> dict:
    """Una voce dell'API programming con uno spettacolo alle 18:00 del giorno dato."""
    return {
        "id": 1,
        "title": title,
        "slug": film_slug,
        "screens": [
            {
                "2D": [
                    {
                        "language": {"name": "ITA"},
                        "screen": {"name": "2D"},
                        "performances": [{"actual_start_at": "18:00", "day": DATE, "room": "Sala 1"}],
                    }
                ]
            }
        ],
    }


def _register_theatre(theatre_slug: str, title: str, film_slug: str) -> None:
    """Registra programming e pagina film del teatro, così la scrape non tocca la rete."""
    responses.add(
        responses.GET,
        _programming_url(theatre_slug),
        json={"data": [_movie(title, film_slug)]},
        status=200,
    )
    responses.add(responses.GET, _detail_url(film_slug), body="<html><body></body></html>", status=200)


@responses.activate
def test_two_theatres_produce_showings_with_their_own_cinema():
    _register_theatre(UCI_THEATRE_API_SLUG, "Film di Perugia", "film-di-perugia")
    _register_theatre(SECOND_THEATRE_SLUG, "Film del Secondo Teatro", "film-secondo-teatro")

    perugia = UCIConnector()
    secondo = UCIConnector(SECOND_THEATRE_SLUG, SECOND_CINEMA_NAME, SECOND_CINEMA_SLUG)
    result_perugia = perugia.scrape(DATE)
    result_secondo = secondo.scrape(DATE)

    assert perugia.cinema_name == UCI_CINEMA_NAME
    assert perugia.cinema_slug == UCI_CINEMA_SLUG
    assert secondo.cinema_name == SECOND_CINEMA_NAME
    assert secondo.cinema_slug == SECOND_CINEMA_SLUG
    assert perugia.cinema_slug != secondo.cinema_slug

    assert result_perugia.errors == []
    assert result_secondo.errors == []
    assert {film.title for film in result_perugia.films} == {"Film di Perugia"}
    assert {film.title for film in result_secondo.films} == {"Film del Secondo Teatro"}
    for result, expected_name, expected_slug in (
        (result_perugia, UCI_CINEMA_NAME, UCI_CINEMA_SLUG),
        (result_secondo, SECOND_CINEMA_NAME, SECOND_CINEMA_SLUG),
    ):
        showings = [showing for film in result.films for showing in film.present_in]
        assert showings
        assert {showing.cinema for showing in showings} == {expected_name}
        assert {showing.cinema_slug for showing in showings} == {expected_slug}

    # Ogni istanza ha interrogato il programming del proprio teatro.
    programming_calls = [call.request.url for call in responses.calls if "/programming/" in call.request.url]
    assert programming_calls == [_programming_url(UCI_THEATRE_API_SLUG), _programming_url(SECOND_THEATRE_SLUG)]


@responses.activate
def test_default_connector_keeps_the_perugia_url_and_config_names():
    # La costante storica resta formattabile con `date`: canarino e healthcheck la
    # importano con quel contratto, e senza argomenti il connettore deve usarla.
    assert UCI_PROGRAMMING_URL.format(date=DATE) == _programming_url(UCI_THEATRE_API_SLUG)
    _register_theatre(UCI_THEATRE_API_SLUG, "Film di Perugia", "film-di-perugia")

    connector = UCIConnector()

    assert connector.cinema_name == UCI_CINEMA_NAME
    assert connector.cinema_slug == UCI_CINEMA_SLUG
    result = connector.scrape(DATE)

    assert result.errors == []
    assert [film.title for film in result.films] == ["Film di Perugia"]
    programming_calls = [call.request.url for call in responses.calls if "/programming/" in call.request.url]
    assert programming_calls == [_programming_url(UCI_THEATRE_API_SLUG)]

"""Test di The Space su più sale: venue e ripiego CineMap sono per istanza.

La classe è già parametrizzata su (cinema_id, name, slug, cinema_url, cinemap_url):
questi test dimostrano che due istanze del registro (Corciano 1027, Terni 1006)
producono risultati distinti senza condividere né il venue né il ripiego CineMap.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import responses

from scraper.config import (
    CINEMAP_CORCIANO_URL,
    CINEMAP_TERNI_URL,
    THE_SPACE_AUTH_URL,
    THE_SPACE_CINEMA_ID,
    THE_SPACE_CINEMA_NAME,
    THE_SPACE_CINEMA_SLUG,
    THE_SPACE_CINEMA_URL,
    THE_SPACE_CINEMAS_URL,
    THE_SPACE_TERNI_ID,
    THE_SPACE_TERNI_NAME,
    THE_SPACE_TERNI_SLUG,
    THE_SPACE_TERNI_URL,
    thespace_films_url,
)
from scraper.connectors.cinemap import clear_movie_cache
from scraper.connectors.thespace import TheSpaceConnector

FIXTURES = Path(__file__).parent / "fixtures"
DATE = "2026-09-19"
CINEMAS_FIXTURE = "thespace_terni_cinemas_2026-09-19.json"
FILMS_FIXTURE = "thespace_terni_films_2026-09-19.json"


def _fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _corciano(cinemap_url: str | None = None) -> TheSpaceConnector:
    return TheSpaceConnector(
        THE_SPACE_CINEMA_ID,
        THE_SPACE_CINEMA_NAME,
        THE_SPACE_CINEMA_SLUG,
        THE_SPACE_CINEMA_URL,
        cinemap_url,
    )


def _terni(cinemap_url: str | None = None) -> TheSpaceConnector:
    return TheSpaceConnector(
        THE_SPACE_TERNI_ID,
        THE_SPACE_TERNI_NAME,
        THE_SPACE_TERNI_SLUG,
        THE_SPACE_TERNI_URL,
        cinemap_url,
    )


def _films_calls() -> list[str]:
    return [call.request.url for call in responses.calls if "/films" in call.request.url]


def _cinemap_html(title: str) -> str:
    """Pagina CineMap inline con un solo `ScreeningEvent` nella data richiesta.

    `workPresented` è una stringa, non un oggetto con `@id`: così il ripiego non
    produce una `source_url` verso la scheda film e il test non deve mockarla.
    """
    events = [
        {
            "@context": "https://schema.org",
            "@type": "ScreeningEvent",
            "name": title,
            "startDate": "2026-09-19T18:30:00Z",
            "inLanguage": "it",
            "workPresented": title,
        }
    ]
    return f'<script type="application/ld+json">{json.dumps(events)}</script>'


@pytest.fixture(autouse=True)
def _isolate_movie_cache():
    """Cache film vuota a ogni test: nessun metadato CineMap sopravvive al test."""
    clear_movie_cache()
    yield
    clear_movie_cache()


@responses.activate
def test_two_venues_produce_distinct_results_with_their_own_identity():
    responses.add(responses.POST, THE_SPACE_AUTH_URL, json={"result": {}}, status=200)
    responses.add(responses.GET, THE_SPACE_CINEMAS_URL, json=_fixture(CINEMAS_FIXTURE), status=200)
    # Stesso corpo per entrambe le URL: il parser usa l'identità dell'istanza, non quella
    # del payload, quindi Terni e Corciano devono restare distinguibili dal connettore.
    films_payload = _fixture(FILMS_FIXTURE)
    responses.add(responses.GET, thespace_films_url(THE_SPACE_CINEMA_ID), json=films_payload, status=200)
    responses.add(responses.GET, thespace_films_url(THE_SPACE_TERNI_ID), json=films_payload, status=200)

    corciano = _corciano().scrape(DATE, dates=[DATE])
    terni = _terni().scrape(DATE, dates=[DATE])

    assert corciano is not terni
    assert corciano.errors == []
    assert terni.errors == []
    for result, expected_name, expected_slug in (
        (corciano, THE_SPACE_CINEMA_NAME, THE_SPACE_CINEMA_SLUG),
        (terni, THE_SPACE_TERNI_NAME, THE_SPACE_TERNI_SLUG),
    ):
        assert result.films
        showings = [showing for film in result.films for showing in film.present_in]
        assert showings
        assert {showing.cinema for showing in showings} == {expected_name}
        assert {showing.cinema_slug for showing in showings} == {expected_slug}

    # Ogni istanza ha interrogato il proprio venue, non quello dell'altra: lo scrape è
    # sequenziale, quindi l'ordine delle chiamate è quello delle due istanze.
    query = f"showingDate={DATE}&includesSession=true&includeSessionAttributes=true"
    assert _films_calls() == [
        f"{thespace_films_url(THE_SPACE_CINEMA_ID)}?{query}",
        f"{thespace_films_url(THE_SPACE_TERNI_ID)}?{query}",
    ]
    assert {film.title for film in corciano.films} == {"Il Gladiatore", "Vermiglio"}
    assert {film.title for film in terni.films} == {"Il Gladiatore", "Vermiglio"}


@responses.activate
def test_cinemap_fallback_reads_each_instance_own_url():
    # API ufficiale bloccata (403 Cloudflare): ogni istanza deve leggere la propria
    # pagina CineMap, non quella di un'altra sala.
    responses.add(responses.POST, THE_SPACE_AUTH_URL, status=403)
    responses.add(responses.GET, CINEMAP_CORCIANO_URL, body=_cinemap_html("Film di Corciano"), status=200)
    responses.add(responses.GET, CINEMAP_TERNI_URL, body=_cinemap_html("Film di Terni"), status=200)

    corciano = _corciano(CINEMAP_CORCIANO_URL).scrape(DATE, dates=[DATE])
    terni = _terni(CINEMAP_TERNI_URL).scrape(DATE, dates=[DATE])

    assert corciano.errors == []
    assert terni.errors == []
    assert {film.title for film in corciano.films} == {"Film di Corciano"}
    assert {film.title for film in terni.films} == {"Film di Terni"}

    for result, expected_name, expected_slug in (
        (corciano, THE_SPACE_CINEMA_NAME, THE_SPACE_CINEMA_SLUG),
        (terni, THE_SPACE_TERNI_NAME, THE_SPACE_TERNI_SLUG),
    ):
        showings = [showing for film in result.films for showing in film.present_in]
        assert showings
        assert {showing.cinema for showing in showings} == {expected_name}
        assert {showing.cinema_slug for showing in showings} == {expected_slug}
        assert {showing.date for showing in showings} == {DATE}

    requested = [call.request.url for call in responses.calls]
    assert CINEMAP_CORCIANO_URL in requested
    assert CINEMAP_TERNI_URL in requested

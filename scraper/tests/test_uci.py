"""Test del connettore UCI su risposte dell'API programming registrate."""

from __future__ import annotations

import json
from unittest import mock

import responses

from scraper.config import UCI_BASE_URL, UCI_PROGRAMMING_URL
from scraper.connectors.uci import UCIConnector, _clean_description, _extract_detail_metadata, _strip_html

_PROGRAMMING_DAY_ONE = UCI_PROGRAMMING_URL.format(date="2026-06-12")
_PROGRAMMING_DAY_TWO = UCI_PROGRAMMING_URL.format(date="2026-06-13")


def _detail_url(slug: str) -> str:
    """URL della pagina film UCI per lo slug dato."""
    return f"{UCI_BASE_URL}/film/{slug}/"


def _detail_page(duration: str = "PT1H49M", director: str = "Paolo Sorrentino") -> str:
    """Pagina film con il JSON-LD `Movie` che porta durata e regia."""
    payload = {
        "@context": "https://schema.org",
        "@type": "Movie",
        "name": "Test Film",
        "duration": duration,
        "director": {"@type": "Person", "name": director},
    }
    return f'<html><head><script type="application/ld+json">{json.dumps(payload)}</script></head></html>'


def _movie(title: str = "Test Film", slug: str = "test-film", **extra) -> dict:
    """Una voce dell'API programming con uno spettacolo alle 18:00."""
    return {
        "id": 1,
        "title": title,
        "slug": slug,
        "screens": [
            {
                "2D": [
                    {
                        "language": {"name": "ITA"},
                        "screen": {"name": "2D"},
                        "performances": [{"actual_start_at": "18:00", "room": "Sala 1"}],
                    }
                ]
            }
        ],
        **extra,
    }


def test_strip_html():
    assert _strip_html("<p>Hello <b>world</b></p>") == "Hello world"
    assert _strip_html("No tags") == "No tags"
    assert _strip_html("") == ""


def test_clean_description_removes_prefix_trailer_and_keeps_paragraphs():
    """Prefisso, coda sui minuti e tag spariscono; i paragrafi restano separati."""
    raw = (
        "<p>CONTENUTO ALTERNATIVO: Prima parte della trama.</p>"
        "<p>Seconda parte <b>con</b> enfasi.</p>"
        "<p>Si ricorda che il film inizia circa 25 minuti prima dell'orario indicato.</p>"
    )

    assert _clean_description(raw) == "Prima parte della trama.\n\nSeconda parte con enfasi."


def test_clean_description_collapses_spaces_inside_each_paragraph():
    assert _clean_description("<p>Prima    parte.</p><p>Seconda   parte.</p>") == "Prima parte.\n\nSeconda parte."


def test_clean_description_returns_none_for_empty_text():
    assert _clean_description("") is None
    assert _clean_description("<p>   </p>") is None


def test_extract_detail_metadata_reads_duration_and_director():
    assert _extract_detail_metadata(_detail_page()) == {"duration": "109 min", "director": "Paolo Sorrentino"}


def test_extract_detail_metadata_accepts_director_as_plain_string():
    payload = {"@type": "Movie", "duration": "PT96M", "director": "Paolo Sorrentino"}
    html = f'<script type="application/ld+json">{json.dumps(payload)}</script>'

    assert _extract_detail_metadata(html) == {"duration": "96 min", "director": "Paolo Sorrentino"}


def test_extract_detail_metadata_returns_empty_without_movie_node():
    assert _extract_detail_metadata("<html><body><p>Nessun JSON-LD.</p></body></html>") == {}


@responses.activate
def test_uci_connector_scrape():
    responses.add(
        responses.GET,
        _PROGRAMMING_DAY_ONE,
        json={
            "data": [
                {
                    "id": 1,
                    "title": "Test Film",
                    "slug": "test-film",
                    "poster": "https://example.com/poster.jpg",
                    "description": "<p>A test film</p>",
                    "genres": [{"name": "Drama"}],
                    "screens": [
                        {
                            "2D": [
                                {
                                    "language": {"name": "ITA"},
                                    "screen": {"name": "2D"},
                                    "performances": [
                                        {"actual_start_at": "18:00", "room": "Sala 1"},
                                        {"actual_start_at": "20:30", "room": "Sala 1"},
                                    ],
                                }
                            ]
                        }
                    ],
                }
            ]
        },
        status=200,
    )
    # Pagina film senza JSON-LD: la descrizione arriva già dall'API.
    responses.add(responses.GET, _detail_url("test-film"), body="<html><body></body></html>", status=200)

    result = UCIConnector().scrape("2026-06-12")

    assert len(result.films) == 1
    assert result.films[0].title == "Test Film"
    assert result.films[0].poster == "https://example.com/poster.jpg"
    assert result.films[0].description == "A test film"
    assert result.films[0].genres == ["Drama"]

    showing = result.films[0].present_in[0]
    assert showing.times == ["18:00", "20:30"]
    assert showing.language == "ITA"
    assert showing.screen == "2D"


@responses.activate
def test_uci_connector_empty_performances():
    responses.add(
        responses.GET,
        _PROGRAMMING_DAY_ONE,
        json={
            "data": [
                {
                    "id": 1,
                    "title": "No Shows Film",
                    "slug": "no-shows",
                    "screens": [{"2D": [{"language": {"name": "ITA"}, "screen": {"name": "2D"}, "performances": []}]}],
                }
            ]
        },
        status=200,
    )
    # La voce API ha performances vuote ma il film resta: la pagina film viene comunque letta.
    responses.add(responses.GET, _detail_url("no-shows"), body="<html><body></body></html>", status=200)

    result = UCIConnector().scrape("2026-06-12")

    assert len(result.films) == 1
    assert result.films[0].present_in[0].times == []


@responses.activate
def test_uci_connector_api_error():
    responses.add(responses.GET, _PROGRAMMING_DAY_ONE, json={"error": "fail"}, status=500)

    result = UCIConnector().scrape("2026-06-12")

    assert len(result.films) == 0
    assert len(result.errors) > 0


@responses.activate
def test_uci_title_drops_c_a_suffix():
    """UCI marca il titolo con «C.A.»: la scheda film non lo porta, lo showing sì."""
    responses.add(responses.GET, _PROGRAMMING_DAY_ONE, json={"data": [_movie("Mustang C.A.", "mustang")]}, status=200)
    responses.add(responses.GET, _detail_url("mustang"), body="<html><body></body></html>", status=200)

    result = UCIConnector().scrape("2026-06-12")

    assert result.films[0].title == "Mustang"
    assert result.films[0].title_normalized == "Mustang"
    # Il grezzo della sala resta solo sullo spettacolo: è la forma che la UI mostra.
    assert result.films[0].present_in[0].display_title == "Mustang C.A."


@responses.activate
def test_uci_description_is_cleaned_before_the_film_is_built():
    description = (
        "<p>CONTENUTO ALTERNATIVO: Trama in due parti.</p>"
        "<p>La seconda parte chiude la storia.</p>"
        "<p>Si ricorda che il film inizia circa 25 minuti prima dell'orario indicato.</p>"
    )
    responses.add(
        responses.GET,
        _PROGRAMMING_DAY_ONE,
        json={"data": [_movie("Mustang", "mustang", description=description)]},
        status=200,
    )
    responses.add(responses.GET, _detail_url("mustang"), body="<html><body></body></html>", status=200)

    result = UCIConnector().scrape("2026-06-12")

    assert result.films[0].description == "Trama in due parti.\n\nLa seconda parte chiude la storia."


@responses.activate
def test_uci_detail_page_fills_duration_and_director_once_per_slug():
    """La pagina film completa i campi vuoti e si scarica una volta sola per slug."""
    responses.add(
        responses.GET,
        _PROGRAMMING_DAY_ONE,
        json={"data": [_movie("Mustang", "mustang")]},
        status=200,
    )
    responses.add(
        responses.GET,
        _PROGRAMMING_DAY_TWO,
        json={"data": [_movie("Mustang", "mustang")]},
        status=200,
    )
    responses.add(responses.GET, _detail_url("mustang"), body=_detail_page(), status=200)

    result = UCIConnector().scrape("2026-06-12", dates=["2026-06-12", "2026-06-13"])

    assert len(result.films) == 1
    film = result.films[0]
    assert film.duration == "109 min"
    assert film.director == "Paolo Sorrentino"
    detail_calls = [call.request.url for call in responses.calls if call.request.url == _detail_url("mustang")]
    assert len(detail_calls) == 1, detail_calls


@responses.activate
def test_uci_detail_page_500_does_not_raise_and_keeps_the_film():
    """Una pagina film rotta è non fatale: il film resta, senza durata né regia."""
    responses.add(responses.GET, _PROGRAMMING_DAY_ONE, json={"data": [_movie("Mustang", "mustang")]}, status=200)
    responses.add(responses.GET, _detail_url("mustang"), body="boom", status=500)

    with mock.patch("scraper.http.time.sleep"):
        result = UCIConnector().scrape("2026-06-12")

    assert len(result.films) == 1
    assert result.films[0].duration is None
    assert result.films[0].director is None

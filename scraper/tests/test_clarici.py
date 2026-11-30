"""Comportamento del connettore Clarici (Politeama e Supercinema da un solo JSON).

La fixture `fixtures/clarici_movies.json` è una risposta reale di
`https://www.cinemaclarici.it/backend/movies.json` registrata una volta sola: le
due sale hanno chiavi e programmazioni distinte. I test coprono il parsing puro
(funzione senza rete), la separazione fra le sale, il filtro per data e la
politica errori (`scrape()` non solleva mai).
"""

from __future__ import annotations

import json
from pathlib import Path

import requests

import scraper.connectors.clarici as clarici_module
from scraper.connectors.clarici import ClariciConnector, parse_clarici_movies

FIXTURES = Path(__file__).resolve().parent / "fixtures"
MOVIES = json.loads((FIXTURES / "clarici_movies.json").read_text(encoding="utf-8"))

# Finestra reale della fixture: 25/11 (mercoledì) → 02/12. Le date del 25
# restano fuori di proposito, per verificare il filtro.
WINDOW = ["2026-11-26", "2026-11-27", "2026-11-28", "2026-11-29", "2026-12-01", "2026-12-02"]
ALL_WEEK = ["2026-11-25", *WINDOW]

POLITEAMA = ("Politeama", "Multisala Politeama Clarici", "multisala-politeama-clarici")
SUPERCINEMA = ("Supercinema", "Multisala Supercinema Clarici", "multisala-supercinema-clarici")


class _FakeResponse:
    """Risposta minima di `retry_request` per il ramo felice."""

    def __init__(self, payload) -> None:
        self._payload = payload

    def json(self):
        return self._payload


def _parse(cinema: tuple[str, str, str], dates: list[str] | None = None):
    key, name, slug = cinema
    return parse_clarici_movies(
        MOVIES,
        cinema_key=key,
        cinema_name=name,
        cinema_slug=slug,
        dates=dates or WINDOW,
    )


def _by_title(films, title: str):
    return next(film for film in films if film.title == title)


def _showing(film, iso_date: str):
    return next(showing for showing in film.present_in if showing.date == iso_date)


def test_reads_only_the_requested_cinema_key():
    politeama = {film.title for film in _parse(POLITEAMA)}
    supercinema = {film.title for film in _parse(SUPERCINEMA)}

    # Le due programmazioni sono disgiunte: nessun film viene fuso fra le sale.
    assert politeama & supercinema == set()
    assert "HEXE - IL REGNO DELLE STREGHE" in politeama
    assert "HEXE - IL REGNO DELLE STREGHE" not in supercinema
    assert "LA NOTTE DELLE FRAGOLE" in supercinema
    assert "LA NOTTE DELLE FRAGOLE" not in politeama


def test_every_showing_carries_the_right_cinema_and_slug():
    films = _parse(SUPERCINEMA)

    assert films
    assert all(showing.cinema == "Multisala Supercinema Clarici" for film in films for showing in film.present_in)
    assert all(showing.cinema_slug == "multisala-supercinema-clarici" for film in films for showing in film.present_in)


def test_parses_real_politeama_dates_and_times_from_fixture():
    hexe = _by_title(_parse(POLITEAMA), "HEXE - IL REGNO DELLE STREGHE")

    by_date = {showing.date: showing.times for showing in hexe.present_in}

    assert by_date["2026-11-26"] == ["16:30", "18:45"]
    assert by_date["2026-11-27"] == ["16:30", "18:45"]
    assert by_date["2026-11-28"] == ["15:00", "17:15", "19:30"]
    assert by_date["2026-12-02"] == ["16:30", "18:45"]


def test_parses_real_supercinema_dates_and_times_from_fixture():
    fragole = _by_title(_parse(SUPERCINEMA), "LA NOTTE DELLE FRAGOLE")

    by_date = {showing.date: showing.times for showing in fragole.present_in}

    assert by_date["2026-11-26"] == ["17:30", "19:30", "21:30"]
    assert by_date["2026-11-28"] == ["15:30", "17:30", "19:30", "21:30"]
    assert by_date["2026-12-02"] == ["17:30", "19:30", "21:30"]


def test_markers_become_session_attributes():
    hexe = _by_title(_parse(POLITEAMA), "HEXE - IL REGNO DELLE STREGHE")

    assert _showing(hexe, "2026-11-26").session_attributes == ["4K"]
    assert _showing(hexe, "2026-11-27").session_attributes == []
    assert _showing(hexe, "2026-12-02").session_attributes == ["4K", "5€"]


def test_keeps_film_metadata_from_the_json():
    hexe = _by_title(_parse(POLITEAMA), "HEXE - IL REGNO DELLE STREGHE")

    assert hexe.title_normalized == "HEXE - IL REGNO DELLE STREGHE"
    assert hexe.duration == "103 min"
    assert hexe.director == "Jason Hand"
    assert "streghe" in (hexe.description or "")
    assert hexe.poster == "https://www.cinemaclarici.it/backend/media/poster-hr-hexeilregnodellestreghe-27a6db20.jpg"
    assert hexe.genres == ["Avventura", "Animazione", "Famiglia", "Fantasy", "Commedia"]


def test_drops_showings_outside_the_requested_window():
    only_thursday = _parse(SUPERCINEMA, dates=["2026-11-26"])

    assert {film.title for film in only_thursday} == {
        "LA NOTTE DELLE FRAGOLE",
        "TI PRESENTO I FOTTER",
        "DIO RIDE",
        "IL RUMORE DELLE COSE NUOVE",
    }
    assert all(showing.date == "2026-11-26" for film in only_thursday for showing in film.present_in)


def test_drops_the_day_before_the_window():
    films = _parse(SUPERCINEMA, dates=["2026-11-26"])

    # SHAUN e WILD HORSE NINE hanno solo il 25/11: fuori finestra, spariti.
    assert "SHAUN, VITA DA PECORA - OPERAZIONE Z.U.C.C.A." not in {film.title for film in films}
    assert all("2026-11-25" != showing.date for film in films for showing in film.present_in)


def test_vo_marker_sets_original_language_and_crosses_the_new_year():
    payload = [
        {
            "title": "PROVA IN VERSIONE ORIGINALE",
            "cinemas": {"Politeama": ["Ven 01/01: 9:05(VO) 22:30(VO)(5€)"]},
        }
    ]

    films = parse_clarici_movies(
        payload,
        cinema_key="Politeama",
        cinema_name="Multisala Politeama Clarici",
        cinema_slug="multisala-politeama-clarici",
        dates=["2026-12-31", "2027-01-01"],
    )

    assert len(films) == 1
    showings = films[0].present_in
    assert {showing.date for showing in showings} == {"2027-01-01"}
    assert all(showing.language == "VERSIONE ORIGINALE" for showing in showings)
    times = sorted(time for showing in showings for time in showing.times)
    assert times == ["09:05", "22:30"]


def test_returns_empty_list_when_the_cinema_has_no_line():
    films = parse_clarici_movies(
        MOVIES,
        cinema_key="Sala Inesistente",
        cinema_name="Sala Inesistente",
        cinema_slug="sala-inesistente",
        dates=ALL_WEEK,
    )

    assert films == []


def test_scrape_reads_the_backend_and_returns_only_its_own_sala(monkeypatch):
    monkeypatch.setattr(clarici_module, "retry_request", lambda *args, **kwargs: _FakeResponse(MOVIES))
    connector = ClariciConnector(*POLITEAMA)

    result = connector.scrape("2026-11-26", dates=WINDOW)

    assert result.errors == []
    assert "HEXE - IL REGNO DELLE STREGHE" in {film.title for film in result.films}
    assert "LA NOTTE DELLE FRAGOLE" not in {film.title for film in result.films}
    assert all(
        showing.cinema_slug == "multisala-politeama-clarici" for film in result.films for showing in film.present_in
    )


def test_records_the_error_without_raising_when_the_backend_is_unreachable(monkeypatch):
    def failing_request(*args, **kwargs):
        raise requests.ConnectionError("backend irraggiungibile")

    monkeypatch.setattr(clarici_module, "retry_request", failing_request)
    connector = ClariciConnector(*SUPERCINEMA)

    result = connector.scrape("2026-11-26", dates=WINDOW)

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].cinema == "Multisala Supercinema Clarici"
    assert result.errors[0].phase == "scrape"
    assert result.errors[0].url == "https://www.cinemaclarici.it/backend/movies.json"


def test_records_a_parse_error_when_the_payload_is_not_a_list(monkeypatch):
    monkeypatch.setattr(clarici_module, "retry_request", lambda *args, **kwargs: _FakeResponse({"errore": True}))
    connector = ClariciConnector(*POLITEAMA)

    result = connector.scrape("2026-11-26", dates=WINDOW)

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].phase == "parse"


def test_exposes_the_configured_cinema_identity():
    connector = ClariciConnector(*SUPERCINEMA)

    assert connector.cinema_name == "Multisala Supercinema Clarici"
    assert connector.cinema_slug == "multisala-supercinema-clarici"


def test_fetch_film_detail_is_not_needed():
    connector = ClariciConnector(*POLITEAMA)

    assert connector.fetch_film_detail("https://www.cinemaclarici.it/film/hexe") is None

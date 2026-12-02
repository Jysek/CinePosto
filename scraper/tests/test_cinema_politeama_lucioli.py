"""Comportamento del connettore Politeama Lucioli sul sito ufficiale.

Le fixture sono la pagina indice e due schede film reali del 2026-12-01. Il
connettore legge l'indice, apre una scheda per film e tiene solo le proiezioni
dentro la finestra richiesta: le date di novembre presenti nelle schede non
devono entrare nel risultato.
"""

from __future__ import annotations

from pathlib import Path
import re
from unittest import mock
from urllib.parse import parse_qs, urlparse

import responses

from scraper.config import LUCIOLI_INDEX_URL, PROJECT_USER_AGENT
from scraper.connectors.cinema_politeama_lucioli import (
    PoliteamaLucioliConnector,
    parse_film_links,
)

FIXTURES = Path(__file__).parent / "fixtures"
INDEX_HTML = (FIXTURES / "lucioli_home.html").read_text(encoding="utf-8")
FJORD_HTML = (FIXTURES / "lucioli_fjord.html").read_text(encoding="utf-8")
BELLISSIMA_HTML = (FIXTURES / "lucioli_bellissima.html").read_text(encoding="utf-8")
EMPTY_DETAIL = '<html><body><h1 class="movie_title">Senza spettacoli</h1></body></html>'
TITLELESS_DETAIL = """
<html><body>
  <div class="turns_container"><div class="turn">GIO 01/12/2026 20:45</div></div>
</body></html>
"""
INDEX_WITH_FOREIGN_LINK = """
<html><body>
  <div class="movie"><a class="movie-title" href="./movie-detail.php?id=1&name=Fjord">Fjord</a></div>
  <div class="movie"><a class="movie-title" href="https://evil.example/movie-detail.php?id=2">Ostile</a></div>
</body></html>
"""

TODAY = "2026-12-01"
DATES = [f"2026-12-{day:02d}" for day in range(1, 9)]

DETAIL_RE = re.compile(r"https://www\.cinemapoliteamaterni\.it/movie-detail\.php\?.*")


def _detail_callback(request):
    """Scheda reale per i due film testati, scheda vuota per gli altri."""
    name = (parse_qs(urlparse(request.url).query).get("name") or [""])[0]
    if name.startswith("Fjord"):
        return 200, {}, FJORD_HTML
    if name.startswith("Bellissima"):
        return 200, {}, BELLISSIMA_HTML
    return 200, {}, EMPTY_DETAIL


def _by_title(films, title):
    return next(film for film in films if film.title == title)


def _times_by_date(film):
    return {showing.date: showing.times for showing in film.present_in}


def _serve_site() -> None:
    responses.add(responses.GET, LUCIOLI_INDEX_URL, body=INDEX_HTML, status=200)
    responses.add_callback(responses.GET, DETAIL_RE, callback=_detail_callback)


@responses.activate
def test_exposes_the_lucioli_identity():
    connector = PoliteamaLucioliConnector()

    assert connector.cinema_name == "Cityplex Politeama Lucioli"
    assert connector.cinema_slug == "politeama-lucioli"


def test_index_lists_films_with_their_detail_urls():
    links = parse_film_links(INDEX_HTML, LUCIOLI_INDEX_URL)

    assert len(links) == 10
    titles = {title for title, _ in links}
    assert "Fjord" in titles
    assert "Bellissima" in titles
    assert all("movie-detail.php?id=" in url for _, url in links)


@responses.activate
def test_parses_detail_pages_and_keeps_only_the_window():
    _serve_site()

    with mock.patch("scraper.connectors.cinema_politeama_lucioli.time.sleep", return_value=None):
        result = PoliteamaLucioliConnector().scrape(TODAY, dates=DATES)

    assert result.errors == []
    assert {film.title for film in result.films} == {"Fjord", "Bellissima"}
    assert _times_by_date(_by_title(result.films, "Fjord")) == {
        "2026-12-01": ["20:45"],
        "2026-12-02": ["20:45"],
    }
    assert _times_by_date(_by_title(result.films, "Bellissima")) == {"2026-12-02": ["20:45"]}


@responses.activate
def test_exposes_the_detail_page_metadata():
    _serve_site()

    with mock.patch("scraper.connectors.cinema_politeama_lucioli.time.sleep", return_value=None):
        result = PoliteamaLucioliConnector().scrape(TODAY, dates=DATES)

    fjord = _by_title(result.films, "Fjord")
    assert fjord.description.startswith("Fjord, il film diretto da Cristian Mungiu")
    assert "apparente armonia si incrina" in fjord.description
    assert fjord.duration == "126 min"
    assert fjord.genres == ["Drammatico"]
    assert (
        fjord.source_poster
        == "https://www.cinemapoliteamaterni.it/img/831021598_1419370559522603_6554660399543461727_n.jfif"
    )


@responses.activate
def test_does_not_publish_the_november_showings_printed_on_the_page():
    _serve_site()

    with mock.patch("scraper.connectors.cinema_politeama_lucioli.time.sleep", return_value=None):
        result = PoliteamaLucioliConnector().scrape(TODAY, dates=DATES)

    fjord = _by_title(result.films, "Fjord")
    assert all(showing.date >= TODAY for showing in fjord.present_in)


@responses.activate
def test_returns_only_the_films_with_showings_on_the_requested_day():
    _serve_site()

    with mock.patch("scraper.connectors.cinema_politeama_lucioli.time.sleep", return_value=None):
        result = PoliteamaLucioliConnector().scrape(TODAY, dates=["2026-12-02"])

    assert {film.title for film in result.films} == {"Fjord", "Bellissima"}


@responses.activate
def test_tags_showings_with_cinema_identity_and_detail_url():
    _serve_site()

    with mock.patch("scraper.connectors.cinema_politeama_lucioli.time.sleep", return_value=None):
        result = PoliteamaLucioliConnector().scrape(TODAY, dates=DATES)

    showing = _by_title(result.films, "Fjord").present_in[0]
    assert showing.cinema == "Cityplex Politeama Lucioli"
    assert showing.cinema_slug == "politeama-lucioli"
    assert "movie-detail.php?id=2907" in showing.source_url


@responses.activate
def test_sends_the_project_user_agent():
    _serve_site()

    with mock.patch("scraper.connectors.cinema_politeama_lucioli.time.sleep", return_value=None):
        PoliteamaLucioliConnector().scrape(TODAY, dates=DATES)

    assert responses.calls[0].request.headers["User-Agent"] == PROJECT_USER_AGENT


@responses.activate
def test_a_broken_detail_page_does_not_hide_the_other_films():
    responses.add(responses.GET, LUCIOLI_INDEX_URL, body=INDEX_HTML, status=200)

    def failing_for_fjord(request):
        name = (parse_qs(urlparse(request.url).query).get("name") or [""])[0]
        if name.startswith("Fjord"):
            return 500, {}, "errore"
        return _detail_callback(request)

    responses.add_callback(responses.GET, DETAIL_RE, callback=failing_for_fjord)

    with (
        mock.patch("scraper.connectors.cinema_politeama_lucioli.time.sleep", return_value=None),
        mock.patch("scraper.http.time.sleep", return_value=None),
    ):
        result = PoliteamaLucioliConnector().scrape(TODAY, dates=DATES)

    assert {film.title for film in result.films} == {"Bellissima"}
    assert len(result.errors) == 1
    assert result.errors[0].phase == "detail"
    assert result.errors[0].cinema == "Cityplex Politeama Lucioli"


@responses.activate
def test_records_the_error_without_raising_when_index_is_unreachable():
    responses.add(responses.GET, LUCIOLI_INDEX_URL, status=503)

    with mock.patch("scraper.http.time.sleep", return_value=None):
        result = PoliteamaLucioliConnector().scrape(TODAY, dates=DATES)

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].phase == "scrape"
    assert result.errors[0].url == LUCIOLI_INDEX_URL


def test_fetch_film_detail_is_not_needed():
    assert PoliteamaLucioliConnector().fetch_film_detail("https://example.test/film") is None


@responses.activate
def test_a_detail_link_on_another_host_is_never_requested():
    responses.add(responses.GET, LUCIOLI_INDEX_URL, body=INDEX_WITH_FOREIGN_LINK, status=200)
    responses.add_callback(responses.GET, DETAIL_RE, callback=_detail_callback)
    # La scheda ostile esiste e sarebbe parsabile: senza il filtro sull'host
    # entrerebbe nei film, quindi il test non passa per caso.
    responses.add(responses.GET, "https://evil.example/movie-detail.php?id=2", body=FJORD_HTML, status=200)

    with mock.patch("scraper.connectors.cinema_politeama_lucioli.time.sleep", return_value=None):
        result = PoliteamaLucioliConnector().scrape(TODAY, dates=DATES)

    hosts = {urlparse(call.request.url).hostname for call in responses.calls}
    assert "evil.example" not in hosts
    assert result.errors == []
    assert "Ostile" not in {film.title for film in result.films}


@responses.activate
def test_keeps_the_index_title_when_the_detail_page_has_none():
    responses.add(responses.GET, LUCIOLI_INDEX_URL, body=INDEX_HTML, status=200)

    def titleless_for_fjord(request):
        name = (parse_qs(urlparse(request.url).query).get("name") or [""])[0]
        if name.startswith("Fjord"):
            return 200, {}, TITLELESS_DETAIL
        return _detail_callback(request)

    responses.add_callback(responses.GET, DETAIL_RE, callback=titleless_for_fjord)

    with mock.patch("scraper.connectors.cinema_politeama_lucioli.time.sleep", return_value=None):
        result = PoliteamaLucioliConnector().scrape(TODAY, dates=DATES)

    assert result.errors == []
    assert _times_by_date(_by_title(result.films, "Fjord")) == {"2026-12-01": ["20:45"]}

"""Comportamento del canarino offline delle fonti.

Copre le 30 voci di `CANARY_SOURCES` e il calcolo del silenzio sugli snapshot
`movies_*.json`. Nessuna rete: ogni conteggio riesegue il parser/estruttore del
connettore sulla fixture committata, con la stessa finestra del test del
connettore. PostModernissimo e UCI restano a solo marcatore (decisione 16).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
import json
import logging
from pathlib import Path

from bs4 import BeautifulSoup

from scraper.config import (
    CINEMA_LOCATIONS,
    LUCIOLI_INDEX_URL,
    MULTISALA_CORSO_BASE_URL,
    SOURCE_CADENCE,
    SOURCE_SILENCE_DAYS,
    THE_SPACE_TERNI_ID,
)
from scraper.connectors import cinemap
from scraper.connectors.cinegatti import CineGattiConnector
from scraper.connectors.cinema_astra_gubbio import _parse_films, _week_dates_from_home
from scraper.connectors.cinema_astra_san_giustino import parse_astra_programmazione
from scraper.connectors.cinema_ed_lewis import parse_ed_lewis_events
from scraper.connectors.cinema_esperia import CinemaEsperiaConnector
from scraper.connectors.cinema_metropolis import CinemaMetropolisConnector
from scraper.connectors.cinema_monicelli import parse_programming as parse_monicelli
from scraper.connectors.cinema_multisala_corso import MultisalaCorsoConnector, parse_film_cards
from scraper.connectors.cinema_nido_dell_aquila import CinemaNidoDellAquilaConnector
from scraper.connectors.cinema_politeama_lucioli import filter_to_dates, parse_detail, parse_film_links
from scraper.connectors.cinema_ridotto_assisi import CinemaRidottoAssisiConnector
from scraper.connectors.cinema_sala_frau import _collect_film_urls, _extract_film
from scraper.connectors.cinema_sala_pegasus import parse_programming as parse_pegasus
from scraper.connectors.clarici import parse_clarici_movies
from scraper.connectors.creaweb import parse_schedule
from scraper.connectors.schema_org import extract_screening_events, filter_films_to_dates
from scraper.connectors.thespace import TheSpaceConnector
from scraper.source_canary import CANARY_SOURCES, SourceCanary, silence_days

FIXTURES = Path(__file__).resolve().parent / "fixtures"

# Finestre usate dai test dei connettori, così i numeri restano gli stessi.
ZENITH_DATES = ["2026-09-26"]
CASTELLO_DATES = ["2026-09-20", "2026-09-21", "2026-09-22", "2026-09-23"]
CONCORDIA_DATES = ["2026-09-20", "2026-09-21", "2026-09-22", "2026-09-23"]
METROPOLIS_DATES = ["2026-09-19", "2026-09-20", "2026-09-23", "2026-09-24"]
CLARICI_WINDOW = ["2026-11-26", "2026-11-27", "2026-11-28", "2026-11-29", "2026-12-01", "2026-12-02"]
ASTRA_GUBBIO_TODAY = "2026-11-24"
ASTRA_GUBBIO_WEEK = [f"2026-11-{day}" for day in range(23, 30)]
CAPORALI_DATES = ["2026-11-30", "2026-12-01"]
FRAU_DATES = ["2026-11-28", "2026-11-29", "2026-11-30"]
PEGASUS_DATES = [f"2026-12-{day:02d}" for day in range(1, 9)]
MONICELLI_DATES = [f"2026-11-{day}" for day in range(30, 31)] + [f"2026-12-{day:02d}" for day in range(1, 8)]
CORSO_DATES = ["2026-11-27", "2026-11-28"]
LUCIOLI_DATES = [f"2026-12-{day:02d}" for day in range(1, 9)]
ASTRA_SAN_GIUSTINO_DATES = [f"2025-12-{day:02d}" for day in range(1, 21)]
ED_LEWIS_DATES = ["2026-11-07", "2026-12-13"]
RIDOTTO_DATES = ["2026-12-02", "2026-12-06", "2027-01-03"]
THE_SPACE_CORCIANO_DATES = ["2026-11-29", "2026-11-30"]
THE_SPACE_TERNI_DATE = "2026-09-19"
DON_BOSCO_DATE = "2026-12-02"
CREAWEB_TODAY = "2026-12-09"


def _read(fixtures: Path, name: str) -> str:
    return (fixtures / name).read_text(encoding="utf-8")


def _fixture(entry: SourceCanary) -> str:
    assert entry.fixture is not None
    return entry.fixture


def _schema_org_count(fixtures: Path, entry: SourceCanary, dates: list[str]) -> int:
    films = extract_screening_events(
        _read(fixtures, _fixture(entry)),
        entry.url,
        cinema=entry.label,
        cinema_slug=entry.slug,
    )
    return len(filter_films_to_dates(films, dates))


def _count_astra_gubbio(fixtures: Path, entry: SourceCanary) -> int:
    soup = BeautifulSoup(_read(fixtures, _fixture(entry)), "lxml")
    week_dates = _week_dates_from_home(soup, ASTRA_GUBBIO_TODAY)
    films = _parse_films(soup, week_dates, entry.label, entry.slug, [])
    return len(filter_films_to_dates(films, ASTRA_GUBBIO_WEEK))


def _count_cinegatti(fixtures: Path, entry: SourceCanary) -> int:
    connector = CineGattiConnector(entry.label, entry.slug, entry.url)
    return len(connector._extract(_read(fixtures, _fixture(entry))))


def _count_clarici(fixtures: Path, entry: SourceCanary, cinema_key: str) -> int:
    movies = json.loads(_read(fixtures, _fixture(entry)))
    films = parse_clarici_movies(
        movies,
        cinema_key=cinema_key,
        cinema_name=entry.label,
        cinema_slug=entry.slug,
        dates=CLARICI_WINDOW,
    )
    return len(films)


def _count_clarici_politeama(fixtures: Path, entry: SourceCanary) -> int:
    return _count_clarici(fixtures, entry, "Politeama")


def _count_clarici_supercinema(fixtures: Path, entry: SourceCanary) -> int:
    return _count_clarici(fixtures, entry, "Supercinema")


def _count_frau(fixtures: Path, entry: SourceCanary) -> int:
    urls = _collect_film_urls(_read(fixtures, _fixture(entry)))
    films = []
    for url in urls:
        if not url.rstrip("/").endswith("/hexe"):
            continue
        film = _extract_film(_read(fixtures, "sala_frau_film.html"), url, FRAU_DATES[-1])
        if film is not None:
            films.append(film)
    return len(filter_films_to_dates(films, FRAU_DATES))


def _count_metropolis(fixtures: Path, entry: SourceCanary) -> int:
    connector = CinemaMetropolisConnector()
    home_html = _read(fixtures, _fixture(entry))
    films = []
    for url in connector._collect_film_urls(home_html):
        if url.endswith("/serpenti/"):
            films.extend(connector._extract(_read(fixtures, "metropolis_film_serpenti.html"), url))
    return len(filter_films_to_dates(films, METROPOLIS_DATES))


def _count_corso(fixtures: Path, entry: SourceCanary) -> int:
    connector = MultisalaCorsoConnector()
    cards = parse_film_cards(_read(fixtures, _fixture(entry)), MULTISALA_CORSO_BASE_URL)
    film_html = _read(fixtures, "multisala_corso_film.html")
    count = 0
    for title, url in cards:
        if "la-notte-delle-fragole" not in url:
            continue
        if connector._film_from_page(film_html, title, url, CORSO_DATES) is not None:
            count += 1
    return count


def _count_lucioli(fixtures: Path, entry: SourceCanary) -> int:
    links = parse_film_links(_read(fixtures, _fixture(entry)), LUCIOLI_INDEX_URL)
    fixture_by_title = {"Fjord": "lucioli_fjord.html", "Bellissima": "lucioli_bellissima.html"}
    count = 0
    for title, url in links:
        fixture_name = next((name for key, name in fixture_by_title.items() if title.startswith(key)), None)
        if fixture_name is None:
            continue
        film = parse_detail(_read(fixtures, fixture_name), url, fallback_title=title)
        if film is None:
            continue
        if filter_to_dates(film, LUCIOLI_DATES) is not None:
            count += 1
    return count


def _count_the_space_corciano(fixtures: Path, entry: SourceCanary) -> int:
    events = json.loads(_read(fixtures, _fixture(entry)))
    return len(cinemap.events_to_films(events, entry.label, entry.slug, THE_SPACE_CORCIANO_DATES))


def _count_the_space_terni(fixtures: Path, entry: SourceCanary) -> int:
    payload = json.loads(_read(fixtures, _fixture(entry)))
    connector = TheSpaceConnector(THE_SPACE_TERNI_ID, entry.label, entry.slug, entry.url)
    films = [connector._parse_api_film(movie, THE_SPACE_TERNI_DATE) for movie in payload.get("result", [])]
    return sum(1 for film in films if film is not None)


def _count_don_bosco(fixtures: Path, entry: SourceCanary) -> int:
    events = cinemap.extract_screening_events(_read(fixtures, _fixture(entry)))
    return len(cinemap.events_to_films(events, entry.label, entry.slug, [DON_BOSCO_DATE]))


def _count_creaweb(fixtures: Path, entry: SourceCanary) -> int:
    """Finestra del connettore: oggi + 7 giorni (dates=None)."""
    return len(
        parse_schedule(
            _read(fixtures, _fixture(entry)),
            cinema_name=entry.label,
            cinema_slug=entry.slug,
            page_url=entry.url,
            today=CREAWEB_TODAY,
            dates=None,
        )
    )


PARSERS: dict[str, Callable[[Path, SourceCanary], int]] = {
    "the-space-corciano": _count_the_space_corciano,
    "the-space-terni": _count_the_space_terni,
    "cinema-zenith": lambda fixtures, entry: _schema_org_count(fixtures, entry, ZENITH_DATES),
    "nuovo-cinema-castello": lambda fixtures, entry: _schema_org_count(fixtures, entry, CASTELLO_DATES),
    "cinema-teatro-concordia": lambda fixtures, entry: _schema_org_count(fixtures, entry, CONCORDIA_DATES),
    "cinema-metropolis": _count_metropolis,
    "cinema-esperia": lambda fixtures, entry: len(CinemaEsperiaConnector()._extract(_read(fixtures, _fixture(entry)))),
    "cinema-nido-dell-aquila": lambda fixtures, entry: len(
        CinemaNidoDellAquilaConnector()._extract(_read(fixtures, _fixture(entry)))
    ),
    "cinema-melies": _count_cinegatti,
    "sant-angelo-cinematografo": _count_cinegatti,
    "multisala-politeama-clarici": _count_clarici_politeama,
    "multisala-supercinema-clarici": _count_clarici_supercinema,
    "cinema-astra-gubbio": _count_astra_gubbio,
    "cinema-caporali": lambda fixtures, entry: _schema_org_count(fixtures, entry, CAPORALI_DATES),
    "cinema-sala-frau": _count_frau,
    "cinema-sala-pegasus": lambda fixtures, entry: len(parse_pegasus(_read(fixtures, _fixture(entry)), PEGASUS_DATES)),
    "cinema-monicelli": lambda fixtures, entry: len(parse_monicelli(_read(fixtures, _fixture(entry)), MONICELLI_DATES)),
    "cinema-don-bosco": _count_don_bosco,
    "multisala-corso": _count_corso,
    "politeama-lucioli": _count_lucioli,
    "nuovo-cinema-carpine": _count_cinegatti,
    "cinema-teatro-astra-san-giustino": lambda fixtures, entry: len(
        parse_astra_programmazione(_read(fixtures, _fixture(entry)), ASTRA_SAN_GIUSTINO_DATES)
    ),
    "cinema-ed-lewis": lambda fixtures, entry: len(
        parse_ed_lewis_events(_read(fixtures, _fixture(entry)), ED_LEWIS_DATES)
    ),
    "cinema-ridotto-assisi": lambda fixtures, entry: len(
        filter_films_to_dates(CinemaRidottoAssisiConnector()._extract(_read(fixtures, _fixture(entry))), RIDOTTO_DATES)
    ),
    "cinema-moretto-brescia": _count_creaweb,
    "multisala-oz-brescia": _count_creaweb,
    "notorious-cinemas-cagliari-cagliari": _count_creaweb,
    "notorious-cinemas-rovigo-rovigo": _count_creaweb,
}


def _write_snapshot(history_dir: Path, snapshot_date: str, showings: list[tuple[str, str]]) -> Path:
    """Scrive uno snapshot con uno spettacolo per ogni coppia (slug, data)."""
    payload = {
        "generated_at": f"{snapshot_date}T09:00:00+01:00",
        "city": "Perugia",
        "films": [
            {
                "title": "Film di prova",
                "present_in": [
                    {"cinema": "Sala", "cinema_slug": slug, "date": day, "times": ["21:00"]} for slug, day in showings
                ],
            }
        ],
        "errors": [],
    }
    path = history_dir / f"movies_{snapshot_date}.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_returns_zero_when_the_cinema_has_a_showing_today(tmp_path):
    # Arrange: history ampia (copre la soglia) e uno showing di oggi.
    _write_snapshot(tmp_path, "2026-11-01", [])
    _write_snapshot(tmp_path, "2026-12-20", [("cinema-melies", "2026-12-20")])

    # Act
    result = silence_days("cinema-melies", date(2026, 12, 20), tmp_path)

    # Assert
    assert result == 0


def test_returns_the_days_since_the_last_showing(tmp_path):
    # Arrange: l'ultimo spettacolo è 9 giorni prima di oggi.
    _write_snapshot(tmp_path, "2026-11-01", [])
    _write_snapshot(tmp_path, "2026-12-11", [("cinema-melies", "2026-12-11")])

    # Act
    result = silence_days("cinema-melies", date(2026, 12, 20), tmp_path)

    # Assert
    assert result == 9


def test_returns_none_when_the_history_is_shorter_than_the_silence_threshold(tmp_path):
    # Arrange: un solo snapshot recente, meno di SOURCE_SILENCE_DAYS di copertura.
    _write_snapshot(tmp_path, "2026-12-18", [("cinema-melies", "2026-12-18")])

    # Act
    result = silence_days("cinema-melies", date(2026, 12, 20), tmp_path)

    # Assert: il silenzio non è giudicabile su una finestra così corta.
    assert SOURCE_SILENCE_DAYS > 2
    assert result is None


def test_skips_a_malformed_snapshot_without_raising(tmp_path, caplog):
    # Arrange: uno snapshot valido e uno con JSON rotto.
    _write_snapshot(tmp_path, "2026-11-01", [("cinema-melies", "2026-11-01")])
    (tmp_path / "movies_2026-12-19.json").write_text("{ non è JSON", encoding="utf-8")

    # Act
    with caplog.at_level(logging.WARNING, logger="scraper.source_canary"):
        result = silence_days("cinema-melies", date(2026, 12, 20), tmp_path)

    # Assert: lo snapshot rotto non blocca il calcolo e finisce nel log.
    assert result == 49
    assert "movies_2026-12-19.json" in caplog.text


def test_declares_one_entry_for_every_cinema_location():
    slugs = [entry.slug for entry in CANARY_SOURCES]

    assert len(slugs) == 30
    assert len(set(slugs)) == 30
    assert set(slugs) == set(CINEMA_LOCATIONS)


def test_every_entry_has_a_marker_and_the_configured_cadence():
    for entry in CANARY_SOURCES:
        assert entry.url.startswith("https://")
        assert entry.label.strip()
        assert entry.marker.strip()
        assert entry.cadence == SOURCE_CADENCE[entry.slug]


def test_every_source_with_a_fixture_has_a_reusable_parser():
    with_fixture = {entry.slug for entry in CANARY_SOURCES if entry.fixture is not None}

    assert set(PARSERS) == with_fixture


def test_fixture_marker_and_expected_count_for_each_source_with_a_fixture():
    for entry in CANARY_SOURCES:
        if entry.fixture is None:
            continue
        fixture_path = FIXTURES / entry.fixture
        assert fixture_path.is_file(), entry.slug
        assert entry.marker in fixture_path.read_text(encoding="utf-8"), entry.slug
        assert PARSERS[entry.slug](FIXTURES, entry) == entry.expected_films, entry.slug


def test_postmodernissimo_and_uci_stay_marker_only():
    by_slug = {entry.slug: entry for entry in CANARY_SOURCES}

    for slug in ("postmodernissimo", "uci-perugia"):
        entry = by_slug[slug]
        assert entry.fixture is None
        assert entry.expected_films is None
        assert entry.marker.strip()

    # Decisione 16: 28 sale con conteggio, 2 coperte solo dalla struttura.
    assert sum(1 for entry in CANARY_SOURCES if entry.fixture is not None) == 28
    assert sum(1 for entry in CANARY_SOURCES if entry.expected_films is not None) == 28

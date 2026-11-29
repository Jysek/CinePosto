"""Esito della run: quanti film attivi produce e con quale codice esce il processo.

Una run con zero film attivi è inutilizzabile: se uscisse 0, il job di
produzione lancerebbe il seed sopra un palinsesto vuoto. Gli errori di una
singola fonte restano invece non fatali.
"""

from __future__ import annotations

from datetime import date

import pytest

import scraper.main as main_module
from scraper.models import Film, ScrapeResult, Showing

CONNECTOR_CLASSES = (
    "PostModernissimoConnector",
    "TheSpaceConnector",
    "UCIConnector",
    "CinemaZenithConnector",
    "NuovoCinemaCastelloConnector",
    "CinemaTeatroConcordiaConnector",
    "CinemaMetropolisConnector",
)


def _film(title: str, status: str = "in_programmazione") -> Film:
    return Film(
        title=title,
        title_normalized=title.lower(),
        status=status,
        present_in=[Showing(cinema="Sala Test", cinema_slug="sala-test", date="2026-11-29", times=["20:00"])],
    )


@pytest.fixture
def stubbed_run(monkeypatch):
    """Sostituisce connettori e scritture: la run non tocca né la rete né il disco."""

    def _install(scraped: list[Film], merged: list[Film]) -> None:
        class FakeConnector:
            def __init__(self, *args, **kwargs):
                self.cinema_name = "Sala Test"
                self.cinema_slug = "sala-test"

            def scrape(self, today, dates=None):
                return ScrapeResult(films=list(scraped), errors=[])

        for name in CONNECTOR_CLASSES:
            monkeypatch.setattr(main_module, name, FakeConnector)
        monkeypatch.setattr(main_module, "today_local", lambda: date(2026, 11, 29))
        monkeypatch.setattr(main_module, "get_week_dates", lambda: ["2026-11-29"] * 7)
        monkeypatch.setattr(main_module, "load_previous_movies", lambda: [])
        monkeypatch.setattr(main_module, "merge_films", lambda new, previous, today: list(merged))
        monkeypatch.setattr(main_module, "enrich_film", lambda film: film)
        monkeypatch.setattr(main_module, "_save_cache", lambda slug, films: None)
        monkeypatch.setattr(main_module, "setup_logging", lambda: None)
        monkeypatch.setattr(main_module, "_write_atomic", lambda path, data: None)
        monkeypatch.setattr(main_module, "save_snapshot", lambda today: None)
        monkeypatch.setattr(main_module, "write_errors", lambda errors, today: None)

    return _install


def test_run_scraper_returns_the_number_of_active_films(stubbed_run):
    stubbed_run([_film("Film A"), _film("Film B")], [_film("Film A"), _film("Film B")])

    assert main_module.run_scraper() == 2


def test_run_scraper_does_not_count_removed_films(stubbed_run):
    merged = [_film("Film A"), _film("Film B", status="rimosso")]
    stubbed_run([_film("Film A"), _film("Film B")], merged)

    assert main_module.run_scraper() == 1


def test_run_exit_code_fails_when_no_film_is_active():
    assert main_module.run_exit_code(0) == 1


def test_run_exit_code_succeeds_when_at_least_one_film_is_active():
    assert main_module.run_exit_code(3) == 0


def test_main_exits_with_failure_when_the_run_produces_no_active_film(stubbed_run):
    stubbed_run([], [])

    assert main_module.main(["--once"]) == 1


def test_main_exits_zero_when_the_run_produces_active_films(stubbed_run):
    stubbed_run([_film("Film A")], [_film("Film A")])

    assert main_module.main(["--once"]) == 0

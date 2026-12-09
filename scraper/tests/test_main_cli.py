"""CLI dello scraper: elenco delle sale, filtri e validazione del budget, senza rete."""

from __future__ import annotations

import pytest

import scraper.main as main_module
from scraper.main import ScrapeSummary


def test_list_prints_the_thirty_covered_cinemas_without_running_the_scraper(capsys):
    # --list non deve toccare la rete né lo stato della run: i costruttori dei
    # connettori bastano a sapere quali sale sono coperte.
    exit_code = main_module.main(["--list"])

    lines = capsys.readouterr().out.strip().splitlines()
    assert exit_code == 0
    assert len(lines) == 30
    assert any(line.startswith("postmodernissimo") for line in lines)
    assert any("The Space Cinema Corciano" in line for line in lines)
    assert any(line.startswith("cinema-moretto-brescia") for line in lines)


def test_list_respects_the_region_filter(capsys):
    exit_code = main_module.main(["--list", "--only-region", "Lombardia"])

    lines = capsys.readouterr().out.strip().splitlines()
    assert exit_code == 0
    assert len(lines) == 2
    assert {line.split()[0] for line in lines} == {"cinema-moretto-brescia", "multisala-oz-brescia"}


def test_list_respects_the_chain_filter(capsys):
    exit_code = main_module.main(["--list", "--only-chain", "The Space Cinema"])

    lines = capsys.readouterr().out.strip().splitlines()
    assert exit_code == 0
    assert len(lines) == 2
    assert {line.split()[0] for line in lines} == {"the-space-corciano", "the-space-terni"}


def test_main_passes_region_and_chain_filters_to_the_registry(monkeypatch):
    captured: dict = {}

    def fake_connectors_for(region=None, chain=None):
        captured["region"] = region
        captured["chain"] = chain
        return [object()]

    def fake_run_scraper(connectors, budget_seconds=None, partial=False):
        captured["partial"] = partial
        return ScrapeSummary(active_films=1, fresh_sources=1, partial=partial)

    monkeypatch.setattr(main_module, "connectors_for", fake_connectors_for)
    monkeypatch.setattr(main_module, "run_scraper", fake_run_scraper)

    exit_code = main_module.main(["--once", "--only-region", "Umbria", "--only-chain", "UCI"])

    # Una run filtrata è partial: produce i JSON in .run/partial e non è mai
    # una run completa, quindi esce 1 anche se ha raccolto film.
    assert exit_code == 1
    assert captured == {"region": "Umbria", "chain": "UCI", "partial": True}


def test_main_exits_one_and_creates_nothing_when_the_selection_is_empty(monkeypatch, tmp_path):
    # D4: nessuna sala selezionata -> exit 1 prima di run_scraper, quindi
    # nessun JSON di output e nessuno stato di run.
    monkeypatch.setattr(main_module, "RUN_DIR", tmp_path / ".run")
    monkeypatch.setattr(main_module, "MOVIES_JSON", tmp_path / "movies.json")
    monkeypatch.setattr(main_module, "FILMS_JSON", tmp_path / "films.json")
    monkeypatch.setattr(main_module, "SHOWINGS_JSON", tmp_path / "showings.json")
    monkeypatch.setattr(main_module, "CINEMAS_JSON", tmp_path / "cinemas.json")
    monkeypatch.setattr(main_module, "connectors_for", lambda region=None, chain=None: [])

    def fail_if_called(*args, **kwargs):
        raise AssertionError("run_scraper non deve partire con una selezione vuota")

    monkeypatch.setattr(main_module, "run_scraper", fail_if_called)

    exit_code = main_module.main(["--once", "--only-chain", "Catena Inesistente"])

    assert exit_code == 1
    assert not (tmp_path / ".run").exists()
    assert list(tmp_path.rglob("*.json")) == []


@pytest.mark.parametrize("value", ["0", "-1", "-0.5"])
def test_budget_seconds_must_be_positive(value):
    with pytest.raises(SystemExit) as excinfo:
        main_module.main(["--once", "--budget-seconds", value])

    assert excinfo.value.code == 2

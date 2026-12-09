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
        return []

    monkeypatch.setattr(main_module, "connectors_for", fake_connectors_for)
    monkeypatch.setattr(
        main_module,
        "run_scraper",
        lambda connectors, budget_seconds=None: ScrapeSummary(active_films=1, fresh_sources=1),
    )

    exit_code = main_module.main(["--once", "--only-region", "Umbria", "--only-chain", "UCI"])

    assert exit_code == 0
    assert captured == {"region": "Umbria", "chain": "UCI"}


@pytest.mark.parametrize("value", ["0", "-1", "-0.5"])
def test_budget_seconds_must_be_positive(value):
    with pytest.raises(SystemExit) as excinfo:
        main_module.main(["--once", "--budget-seconds", value])

    assert excinfo.value.code == 2

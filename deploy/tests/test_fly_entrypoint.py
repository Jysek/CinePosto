"""Test del job notturno di produzione: un retry, e seed solo dopo uno scrape riuscito.

Il modulo vive come file singolo nel container (`/app/fly_entrypoint.py`), fuori da
ogni package: qui si carica allo stesso modo, senza toccare `sys.path`.
"""

from __future__ import annotations

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace

ENTRYPOINT = Path(__file__).resolve().parents[1] / "fly_entrypoint.py"


def _load_entrypoint():
    spec = spec_from_file_location("fly_entrypoint", ENTRYPOINT)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


job = _load_entrypoint()
SCRAPE = "scraper.main"
SEED = "app.seed_from_json"


def _script(cmd: list[str]) -> str:
    """Nome del modulo invocato: cmd e' [python, '-m', '<modulo>', ...]."""
    return cmd[2]


def test_run_returns_the_exit_code_of_the_subprocess(monkeypatch):
    monkeypatch.setattr(job.subprocess, "run", lambda cmd, check=False: SimpleNamespace(returncode=1))

    assert job.run(["comando-che-fallisce"]) == 1


def test_scrape_and_seed_seeds_when_the_first_scrape_succeeds():
    calls: list[str] = []
    sleeps: list[float] = []

    def run_cmd(cmd: list[str]) -> int:
        calls.append(_script(cmd))
        return 0

    assert job.scrape_and_seed(run_cmd=run_cmd, sleep_fn=sleeps.append) is True
    assert calls == [SCRAPE, SEED]
    assert sleeps == []


def test_scrape_and_seed_retries_once_then_seeds(capsys):
    calls: list[str] = []
    sleeps: list[float] = []
    scrape_codes = [1, 0]

    def run_cmd(cmd: list[str]) -> int:
        script = _script(cmd)
        calls.append(script)
        if script == SCRAPE:
            return scrape_codes.pop(0)
        return 0

    assert job.scrape_and_seed(run_cmd=run_cmd, sleep_fn=sleeps.append) is True
    assert calls == [SCRAPE, SCRAPE, SEED]
    assert sleeps == [600]
    assert "[job] scrape fallito (exit 1): nuovo tentativo tra 10 minuti" in capsys.readouterr().out


def test_scrape_and_seed_never_seeds_after_two_failed_scrapes(capsys):
    calls: list[str] = []
    sleeps: list[float] = []

    def run_cmd(cmd: list[str]) -> int:
        calls.append(_script(cmd))
        return 1

    assert job.scrape_and_seed(run_cmd=run_cmd, sleep_fn=sleeps.append) is False
    assert calls == [SCRAPE, SCRAPE]
    assert sleeps == [600]
    assert "niente seed" in capsys.readouterr().out


def test_scrape_and_seed_reports_a_failed_seed(capsys):
    calls: list[str] = []

    def run_cmd(cmd: list[str]) -> int:
        script = _script(cmd)
        calls.append(script)
        return 0 if script == SCRAPE else 1

    assert job.scrape_and_seed(run_cmd=run_cmd, sleep_fn=lambda seconds: None) is False
    assert calls == [SCRAPE, SEED]
    assert "seed fallito (exit 1)" in capsys.readouterr().out

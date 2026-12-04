"""Test del job notturno di produzione: un retry, e seed solo dopo uno scrape riuscito.

Il modulo vive come file singolo nel container (`/app/fly_entrypoint.py`), fuori da
ogni package: qui si carica allo stesso modo, senza toccare `sys.path`.
"""

from __future__ import annotations

import ast
from datetime import datetime
from importlib.util import module_from_spec, spec_from_file_location
import inspect
from pathlib import Path
import threading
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


def test_scheduler_thread_is_alive_when_the_server_starts(monkeypatch):
    """Il job deve esistere gia' quando parte il server: niente exec che uccide i thread."""
    stop = threading.Event()
    monkeypatch.setattr(job, "scrape_loop", stop.wait)
    seen: list[str] = []

    def fake_server() -> None:
        seen.extend(thread.name for thread in threading.enumerate())

    try:
        job.main(server_run=fake_server)
    finally:
        stop.set()

    assert "scrape-scheduler" in seen


def test_module_does_not_call_exec():
    """Nessuna funzione del modulo può sostituire il processo: la docstring può nominarlo."""
    tree = ast.parse(inspect.getsource(job))
    exec_calls = [
        node.func.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "os"
        and node.func.attr.startswith("exec")
    ]
    assert exec_calls == []


def test_daily_job_starts_at_0900_europe_rome(monkeypatch):
    """Le sale pubblicano in mattinata: la run unica parte alle 09:00, non alle 03:00."""
    assert (job.SCRAPE_HOUR, job.SCRAPE_MINUTE) == (9, 0)

    class FakeDatetime(datetime):
        @classmethod
        def now(cls):
            return cls(2026, 12, 4, 8, 0, 0)

    monkeypatch.setattr(job, "datetime", FakeDatetime)
    assert job.seconds_until_next_run(job.SCRAPE_HOUR, job.SCRAPE_MINUTE) == 3600

"""Stato e checkpoint di una run: file runtime sotto RUN_DIR, nessuna rete.

Questi test parlano direttamente con `run_state`, passando `run_dir=tmp_path`:
il modulo non deve mai toccare il `RUN_DIR` di config.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date
import json
from types import SimpleNamespace

from scraper.models import CinemaError, Film, Showing, film_to_dict
from scraper.run_state import (
    error_from_dict,
    film_from_dict,
    load_checkpoint,
    prepare_run,
    write_checkpoint,
    write_state,
)

TODAY = date(2026, 12, 9)
YESTERDAY = date(2026, 12, 8)


def _connector(slug: str = "sala-a", name: str = "Sala A") -> SimpleNamespace:
    """Il minimo che `write_checkpoint` legge da un connettore."""
    return SimpleNamespace(cinema_slug=slug, cinema_name=name)


def _film(title: str = "Zeta") -> Film:
    return Film(
        title=title,
        title_normalized=title.lower(),
        present_in=[Showing(cinema="Sala A", cinema_slug="sala-a", date=TODAY.isoformat(), times=["20:00"])],
        poster="https://example.test/poster.jpg",
        genres=["drammatico"],
        director="Regista",
        year=2026,
        wikidata_id="Q1",
    )


def _error() -> CinemaError:
    return CinemaError(
        cinema="Sala A",
        timestamp="2026-12-09T09:00:00",
        exception="RuntimeError",
        phase="scrape",
        url="https://example.test",
        detail="rete giù",
    )


def _read_state(run_dir) -> dict:
    return json.loads((run_dir / "state.json").read_text(encoding="utf-8"))


def test_write_checkpoint_then_load_keeps_films_and_errors(tmp_path):
    error = _error()

    write_checkpoint(_connector(), TODAY.isoformat(), [_film()], [error], fresh=True, failed=False, run_dir=tmp_path)

    assert (tmp_path / "results" / "sala-a.json").exists()
    checkpoint = load_checkpoint("sala-a", TODAY.isoformat(), run_dir=tmp_path)
    assert checkpoint is not None
    assert checkpoint.slug == "sala-a"
    assert checkpoint.name == "Sala A"
    assert checkpoint.date == TODAY.isoformat()
    assert checkpoint.fresh is True
    assert checkpoint.failed is False
    assert [film.title for film in checkpoint.films] == ["Zeta"]
    assert checkpoint.films[0].present_in[0].times == ["20:00"]
    assert checkpoint.films[0].wikidata_id == "Q1"
    assert [e.to_dict() for e in checkpoint.errors] == [error.to_dict()]


def test_load_checkpoint_returns_none_when_the_date_is_different(tmp_path):
    write_checkpoint(_connector(), TODAY.isoformat(), [_film()], [], fresh=True, failed=False, run_dir=tmp_path)

    assert load_checkpoint("sala-a", YESTERDAY.isoformat(), run_dir=tmp_path) is None


def test_load_checkpoint_returns_none_when_missing_corrupt_or_not_an_object(tmp_path):
    assert load_checkpoint("assente", TODAY.isoformat(), run_dir=tmp_path) is None

    results = tmp_path / "results"
    results.mkdir()
    (results / "illeggibile.json").write_text("{non è json", encoding="utf-8")
    (results / "non-oggetto.json").write_text("[]", encoding="utf-8")
    (results / "senza-data.json").write_text(json.dumps({"slug": "x"}), encoding="utf-8")

    assert load_checkpoint("illeggibile", TODAY.isoformat(), run_dir=tmp_path) is None
    assert load_checkpoint("non-oggetto", TODAY.isoformat(), run_dir=tmp_path) is None
    assert load_checkpoint("senza-data", TODAY.isoformat(), run_dir=tmp_path) is None


def test_prepare_run_on_a_new_directory_starts_from_zero(tmp_path):
    completed, loaded, started_at = prepare_run(TODAY.isoformat(), ["sala-a", "sala-b"], run_dir=tmp_path)

    assert completed == []
    assert loaded == {}
    assert started_at
    state = _read_state(tmp_path)
    assert state["date"] == TODAY.isoformat()
    assert state["complete"] is False
    assert state["reason"] is None
    assert state["started_at"] == started_at
    assert state["updated_at"]
    assert state["completed"] == []
    assert state["pending"] == ["sala-a", "sala-b"]


def test_prepare_run_resumes_the_checkpoints_of_today(tmp_path):
    write_checkpoint(_connector(), TODAY.isoformat(), [_film()], [], fresh=True, failed=False, run_dir=tmp_path)
    write_state(
        today=TODAY.isoformat(),
        complete=False,
        reason="budget",
        started_at="2026-12-09T09:00:00",
        completed=["sala-a", "sala-senza-checkpoint"],
        pending=["sala-b"],
        run_dir=tmp_path,
    )

    completed, loaded, started_at = prepare_run(
        TODAY.isoformat(), ["sala-a", "sala-b", "sala-senza-checkpoint"], run_dir=tmp_path
    )

    assert completed == ["sala-a"]
    assert list(loaded) == ["sala-a"]
    assert loaded["sala-a"].fresh is True
    assert started_at == "2026-12-09T09:00:00"
    state = _read_state(tmp_path)
    assert state["completed"] == ["sala-a"]
    assert state["pending"] == ["sala-b", "sala-senza-checkpoint"]
    assert state["reason"] is None


def test_prepare_run_ignores_checkpoints_from_yesterday(tmp_path):
    write_checkpoint(_connector(), YESTERDAY.isoformat(), [_film()], [], fresh=True, failed=False, run_dir=tmp_path)
    write_state(
        today=YESTERDAY.isoformat(),
        complete=False,
        reason="budget",
        started_at="2026-12-08T09:00:00",
        completed=["sala-a"],
        pending=[],
        run_dir=tmp_path,
    )

    completed, loaded, _ = prepare_run(TODAY.isoformat(), ["sala-a"], run_dir=tmp_path)

    assert completed == []
    assert loaded == {}
    # La run nuova cancella i risultati di ieri: non restano checkpoint riusabili.
    assert not (tmp_path / "results" / "sala-a.json").exists()
    state = _read_state(tmp_path)
    assert state["date"] == TODAY.isoformat()
    assert state["pending"] == ["sala-a"]


def test_prepare_run_starts_from_zero_when_the_state_is_complete(tmp_path):
    write_checkpoint(_connector(), TODAY.isoformat(), [_film()], [], fresh=True, failed=False, run_dir=tmp_path)
    write_state(
        today=TODAY.isoformat(),
        complete=True,
        reason=None,
        started_at="2026-12-09T09:00:00",
        completed=["sala-a"],
        pending=[],
        run_dir=tmp_path,
    )

    completed, loaded, _ = prepare_run(TODAY.isoformat(), ["sala-a"], run_dir=tmp_path)

    assert completed == []
    assert loaded == {}
    assert not (tmp_path / "results").exists()


def test_film_from_dict_does_not_mutate_the_input():
    data = film_to_dict(_film())
    before = deepcopy(data)

    film = film_from_dict(data)

    assert data == before
    assert film.title == "Zeta"
    assert film.present_in[0].times == ["20:00"]


def test_error_from_dict_does_not_mutate_the_input():
    data = _error().to_dict()
    before = deepcopy(data)

    error = error_from_dict(data)

    assert data == before
    assert error.to_dict() == before

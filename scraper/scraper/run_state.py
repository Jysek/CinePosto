"""Stato e checkpoint di una run dello scraper: file runtime sotto RUN_DIR.

Una run interrotta non deve perdere le sale già fatte: qui vivono lo stato della
run (`state.json`) e il risultato definitivo per sala (`results/<slug>.json`),
con scrittura atomica. Le funzioni pubbliche accettano `run_dir` per i test e per
non dipendere dal `RUN_DIR` di config; l'orchestrazione passa sempre il proprio.
"""

from __future__ import annotations

from datetime import datetime
import json
import logging
import os
from pathlib import Path
import shutil
from typing import NamedTuple

from scraper.config import RUN_DIR
from scraper.models import CinemaError, Film, Showing, film_to_dict

# Stesso logger della run: spostare il codice non cambia canale né formato dei log.
logger = logging.getLogger("cinema_scraper")


def write_atomic(path, data: dict) -> None:
    """Write *data* as JSON to *path* using an atomic tmp-then-replace pattern."""
    tmp_path = str(path) + ".tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, str(path))
        logger.info("Wrote %s", path)
    except Exception as exc:
        logger.error("Failed to write %s: %s", path, exc, exc_info=True)


def _resolve_run_dir(run_dir: Path | None) -> Path:
    """La directory iniettata (test) o quella di config; `Path("")` è falsy, quindi niente `or`."""
    return RUN_DIR if run_dir is None else run_dir


def film_from_dict(d: dict) -> Film:
    """Ricostruisce un Film da `film_to_dict` (cache dell'ultima run buona o checkpoint).

    Funzione pura usata da cache e checkpoint; `history` non viene ricostruita
    perché la storia la ricava `merge_films` da movies.json.
    """
    showings = [
        Showing(
            cinema=s.get("cinema", ""),
            cinema_slug=s.get("cinema_slug", ""),
            date=s.get("date", ""),
            times=s.get("times", []),
            screen=s.get("screen"),
            source_url=s.get("source_url"),
            language=s.get("language"),
            session_attributes=s.get("session_attributes", []),
            display_title=s.get("display_title"),
        )
        for s in d.get("present_in", [])
    ]
    return Film(
        title=d.get("title", ""),
        title_normalized=d.get("title_normalized", ""),
        present_in=showings,
        poster=d.get("poster"),
        description=d.get("description"),
        genres=d.get("genres", []),
        status=d.get("status", "in_programmazione"),
        director=d.get("director"),
        duration=d.get("duration"),
        source_poster=d.get("source_poster") or d.get("poster"),
        original_title=d.get("original_title") or d.get("originalTitle"),
        year=d.get("year"),
        wikidata_id=d.get("wikidata_id"),
    )


def error_from_dict(d: dict) -> CinemaError:
    """Ricostruisce un CinemaError serializzato in un checkpoint di sala."""
    return CinemaError(
        cinema=d.get("cinema", ""),
        timestamp=d.get("timestamp", ""),
        exception=d.get("exception", ""),
        phase=d.get("phase", ""),
        url=d.get("url"),
        detail=d.get("detail"),
    )


def _read_json(path: Path):
    """Legge un JSON; None se il file manca o è illeggibile (i checkpoint sono best-effort)."""
    if not path.exists():
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError) as exc:
        logger.warning("Unreadable JSON %s: %s", path, exc)
        return None


class Checkpoint(NamedTuple):
    """Esito definitivo di una sala, riletto da RUN_DIR dopo una run interrotta."""

    slug: str
    name: str
    date: str
    fresh: bool
    failed: bool
    films: list[Film]
    errors: list[CinemaError]


def write_checkpoint(
    connector,
    today: str,
    films: list[Film],
    errors: list[CinemaError],
    *,
    fresh: bool,
    failed: bool,
    run_dir: Path | None = None,
) -> None:
    """Scrive il risultato definitivo della sala in RUN_DIR/results/<slug>.json.

    Stesso pattern atomico dei JSON finali: una run interrotta non perde le sale
    già fatte; un errore di scrittura è rumoroso ma non ferma la run.
    """
    try:
        results_dir = _resolve_run_dir(run_dir) / "results"
        results_dir.mkdir(parents=True, exist_ok=True)
        write_atomic(
            results_dir / f"{connector.cinema_slug}.json",
            {
                "slug": connector.cinema_slug,
                "name": connector.cinema_name,
                "date": today,
                "fresh": fresh,
                "failed": failed,
                "films": [film_to_dict(f) for f in films],
                "errors": [e.to_dict() for e in errors],
            },
        )
    except Exception as exc:
        logger.error("Checkpoint write failed for %s: %s", connector.cinema_slug, exc)


def write_state(
    *,
    today: str,
    complete: bool,
    reason: str | None,
    started_at: str,
    completed: list[str],
    pending: list[str],
    run_dir: Path | None = None,
) -> None:
    """Aggiorna RUN_DIR/state.json: fotografia della run in corso, per la ripresa."""
    try:
        state_file = _resolve_run_dir(run_dir) / "state.json"
        state_file.parent.mkdir(parents=True, exist_ok=True)
        write_atomic(
            state_file,
            {
                "date": today,
                "complete": complete,
                "reason": reason,
                "started_at": started_at,
                "updated_at": datetime.now().isoformat(),
                "completed": list(completed),
                "pending": list(pending),
            },
        )
    except Exception as exc:
        logger.error("Run state write failed (%s): %s", state_file, exc)


def load_checkpoint(slug: str, today: str, run_dir: Path | None = None) -> Checkpoint | None:
    """Legge il checkpoint di una sala; None se manca, è corrotto o non è di oggi."""
    data = _read_json(_resolve_run_dir(run_dir) / "results" / f"{slug}.json")
    if not isinstance(data, dict) or data.get("date") != today:
        return None
    try:
        return Checkpoint(
            slug=slug,
            name=str(data.get("name", "")),
            date=today,
            fresh=bool(data.get("fresh")),
            failed=bool(data.get("failed")),
            films=[film_from_dict(d) for d in data.get("films") or []],
            errors=[error_from_dict(d) for d in data.get("errors") or []],
        )
    except (AttributeError, TypeError, ValueError) as exc:
        logger.warning("Checkpoint illeggibile per %s: %s", slug, exc)
        return None


def prepare_run(
    today: str, slugs: list[str], run_dir: Path | None = None
) -> tuple[list[str], dict[str, Checkpoint], str]:
    """Prepara RUN_DIR: nuova run o ripresa di quella interrotta di oggi.

    Ripresa solo con stato di OGGI e `complete == false`, dai checkpoint delle
    sale già fatte (non da una cache di ieri); in ogni altro caso si cancella
    `results/` e si riparte da zero.
    """
    directory = _resolve_run_dir(run_dir)
    state = _read_json(directory / "state.json")
    resumable = isinstance(state, dict) and state.get("date") == today and state.get("complete") is False
    if not resumable:
        shutil.rmtree(directory / "results", ignore_errors=True)
        state = {}

    started_at = state.get("started_at") or datetime.now().isoformat()
    already_done = set(state.get("completed") or [])
    loaded: dict[str, Checkpoint] = {}
    for slug in slugs:
        if slug in already_done:
            checkpoint = load_checkpoint(slug, today, run_dir=directory)
            if checkpoint is not None:
                loaded[slug] = checkpoint
    completed = [slug for slug in slugs if slug in loaded]
    pending = [slug for slug in slugs if slug not in loaded]
    write_state(
        today=today,
        complete=False,
        reason=None,
        started_at=started_at,
        completed=completed,
        pending=pending,
        run_dir=directory,
    )
    if resumable:
        logger.info("Ripresa della run interrotta: %d sale già fatte, %d da fare", len(completed), len(pending))
    return completed, loaded, started_at

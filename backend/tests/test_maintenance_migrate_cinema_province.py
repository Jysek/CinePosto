"""Test della migrazione minima `province` su `cinemas` (ALTER TABLE idempotente).

Il DB contiene storico che va conservato: la migrazione aggiunge la colonna e
basta, non ricrea le tabelle. Questi test sono la prova che non si perde nulla.
"""

from contextlib import closing
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

from sqlalchemy import create_engine

from app.maintenance.migrate_cinema_province import (
    ensure_cinema_province_column,
    ensure_cinema_province_column_on_engine,
)

BACKEND_DIR = Path(__file__).resolve().parents[1]
SUBPROCESS_TIMEOUT_SECONDS = 60


def _legacy_engine():
    """Engine con lo schema DI PRIMA della migrazione (niente `province`)."""
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as conn:
        conn.exec_driver_sql("CREATE TABLE cinemas (slug VARCHAR PRIMARY KEY, name VARCHAR, city VARCHAR)")
    return engine


def _columns(conn) -> set[str]:
    return {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(cinemas)").fetchall()}


def test_migration_adds_province_column_to_legacy_table():
    engine = _legacy_engine()

    applied = ensure_cinema_province_column_on_engine(engine)

    assert applied is True
    with engine.connect() as conn:
        assert "province" in _columns(conn)


def test_migration_keeps_existing_rows():
    """Aggiungere la colonna non tocca le righe: lo storico resta consultabile."""
    engine = _legacy_engine()
    with engine.begin() as conn:
        conn.exec_driver_sql("INSERT INTO cinemas (slug, name, city) VALUES ('sala-x', 'Sala X', 'Perugia')")

    ensure_cinema_province_column_on_engine(engine)

    with engine.connect() as conn:
        row = conn.exec_driver_sql("SELECT slug, name, city, province FROM cinemas").fetchone()
    assert row[0] == "sala-x"
    assert row[1] == "Sala X"
    assert row[2] == "Perugia"
    assert row[3] is None  # la migrazione non inventa la provincia


def test_migration_is_a_no_op_when_column_already_exists():
    """Seconda esecuzione: nessuna modifica (puo' girare a ogni avvio del seed)."""
    engine = _legacy_engine()
    ensure_cinema_province_column_on_engine(engine)

    assert ensure_cinema_province_column_on_engine(engine) is False


def test_migration_skips_when_table_does_not_exist_yet():
    """Tabella assente: la crea `create_all` con la colonna gia' dentro."""
    engine = create_engine("sqlite:///:memory:")

    with engine.begin() as conn:
        assert ensure_cinema_province_column(conn) is False


def _run_standalone_migration(db_path: Path) -> subprocess.CompletedProcess[str]:
    """Esegue il comando documentato contro il DB legacy, come farebbe un operatore."""
    return subprocess.run(
        [sys.executable, "-m", "app.maintenance.migrate_cinema_province"],
        cwd=BACKEND_DIR,
        env={
            **os.environ,
            "DATABASE_URL": f"sqlite:///{db_path.as_posix()}",
            "ADMIN_TOKEN": "t" * 32,
            "ENV": "development",
        },
        capture_output=True,
        text=True,
        timeout=SUBPROCESS_TIMEOUT_SECONDS,
    )


def test_standalone_command_applies_migration_to_legacy_database(tmp_path):
    """Il comando documentato deve migrare, non limitarsi a importare ed uscire 0."""
    db_path = tmp_path / "legacy.db"
    with closing(sqlite3.connect(db_path)) as conn:
        conn.execute("CREATE TABLE cinemas (slug VARCHAR PRIMARY KEY, name VARCHAR, city VARCHAR)")
        conn.commit()

    result = _run_standalone_migration(db_path)

    assert result.returncode == 0, result.stderr
    assert "OK: migrazione applicata" in result.stdout
    with closing(sqlite3.connect(db_path)) as conn:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(cinemas)")}
    assert "province" in columns

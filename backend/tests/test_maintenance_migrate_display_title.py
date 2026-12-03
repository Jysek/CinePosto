"""Test della migrazione minima `display_title` su `showings` (ALTER TABLE idempotente).

Il DB di produzione conserva lo storico: la migrazione aggiunge le due colonne e basta,
non ricrea le tabelle. Questi test sono la prova che una seconda esecuzione è un no-op
e che le righe esistenti non si perdono.
"""

from sqlalchemy import create_engine

from app.maintenance.migrate_display_title import ensure_display_title_column, ensure_display_title_column_on_engine

# Le colonne attese sul modello `Showing`.
EXPECTED_COLUMNS = {"display_title", "display_title_normalized"}


def _legacy_engine():
    """Engine con lo schema DI PRIMA della migrazione (niente colonne display_title)."""
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as conn:
        conn.exec_driver_sql("CREATE TABLE showings (id INTEGER PRIMARY KEY, film_id INTEGER, times TEXT)")
    return engine


def _columns(conn, table: str) -> set[str]:
    return {row[1] for row in conn.exec_driver_sql(f"PRAGMA table_info({table})").fetchall()}


def test_migration_adds_display_title_columns_to_legacy_table():
    """Su una tabella vecchia la migrazione aggiunge entrambe le colonne."""
    engine = _legacy_engine()

    applied = ensure_display_title_column_on_engine(engine)

    assert applied is True
    with engine.connect() as conn:
        assert EXPECTED_COLUMNS <= _columns(conn, "showings")


def test_migration_keeps_existing_rows():
    """Aggiungere le colonne non tocca le righe: lo storico resta consultabile."""
    engine = _legacy_engine()
    with engine.begin() as conn:
        conn.exec_driver_sql("INSERT INTO showings (id, film_id, times) VALUES (1, 7, '[\"20:00\"]')")

    ensure_display_title_column_on_engine(engine)

    with engine.connect() as conn:
        row = conn.exec_driver_sql(
            "SELECT id, film_id, times, display_title, display_title_normalized FROM showings"
        ).fetchone()
    assert row[0] == 1
    assert row[1] == 7
    assert row[2] == '["20:00"]'
    assert row[3] is None  # riga vecchia: nessuna forma di sala inventata
    assert row[4] is None


def test_migration_is_a_no_op_when_columns_already_exist():
    """Seconda esecuzione: nessuna modifica (può girare a ogni avvio del seed)."""
    engine = _legacy_engine()
    ensure_display_title_column_on_engine(engine)

    assert ensure_display_title_column_on_engine(engine) is False


def test_migration_adds_only_the_missing_column():
    """Se una delle due colonne c'è già, la migrazione aggiunge solo l'altra."""
    engine = _legacy_engine()
    with engine.begin() as conn:
        conn.exec_driver_sql("ALTER TABLE showings ADD COLUMN display_title VARCHAR")

    applied = ensure_display_title_column_on_engine(engine)

    assert applied is True
    with engine.connect() as conn:
        assert EXPECTED_COLUMNS <= _columns(conn, "showings")


def test_migration_skips_table_that_does_not_exist_yet():
    """Tabella assente: la crea `create_all` con le colonne già dentro, qui non c'è nulla da fare."""
    engine = create_engine("sqlite:///:memory:")

    with engine.begin() as conn:
        assert ensure_display_title_column(conn) is False

"""Test della migrazione minima degli indici dei filtri nazionali (idempotente).

Il DB contiene storico che va conservato: la migrazione crea solo gli indici
mancanti, non ricrea le tabelle. Questi test sono la prova che i nomi e le colonne
degli indici sono quelli attesi e che una seconda esecuzione non fa nulla.
"""

from sqlalchemy import create_engine

from app.maintenance.migrate_indexes import ensure_indexes, ensure_indexes_on_engine

EXPECTED_CINEMA_INDEXES = {"ix_cinemas_region", "ix_cinemas_city", "ix_cinemas_province"}
EXPECTED_INDEXES = EXPECTED_CINEMA_INDEXES | {"ix_showings_date_cinema"}


def _legacy_engine():
    """Engine con lo schema DI PRIMA della migrazione (tabelle senza indici)."""
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as conn:
        conn.exec_driver_sql(
            "CREATE TABLE cinemas ("
            "slug VARCHAR PRIMARY KEY, name VARCHAR, city VARCHAR, region VARCHAR, province VARCHAR"
            ")"
        )
        conn.exec_driver_sql("CREATE TABLE showings (id INTEGER PRIMARY KEY, date DATE, cinema_slug VARCHAR)")
    return engine


def _index_names(conn, table: str) -> set[str]:
    return {row[1] for row in conn.exec_driver_sql(f"PRAGMA index_list({table})").fetchall()}


def test_migration_creates_the_four_indexes_on_legacy_tables():
    """Su tabelle vecchie senza indici la migrazione crea tutti e quattro gli indici."""
    engine = _legacy_engine()

    created = ensure_indexes_on_engine(engine)

    assert set(created) == EXPECTED_INDEXES
    with engine.connect() as conn:
        assert EXPECTED_CINEMA_INDEXES <= _index_names(conn, "cinemas")
        assert "ix_showings_date_cinema" in _index_names(conn, "showings")


def test_showings_composite_index_covers_date_and_cinema_slug():
    """L'indice composto ha esattamente le colonne usate dalla finestra per data e cinema."""
    engine = _legacy_engine()
    ensure_indexes_on_engine(engine)

    with engine.connect() as conn:
        columns = [row[2] for row in conn.exec_driver_sql("PRAGMA index_info('ix_showings_date_cinema')").fetchall()]

    assert columns == ["date", "cinema_slug"]


def test_second_run_creates_no_index():
    """Seconda esecuzione: nessun indice ricreato (puo' girare a ogni avvio del seed)."""
    engine = _legacy_engine()
    ensure_indexes_on_engine(engine)

    assert ensure_indexes_on_engine(engine) == []


def test_migration_keeps_existing_rows():
    """Creare gli indici non tocca le righe: lo storico resta consultabile."""
    engine = _legacy_engine()
    with engine.begin() as conn:
        conn.exec_driver_sql(
            "INSERT INTO cinemas (slug, name, city, region, province) "
            "VALUES ('sala-x', 'Sala X', 'Perugia', 'Umbria', 'Perugia')"
        )
        conn.exec_driver_sql("INSERT INTO showings (id, date, cinema_slug) VALUES (1, '2026-12-10', 'sala-x')")

    ensure_indexes_on_engine(engine)

    with engine.connect() as conn:
        cinema = conn.exec_driver_sql("SELECT slug, name, city, region, province FROM cinemas").fetchone()
        showing = conn.exec_driver_sql("SELECT id, date, cinema_slug FROM showings").fetchone()
    assert tuple(cinema) == ("sala-x", "Sala X", "Perugia", "Umbria", "Perugia")
    assert tuple(showing) == (1, "2026-12-10", "sala-x")


def test_migration_skips_an_engine_without_tables():
    """Tabelle assenti: le crea `create_all` con gli indici gia' dentro, qui non c'e' nulla da fare."""
    engine = create_engine("sqlite:///:memory:")

    with engine.begin() as conn:
        assert ensure_indexes(conn) == []


def test_migration_creates_only_the_indexes_of_the_existing_table():
    """Se una tabella manca, gli indici dell'altra si creano comunque."""
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as conn:
        conn.exec_driver_sql(
            "CREATE TABLE cinemas ("
            "slug VARCHAR PRIMARY KEY, name VARCHAR, city VARCHAR, region VARCHAR, province VARCHAR"
            ")"
        )

    created = ensure_indexes_on_engine(engine)

    assert set(created) == EXPECTED_CINEMA_INDEXES

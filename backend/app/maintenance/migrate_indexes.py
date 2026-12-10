"""Migrazione minima: indici dei filtri nazionali su `cinemas` e `showings`.

Stessa ragione e stessa forma delle altre migrazioni in `app/maintenance/`: il DB
conserva storico che non si ricrea dal seed, quindi niente Alembic — un
`CREATE INDEX IF NOT EXISTS` idempotente che gira a ogni avvio del seed senza
effetti collaterali. Gli indici coprono i filtri di regione, città, provincia e la
finestra `showings(date, cinema_slug)` che il repository usa per data e cinema.

Uso:
- da solo:  `python -m app.maintenance.migrate_indexes`
- dal seed: `ensure_indexes(db.connection())`
"""

from __future__ import annotations

import logging

from sqlalchemy.engine import Connection, Engine

logger = logging.getLogger(__name__)

# (tabella, nome indice, DDL) nell'ordine in cui gli indici vengono creati.
INDEX_DEFINITIONS: tuple[tuple[str, str, str], ...] = (
    (
        "cinemas",
        "ix_cinemas_region",
        "CREATE INDEX IF NOT EXISTS ix_cinemas_region ON cinemas (region)",
    ),
    (
        "cinemas",
        "ix_cinemas_city",
        "CREATE INDEX IF NOT EXISTS ix_cinemas_city ON cinemas (city)",
    ),
    (
        "cinemas",
        "ix_cinemas_province",
        "CREATE INDEX IF NOT EXISTS ix_cinemas_province ON cinemas (province)",
    ),
    (
        "showings",
        "ix_showings_date_cinema",
        "CREATE INDEX IF NOT EXISTS ix_showings_date_cinema ON showings (date, cinema_slug)",
    ),
)


def _table_exists(conn: Connection, table: str) -> bool:
    """True se la tabella esiste (PRAGMA table_info ritorna le sue colonne)."""
    return bool(conn.exec_driver_sql(f"PRAGMA table_info({table})").fetchall())


def _index_names(conn: Connection, table: str) -> set[str]:
    """Nomi degli indici gia' presenti sulla tabella (SQLite)."""
    return {row[1] for row in conn.exec_driver_sql(f"PRAGMA index_list({table})").fetchall()}


def ensure_indexes(conn: Connection) -> list[str]:
    """Crea gli indici dei filtri nazionali se mancano. Ritorna i nomi creati.

    Se la tabella non esiste ancora la si salta: la crea `Base.metadata.create_all`
    con gli indici gia' dentro (il modello li dichiara), quindi non c'e' nulla da
    migrare. Uno indice gia' presente non viene ricreato: la seconda esecuzione
    ritorna una lista vuota.
    """
    created: list[str] = []
    for table, index_name, ddl in INDEX_DEFINITIONS:
        if not _table_exists(conn, table):
            continue
        if index_name in _index_names(conn, table):
            continue
        conn.exec_driver_sql(ddl)
        logger.info("Migrazione applicata: indice %s creato su %s", index_name, table)
        created.append(index_name)
    return created


def ensure_indexes_on_engine(engine: Engine) -> list[str]:
    """Versione standalone: apre e chiude la connessione da sola."""
    with engine.begin() as conn:
        return ensure_indexes(conn)


def main():
    """Uso standalone: python -m app.maintenance.migrate_indexes"""
    from app.database import engine

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    created = ensure_indexes_on_engine(engine)
    if created:
        print(f"OK: migrazione applicata (indici creati: {', '.join(created)})")
    else:
        print("OK: nessuna migrazione necessaria (gli indici esistono gia')")


if __name__ == "__main__":
    main()

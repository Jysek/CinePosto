"""Migrazione minima: aggiunge `display_title` e `display_title_normalized` a `showings`.

Stessa ragione e stessa forma di `migrate_removed_at.py`: il DB contiene storico che non
si ricrea dal seed, quindi niente Alembic — un `ALTER TABLE` idempotente che può girare a
ogni avvio del seed senza effetti collaterali.

`display_title` è la forma del titolo pubblicata dalla sala (nullable: NULL vuol dire che
la sala usa il titolo canonico del Film). `display_title_normalized` è la stessa forma
passata da `normalize_title` del backend, calcolata al seed per la ricerca: entrambe
nullable, entrambe aggiunte solo se mancano.

Uso:
- da solo:  `python -m app.maintenance.migrate_display_title`
- dal seed: `ensure_display_title_column(db.connection())`
"""

from __future__ import annotations

import logging

from sqlalchemy.engine import Connection, Engine

logger = logging.getLogger(__name__)

# Colonne nuove con il tipo SQLite del modello (entrambe nullable).
DISPLAY_TITLE_COLUMNS = (
    ("display_title", "VARCHAR"),
    ("display_title_normalized", "VARCHAR"),
)


def ensure_display_title_column(conn: Connection) -> bool:
    """Aggiunge le colonne di `display_title` a `showings` se mancano. True se ha cambiato qualcosa.

    Se la tabella non esiste ancora la si salta: la crea `Base.metadata.create_all`
    con le colonne già dentro (il modello le dichiara), quindi non c'è nulla da
    migrare.
    """
    columns = {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(showings)").fetchall()}
    if not columns:
        return False

    applied = False
    for name, sql_type in DISPLAY_TITLE_COLUMNS:
        if name in columns:
            continue
        conn.exec_driver_sql(f"ALTER TABLE showings ADD COLUMN {name} {sql_type}")
        logger.info("Migrazione applicata: showings.%s aggiunta", name)
        applied = True
    return applied


def ensure_display_title_column_on_engine(engine: Engine) -> bool:
    """Versione standalone: apre e chiude la connessione da sola."""
    with engine.begin() as conn:
        return ensure_display_title_column(conn)


def main():
    """Uso standalone: python -m app.maintenance.migrate_display_title"""
    from app.database import engine

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    applied = ensure_display_title_column_on_engine(engine)
    if applied:
        print("OK: migrazione applicata (colonne display_title su showings aggiunte)")
    else:
        print("OK: nessuna migrazione necessaria (le colonne display_title esistono gia')")


if __name__ == "__main__":
    main()

"""Migrazione minima: aggiunge la colonna `province` a `cinemas`.

Stessa ragione e stessa forma di `migrate_maps_place_url.py`: il DB conserva dati
che non si ricreano dal seed (righe `cinemas` e relazioni), quindi niente Alembic —
un `ALTER TABLE` idempotente che gira a ogni avvio del seed senza effetti
collaterali. `province` nullable: un DB legacy senza la colonna non e' un errore,
il seed la riempie alla prima run che porta il campo.

Uso:
- da solo:  `python -m app.maintenance.migrate_cinema_province`
- dal seed: `ensure_cinema_province_column(db.connection())`
"""

from __future__ import annotations

import logging

from sqlalchemy.engine import Connection, Engine

logger = logging.getLogger(__name__)


def ensure_cinema_province_column(conn: Connection) -> bool:
    """Aggiunge `cinemas.province` se manca. True se ha modificato qualcosa.

    Se la tabella non esiste ancora la si salta: la crea `Base.metadata.create_all`
    con la colonna gia' dentro (il modello la dichiara), quindi non c'e' nulla da
    migrare.
    """
    columns = {row[1] for row in conn.exec_driver_sql("PRAGMA table_info(cinemas)").fetchall()}
    if not columns or "province" in columns:
        return False
    conn.exec_driver_sql("ALTER TABLE cinemas ADD COLUMN province VARCHAR")
    logger.info("Migrazione applicata: cinemas.province aggiunta")
    return True


def ensure_cinema_province_column_on_engine(engine: Engine) -> bool:
    """Versione standalone: apre e chiude la connessione da sola."""
    with engine.begin() as conn:
        return ensure_cinema_province_column(conn)


def main():
    """Uso standalone: python -m app.maintenance.migrate_cinema_province"""
    from app.database import engine

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    applied = ensure_cinema_province_column_on_engine(engine)
    if applied:
        print("OK: migrazione applicata (colonna cinemas.province aggiunta)")
    else:
        print("OK: nessuna migrazione necessaria (la colonna province esiste gia')")


if __name__ == "__main__":
    main()

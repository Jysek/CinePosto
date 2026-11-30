"""Connettore Cinéma Sala Pegasus (Spoleto): fonte indiretta CineMap dichiarata.

Il sito ufficiale `cinemasalapegasus.wordpress.com` è un WordPress privato e il suo
`robots.txt` risponde `Disallow: /` (verificato il 2026-11-30): non si scansiona.
La scheda CineMap pubblica le stesse sessioni come `ScreeningEvent` JSON-LD, quindi
il connettore è una sottoclasse sottile di `CineMapPrimaryConnector`: nessun parser
duplicato e nessuna conversione di fuso rifatta.

La fonte indiretta è dichiarata qui e nella scheda `docs/scraper/connettori/cinema-sala-pegasus.md`.
"""

from __future__ import annotations

from scraper.config import CINEMAP_PEGASUS_URL
from scraper.connectors.cinemap_primary import CineMapPrimaryConnector

PEGASUS_NAME = "Cinéma Sala Pegasus"
PEGASUS_SLUG = "cinema-sala-pegasus"


class CinemaSalaPegasusConnector(CineMapPrimaryConnector):
    """Sala Pegasus coperta dalla scheda CineMap come fonte indiretta dichiarata."""

    def __init__(self) -> None:
        super().__init__(
            CINEMAP_PEGASUS_URL,
            PEGASUS_NAME,
            PEGASUS_SLUG,
            label="PEGASUS",
        )

"""Connettore Cinema Teatro Don Bosco (Gualdo Tadino): fonte indiretta CineMap.

Il sito ufficiale (`educareallavitabuona.it`, Google Sites) il 2026-11-30 risponde
con TLS valido ma non espone dati strutturati né una tabella orari: zero
`ScreeningEvent`, zero date leggibili. La scheda CineMap pubblica le stesse sessioni
come `ScreeningEvent` JSON-LD, quindi il connettore è una sottoclasse sottile di
`CineMapPrimaryConnector`: nessun parser duplicato.

La fonte indiretta è dichiarata qui e nella scheda
`docs/scraper/connettori/cinema-don-bosco.md`.
"""

from __future__ import annotations

from scraper.config import CINEMAP_DON_BOSCO_URL, DON_BOSCO_NAME, DON_BOSCO_SLUG
from scraper.connectors.cinemap_primary import CineMapPrimaryConnector


class CinemaDonBoscoConnector(CineMapPrimaryConnector):
    """Cinema Don Bosco coperto dalla scheda CineMap come fonte indiretta dichiarata."""

    def __init__(self) -> None:
        super().__init__(
            CINEMAP_DON_BOSCO_URL,
            DON_BOSCO_NAME,
            DON_BOSCO_SLUG,
            label="DON BOSCO",
        )

"""Connettore Cinema Teatro Don Bosco (Gualdo Tadino): fonte indiretta CineMap.

Il sito della comunità che gestisce la sala (`educareallavitabuona.it`, Google
Sites) non pubblica una programmazione leggibile: solo eventi e comunicazioni,
zero `ScreeningEvent` e zero date/orari in una tabella. Il 2026-12-01 la verifica
è stata rifatta: i due omonimi `cineteatro-donbosco.it` (Marsala) e
`cineteatrodonbosco.net` (Carugate) NON sono questa sala, quindi non vanno usati
come fonte solo perché compaiono cercando «Cinema Teatro Don Bosco».

La scheda CineMap è quindi l'unica fonte pubblica strutturata: il connettore è
una sottoclasse sottile di `CineMapPrimaryConnector`, senza parser duplicati.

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

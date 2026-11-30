"""Connettore Cityplex Politeama Lucioli (Terni): fonte indiretta CineMap.

Il sito ufficiale `cinematernipoliteama.it` risponde `000` (DNS assente) il
2026-11-30: la fonte primaria è irraggiungibile, quindi la programmazione arriva
dalla scheda CineMap. È una **fonte indiretta dichiarata**, come richiesto dalla
decisione Q2 del brief: nessun parser duplicato, la conversione UTC→Europe/Rome
resta quella di `scrape_cinemap`.

Il markup della fonte indiretta è descritto nella scheda
`docs/scraper/connettori/politeama-lucioli.md`.
"""

from __future__ import annotations

from scraper.config import CINEMAP_LUCIOLI_URL
from scraper.connectors.cinemap_primary import CineMapPrimaryConnector


class PoliteamaLucioliConnector(CineMapPrimaryConnector):
    """Adattatore sottile: la scheda CineMap di Lucioli come unica fonte leggibile."""

    def __init__(self) -> None:
        super().__init__(
            CINEMAP_LUCIOLI_URL,
            "Cityplex Politeama Lucioli",
            "politeama-lucioli",
            label="LUCIOLI",
        )

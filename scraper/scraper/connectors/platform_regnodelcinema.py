"""Connettore della piattaforma Creaweb/Webtic per il circuito Il Regno del Cinema.

Domini coperti: `www.ilregnodelcinema.com`. La scheda della piattaforma
(`docs/scraper/connettori/`) arriva con il passo documentale del ciclo.
"""

from __future__ import annotations

from scraper.connectors.creaweb import CreawebConnector


class RegnoDelCinemaConnector(CreawebConnector):
    """Le sale di ilregnodelcinema.com: stesso tema, una GET per sala."""

    def __init__(self, name: str, slug: str, url: str) -> None:
        super().__init__(name, slug, url, "REGNO")

"""Connettore della piattaforma Creaweb/Webtic per il circuito Notorious Cinemas.

Domini coperti: `www.notoriouscinemas.it`. La scheda della piattaforma
(`docs/scraper/connettori/`) arriva con il passo documentale del ciclo.
"""

from __future__ import annotations

from scraper.connectors.creaweb import CreawebConnector


class NotoriousCinemasConnector(CreawebConnector):
    """Le sale di notoriouscinemas.it: stesso tema, una GET per sala."""

    def __init__(self, name: str, slug: str, url: str) -> None:
        super().__init__(name, slug, url, "NOTORIOUS")

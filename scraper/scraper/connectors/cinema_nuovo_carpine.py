"""Connettore Nuovo Cinema Carpine (Magione): fonte indiretta CineMap.

Il cinema non ha un sito proprio: la scheda CineMap è la pagina pubblica più
stabile. È una **fonte indiretta dichiarata**, come richiesto dalla decisione Q2
del brief; nessun parser duplicato, la conversione UTC→Europe/Rome resta quella
di `scrape_cinemap`.

Una settimana senza eventi nella scheda produce `[]` senza eccezioni («nessuna
programmazione osservata»), non un errore. Il dettaglio è nella scheda
`docs/scraper/connettori/nuovo-cinema-carpine.md`.
"""

from __future__ import annotations

from scraper.config import CINEMAP_CARPINE_URL
from scraper.connectors.cinemap_primary import CineMapPrimaryConnector


class NuovoCinemaCarpineConnector(CineMapPrimaryConnector):
    """Adattatore sottile: la scheda CineMap di Carpine come unica fonte leggibile."""

    def __init__(self) -> None:
        super().__init__(
            CINEMAP_CARPINE_URL,
            "Nuovo Cinema Carpine",
            "nuovo-cinema-carpine",
            label="CARPINE",
        )

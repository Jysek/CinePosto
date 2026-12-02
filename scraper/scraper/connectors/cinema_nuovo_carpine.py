"""Connettore Nuovo Cinema Carpine (Magione): pagina sala CineGatti.

Il cinema è sulla stessa piattaforma di Méliès e Sant'Angelo e ha una pagina
ufficiale `/sale/nuovo-cinema-carpine/`, con la stessa microdata schema.org
`ScreeningEvent` della famiglia CineGatti. La ricognizione del 2026-11-30 lo
aveva dichiarato «senza sito» e lo copriva con CineMap: la premessa era sbagliata
(corretta il 2026-12-01), quindi qui basta un adattatore sottile sopra
`CineGattiConnector`, senza parser duplicati.

Quando la sala non ha ancora pubblicato gli orari la pagina non contiene
`ScreeningEvent`: è «nessuna programmazione osservata», non un errore.
"""

from __future__ import annotations

from scraper.config import CARPINE_NAME, CARPINE_SLUG, CINEGATTI_CARPINE_URL
from scraper.connectors.cinegatti import CineGattiConnector


class NuovoCinemaCarpineConnector(CineGattiConnector):
    """Sala di Magione coperta dalla sua pagina ufficiale CineGatti."""

    def __init__(self) -> None:
        super().__init__(
            CARPINE_NAME,
            CARPINE_SLUG,
            CINEGATTI_CARPINE_URL,
        )

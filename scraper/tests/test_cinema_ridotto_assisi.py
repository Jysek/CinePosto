"""Comportamento di Cinema al Ridotto (Assisi) su fixture reale e HTTP mockato.

Fixture `ridotto_assisi_programmazione.html`: pagina `/programmazione/` reale del
2026-12-01 con tre `ScreeningEvent` (2 e 6 dicembre 2026, 3 gennaio 2027). Se il
sito cambia markup va ri-registrata. Il Ridotto è un cinema a rassegne: una
finestra senza eventi è un esito legittimo, non un errore.
"""

from __future__ import annotations

from pathlib import Path
import re

import requests

from scraper.config import RIDOTTO_URL
import scraper.connectors.cinema_ridotto_assisi as ridotto_module
from scraper.connectors.cinema_ridotto_assisi import CinemaRidottoAssisiConnector

FIXTURES = Path(__file__).parent / "fixtures"
RIDOTTO_HTML = (FIXTURES / "ridotto_assisi_programmazione.html").read_text(encoding="utf-8")


class _FakeResponse:
    def __init__(self, text: str) -> None:
        self.text = text


def _fake_request(*args, **kwargs):
    return _FakeResponse(RIDOTTO_HTML)


def _scrape(monkeypatch, dates: list[str]):
    monkeypatch.setattr(ridotto_module, "retry_request", _fake_request)
    return CinemaRidottoAssisiConnector().scrape("2026-12-01", dates=dates)


def test_espone_identita_del_cinema_da_config():
    connector = CinemaRidottoAssisiConnector()

    assert connector.cinema_name == "Cinema al Ridotto"
    assert connector.cinema_slug == "cinema-ridotto-assisi"


def test_estrae_i_film_con_data_e_orario_delle_date_richieste(monkeypatch):
    result = _scrape(monkeypatch, ["2026-12-02", "2026-12-06", "2027-01-03"])

    assert result.errors == []
    spettacoli = {
        (film.title, showing.date, tuple(showing.times)) for film in result.films for showing in film.present_in
    }
    assert spettacoli == {
        ("As bestas", "2026-12-02", ("21:15",)),
        ("Sedici Ignoti", "2026-12-06", ("17:00",)),
        ("Tre ciotole", "2027-01-03", ("15:00",)),
    }


def test_filtra_le_date_fuori_dalla_finestra_richiesta(monkeypatch):
    result = _scrape(monkeypatch, ["2026-12-02"])

    assert [film.title for film in result.films] == ["As bestas"]
    assert all(showing.date == "2026-12-02" for film in result.films for showing in film.present_in)

    nessun_evento = _scrape(monkeypatch, ["2026-12-03"])

    assert nessun_evento.films == []
    assert nessun_evento.errors == []


def test_recupera_la_sinossi_dall_evento_quando_manca_sul_film(monkeypatch):
    # Il JSON-LD di questa sala mette `description` sul `ScreeningEvent`, non sul
    # `workPresented`: senza il ripiego dell'estrattore la trama andrebbe persa.
    film = _scrape(monkeypatch, ["2026-12-02"]).films[0]

    assert film.title == "As bestas"
    assert film.description
    assert "Galizia" in film.description


def test_etichetta_gli_spettacoli_con_nome_e_slug_del_cinema(monkeypatch):
    showing = _scrape(monkeypatch, ["2026-12-02"]).films[0].present_in[0]

    assert showing.cinema == "Cinema al Ridotto"
    assert showing.cinema_slug == "cinema-ridotto-assisi"


def test_restituisce_lista_vuota_senza_errori_quando_la_pagina_non_ha_eventi(monkeypatch, tmp_path):
    # Taglia il fixture reale togliendo i JSON-LD: resta la pagina del tema senza
    # ScreeningEvent, cioè lo stato di una settimana con la programmazione finita.
    pagina_senza_eventi = re.sub(
        r"<script[^>]*application/ld\+json[^>]*>.*?</script>",
        "",
        RIDOTTO_HTML,
        flags=re.S,
    )
    ritaglio = tmp_path / "programmazione-senza-eventi.html"
    ritaglio.write_text(pagina_senza_eventi, encoding="utf-8")
    monkeypatch.setattr(
        ridotto_module,
        "retry_request",
        lambda *args, **kwargs: _FakeResponse(ritaglio.read_text(encoding="utf-8")),
    )

    result = CinemaRidottoAssisiConnector().scrape("2026-12-01", dates=["2026-12-02"])

    assert result.films == []
    assert result.errors == []


def test_registra_l_errore_senza_sollevare_quando_la_pagina_non_e_raggiungibile(monkeypatch):
    def richiesta_che_fallisce(*args, **kwargs):
        raise requests.ConnectionError("sorgente irraggiungibile")

    monkeypatch.setattr(ridotto_module, "retry_request", richiesta_che_fallisce)

    result = CinemaRidottoAssisiConnector().scrape("2026-12-01", dates=["2026-12-02"])

    assert result.films == []
    assert len(result.errors) == 1
    assert result.errors[0].cinema == "Cinema al Ridotto"
    assert result.errors[0].phase == "scrape"
    assert result.errors[0].url == RIDOTTO_URL

"""Test della piattaforma Creaweb/Webtic su notoriouscinemas.it.

Cagliari e Rovigo vengono dal censimento del 2026-12-09: stesso tema e stesso
schema, due sale distinte. Le fixture sono lette offline, nessuna rete.
"""

from __future__ import annotations

from pathlib import Path

import responses

from scraper.connectors.platform_notorious import NotoriousCinemasConnector

FIXTURES = Path(__file__).parent / "fixtures" / "census"
TODAY = "2026-12-09"
CONAN_TITLE = "DETECTIVE CONAN - L'ANGELO RIBELLE DELL'AUTOSTRADA"

CAGLIARI_URL = "https://www.notoriouscinemas.it/cagliari/index.php"
ROVIGO_URL = "https://www.notoriouscinemas.it/rovigo/index.php"


def _fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def _cagliari() -> NotoriousCinemasConnector:
    return NotoriousCinemasConnector(
        "Notorious Cinemas Cagliari",
        "notorious-cinemas-cagliari-cagliari",
        CAGLIARI_URL,
    )


def _rovigo() -> NotoriousCinemasConnector:
    return NotoriousCinemasConnector(
        "Notorious Cinemas - Rovigo",
        "notorious-cinemas-rovigo-rovigo",
        ROVIGO_URL,
    )


@responses.activate
def test_cagliari_and_rovigo_share_the_schema_but_not_the_hall():
    responses.add(
        responses.GET,
        CAGLIARI_URL,
        body=_fixture("notorious_cagliari_2026-12-09.html"),
        status=200,
        content_type="text/html; charset=utf-8",
    )
    responses.add(
        responses.GET,
        ROVIGO_URL,
        body=_fixture("notorious_rovigo_2026-12-09.html"),
        status=200,
        content_type="text/html; charset=utf-8",
    )

    cagliari = _cagliari().scrape(TODAY)
    rovigo = _rovigo().scrape(TODAY)

    assert cagliari.errors == []
    assert rovigo.errors == []
    assert len(cagliari.films) + len(rovigo.films) >= 5

    cagliari_showings = [showing for film in cagliari.films for showing in film.present_in]
    rovigo_showings = [showing for film in rovigo.films for showing in film.present_in]
    assert {showing.cinema_slug for showing in cagliari_showings} == {"notorious-cinemas-cagliari-cagliari"}
    assert {showing.cinema_slug for showing in rovigo_showings} == {"notorious-cinemas-rovigo-rovigo"}
    assert {showing.cinema for showing in cagliari_showings} == {"Notorious Cinemas Cagliari"}
    assert {showing.cinema for showing in rovigo_showings} == {"Notorious Cinemas - Rovigo"}

    conan_cagliari = next(film for film in cagliari.films if film.title == CONAN_TITLE)
    assert [showing.times for showing in conan_cagliari.present_in if showing.date == TODAY] == [["17:05"]]
    conan_rovigo = next(film for film in rovigo.films if film.title == CONAN_TITLE)
    assert [showing.times for showing in conan_rovigo.present_in if showing.date == TODAY] == [["17:00"]]

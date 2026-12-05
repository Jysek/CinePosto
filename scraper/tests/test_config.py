"""Test di config: finestra date della run e calcolo di oggi in Europe/Rome.

Le 7 schede sala allineate il 2026-12-03 sono verificate sulle pagine ufficiali
(URL citati in `docs/scraper/connettori/`) e, per Frau e Pegasus, sul nodo OSM
del cinema via Nominatim.
"""

from __future__ import annotations

from datetime import date, datetime
from unittest import mock
from zoneinfo import ZoneInfo

import pytest

from scraper.config import (
    CINEMA_LOCATIONS,
    ED_LEWIS_MAX_EVENTS,
    ED_LEWIS_MAX_PAGES,
    SOURCE_CADENCE,
    SOURCE_SILENCE_DAYS,
    get_week_dates,
    today_local,
)

# Le 4 divergenze di nome rispetto alle pagine ufficiali.
OFFICIAL_NAMES = {
    "multisala-politeama-clarici": "Multisala Politeama",
    "multisala-supercinema-clarici": "Multisala Supercinema",
    "cinema-astra-gubbio": "Cinema Astra Gubbio",
    "multisala-corso": "Multisala Corso Orvieto",
}

# Le 3 divergenze di indirizzo: CAP e provincia restano nel formato del config.
OFFICIAL_ADDRESSES = {
    "cinema-sala-frau": "Vicolo San Filippo 19, 06049 Spoleto PG",
    "cinema-sala-pegasus": "Piazza Bovio 1, 06049 Spoleto PG",
    "cinema-ridotto-assisi": ("Ridotto del Teatro Comunale Metastasio, Piazzetta Verdi, 06081 Assisi PG"),
}

# Nodi OSM `amenity=cinema` «Sala Frau» (4748438540) e «Sala Pegasus» (6722954603).
NOMINATIM_COORDINATES = {
    "cinema-sala-frau": (42.7347318, 12.7368038),
    "cinema-sala-pegasus": (42.7346316, 12.735021),
}

# Nodo OSM del Teatro Metastasio (way 304391794): conferma che le coordinate del
# Ridotto puntano al teatro che ospita la sala.
TEATRO_METASTASIO_COORDINATES = (43.0715631, 12.6125373)

# Le 5 sale che non hanno un palinsesto ricorrente: restano coperte dal canarino ma
# non producono falsi allarmi di silenzio. Tutte le altre 21 sono `settimanale`.
# Sant'Angelo e' stata aggiunta il 2026-12-05: la canaria live l'ha vista muta da 15
# giorni, ma tutte le history registrate hanno zero spettacoli e la sala pubblica a
# settimane alterne (decisione 7 del brief: settimana vuota legittima).
OCCASIONAL_SLUGS = {
    "cinema-teatro-astra-san-giustino",
    "cinema-ed-lewis",
    "cinema-ridotto-assisi",
    "cinema-sala-frau",
    "sant-angelo-cinematografo",
}


def test_get_week_dates_starts_today():
    dates = get_week_dates(date(2026, 6, 14))
    assert dates[0] == "2026-06-14"
    assert len(dates) == 8


def test_get_week_dates_sunday_issue():
    dates = get_week_dates(date(2026, 6, 14))
    assert "2026-06-15" in dates
    assert "2026-06-21" in dates


def test_get_week_dates_monday():
    dates = get_week_dates(date(2026, 6, 8))
    assert dates[0] == "2026-06-08"
    assert dates[-1] == "2026-06-15"


def test_get_week_dates_no_arg():
    """When called with no arg, must use Italian local 'today' (Europe/Rome),
    not the host server's UTC date — see PlanAudit fix for TZ rollover bug.
    """
    dates = get_week_dates()
    assert len(dates) == 8
    assert dates[0] == today_local().isoformat()


def test_today_local_rollover_at_italian_midnight():
    """At 01:30 in Rome the date must roll over, even if UTC is still prev day.
    Simulates UTC=23:30, Rome=01:30 (next day) — today_local() must return D+1.
    """
    fake_now = datetime(2026, 6, 18, 1, 30, 0, tzinfo=ZoneInfo("Europe/Rome"))
    with mock.patch("scraper.config.datetime") as fake_dt:
        fake_dt.now.return_value = fake_now
        d = today_local()
        assert d == date(2026, 6, 18), f"Expected rollover to 2026-06-18, got {d}"


def test_today_local_returns_object_of_type_date():
    d = today_local()
    assert isinstance(d, date)


@pytest.mark.parametrize(("slug", "expected_name"), OFFICIAL_NAMES.items())
def test_cinema_location_uses_the_official_name_from_the_venue_page(slug, expected_name):
    assert CINEMA_LOCATIONS[slug]["name"] == expected_name


@pytest.mark.parametrize(("slug", "expected_address"), OFFICIAL_ADDRESSES.items())
def test_cinema_location_uses_the_official_address_from_the_venue_page(slug, expected_address):
    assert CINEMA_LOCATIONS[slug]["address"] == expected_address


@pytest.mark.parametrize(("slug", "coordinates"), NOMINATIM_COORDINATES.items())
def test_cinema_location_uses_the_nominatim_coordinates_of_the_cinema(slug, coordinates):
    location = CINEMA_LOCATIONS[slug]
    assert location["lat"] == pytest.approx(coordinates[0])
    assert location["lon"] == pytest.approx(coordinates[1])


def test_ridotto_coordinates_point_to_the_teatro_metastasio():
    location = CINEMA_LOCATIONS["cinema-ridotto-assisi"]
    assert location["lat"] == pytest.approx(TEATRO_METASTASIO_COORDINATES[0], abs=1e-3)
    assert location["lon"] == pytest.approx(TEATRO_METASTASIO_COORDINATES[1], abs=1e-3)


def test_source_silence_threshold_is_two_weeks():
    assert SOURCE_SILENCE_DAYS == 14


def test_source_cadence_covers_exactly_the_cinema_locations():
    assert set(SOURCE_CADENCE) == set(CINEMA_LOCATIONS)
    assert len(SOURCE_CADENCE) == 26


def test_source_cadence_values_are_the_expected_cadences():
    assert set(SOURCE_CADENCE.values()) <= {"settimanale", "occasionale"}


def test_source_cadence_marks_only_the_five_occasional_sales():
    occasional = {slug for slug, cadence in SOURCE_CADENCE.items() if cadence == "occasionale"}
    assert occasional == OCCASIONAL_SLUGS
    assert len(occasional) == 5


def test_ed_lewis_pagination_limits_match_the_probe():
    assert ED_LEWIS_MAX_PAGES == 5
    assert ED_LEWIS_MAX_EVENTS == 30

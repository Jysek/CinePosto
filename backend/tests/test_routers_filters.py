"""Test HTTP dei filtri e dei limiti su /cinema e /showings.

Catena completa router -> service -> repository -> DB in-memory, con le fixture
condivise `client` e `session`. Le date sono fisse: i test non dipendono
dall'orologio del server. I nomi descrivono il comportamento osservabile.
"""

from datetime import date, timedelta

import pytest

from app.config import CINEMAS_MAX_LIMIT, SHOWINGS_MAX_LIMIT, get_settings
from app.models import Cinema, Film, Showing

DAY = date(2026, 12, 10)
WINDOW = {
    "date_from": DAY.isoformat(),
    "date_to": (DAY + timedelta(days=1)).isoformat(),
}


def _add_cinema(
    session,
    slug: str,
    name: str,
    *,
    city: str,
    region: str,
    province: str,
) -> Cinema:
    cinema = Cinema(
        slug=slug,
        name=name,
        city=city,
        address="Via Test 1",
        region=region,
        province=province,
        lat=43.11,
        lon=12.39,
    )
    session.add(cinema)
    session.commit()
    return cinema


def _add_film(session, title: str) -> Film:
    film = Film(title=title, title_normalized=title.lower(), year=2026)
    session.add(film)
    session.commit()
    return film


def _add_showing(session, film: Film, cinema: Cinema, showing_date: date) -> Showing:
    showing = Showing(
        film_id=film.id,
        cinema_slug=cinema.slug,
        date=showing_date,
        times='["20:00"]',
    )
    session.add(showing)
    session.commit()
    return showing


@pytest.fixture
def catalog(session) -> dict:
    """Due sale a Roma/Lazio e una a Perugia/Umbria, con spettacoli noti.

    Nella finestra DAY..DAY+1 ci sono 4 spettacoli: uno per Roma, due per Perugia.
    """
    alfa = _add_cinema(session, "alfa-roma", "Alfa", city="Roma", region="Lazio", province="Roma")
    zeta = _add_cinema(session, "zeta-roma", "Zeta", city="Roma", region="Lazio", province="Roma")
    aurora = _add_cinema(session, "aurora-perugia", "Aurora", city="Perugia", region="Umbria", province="Perugia")
    film = _add_film(session, "Film Test")
    _add_showing(session, film, alfa, DAY)
    _add_showing(session, film, zeta, DAY)
    _add_showing(session, film, aurora, DAY)
    _add_showing(session, film, aurora, DAY + timedelta(days=1))
    return {"alfa": alfa, "zeta": zeta, "aurora": aurora, "film": film}


# ============ GET /cinema — filtri ============


def test_cinema_region_filter_returns_only_lazio_ordered_by_name(client, catalog):
    """Il filtro regione restituisce solo il Lazio e ordina per nome."""
    resp = client.get("/api/v1/cinema", params={"region": "Lazio"})

    assert resp.status_code == 200
    assert [c["slug"] for c in resp.json()] == ["alfa-roma", "zeta-roma"]
    assert resp.headers["X-Total-Count"] == "2"


def test_cinema_province_filter_returns_only_perugia(client, catalog):
    """Il filtro provincia restituisce solo la sala di Perugia."""
    resp = client.get("/api/v1/cinema", params={"province": "Perugia"})

    assert resp.status_code == 200
    assert [c["slug"] for c in resp.json()] == ["aurora-perugia"]
    assert resp.headers["X-Total-Count"] == "1"


def test_cinema_search_matches_a_name(client, catalog):
    """La ricerca `q` trova un cinema da un pezzo di nome."""
    resp = client.get("/api/v1/cinema", params={"q": "zet"})

    assert [c["slug"] for c in resp.json()] == ["zeta-roma"]


def test_cinema_search_matches_a_city(client, catalog):
    """La ricerca `q` trova un cinema anche da un pezzo di città."""
    resp = client.get("/api/v1/cinema", params={"q": "Peru"})

    assert [c["slug"] for c in resp.json()] == ["aurora-perugia"]


def test_cinema_search_shorter_than_two_chars_returns_422(client, catalog):
    """Una ricerca di un solo carattere è rifiutata dalla validazione del parametro."""
    resp = client.get("/api/v1/cinema", params={"q": "a"})

    assert resp.status_code == 422


# ============ GET /cinema — limiti ============


def test_cinema_limit_returns_one_row_and_total_counts_all(client, catalog):
    """Con limit 1 la pagina ha una riga, ma il totale resta quello vero (3)."""
    resp = client.get("/api/v1/cinema", params={"limit": 1})

    assert resp.status_code == 200
    assert [c["slug"] for c in resp.json()] == ["alfa-roma"]
    assert resp.headers["X-Total-Count"] == "3"


def test_cinema_offset_skips_rows_and_total_does_not_change(client, catalog):
    """L'offset salta le prime righe dell'ordine stabile, il totale non cambia."""
    resp = client.get("/api/v1/cinema", params={"limit": 1, "offset": 1})

    assert [c["slug"] for c in resp.json()] == ["aurora-perugia"]
    assert resp.headers["X-Total-Count"] == "3"


@pytest.mark.parametrize("limit", [0, CINEMAS_MAX_LIMIT + 1])
def test_cinema_limit_out_of_bounds_returns_422(client, limit):
    """limiti fuori dai bound dichiarati (min 1, max) sono errori della richiesta."""
    resp = client.get("/api/v1/cinema", params={"limit": limit})

    assert resp.status_code == 422


def test_cors_response_exposes_total_count_to_the_browser(client, catalog):
    """Senza `expose_headers` il browser nasconderebbe X-Total-Count all'app web."""
    origin = get_settings().cors_origins[0]
    resp = client.get("/api/v1/cinema", headers={"Origin": origin})

    assert resp.status_code == 200
    assert "X-Total-Count" in resp.headers["access-control-expose-headers"]


# ============ GET /showings — filtri ============


def test_showings_city_filter_returns_only_perugia_showings(client, catalog):
    """Il filtro città restituisce solo gli spettacoli delle sale di quella città."""
    resp = client.get("/api/v1/showings", params={**WINDOW, "city": "Perugia"})

    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 2
    assert {s["cinema"]["city"] for s in body} == {"Perugia"}
    assert resp.headers["X-Total-Count"] == "2"


def test_showings_region_filter_returns_only_lazio_showings(client, catalog):
    """Il filtro regione restituisce solo gli spettacoli delle sale del Lazio."""
    resp = client.get("/api/v1/showings", params={**WINDOW, "region": "Lazio"})

    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 2
    assert {s["cinema"]["region"] for s in body} == {"Lazio"}
    assert resp.headers["X-Total-Count"] == "2"


def test_showings_cinema_slug_filter_is_exact(client, catalog):
    """Il filtro sala è esatto: solo gli spettacoli di quello slug."""
    resp = client.get("/api/v1/showings", params={**WINDOW, "cinema_slug": "aurora-perugia"})

    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 2
    assert {s["cinema"]["slug"] for s in body} == {"aurora-perugia"}
    assert resp.headers["X-Total-Count"] == "2"


def test_showings_unknown_city_returns_empty_list_with_zero_total(client, catalog):
    """Una città senza cinema è una lista vuota con totale 0, mai un 404."""
    resp = client.get("/api/v1/showings", params={**WINDOW, "city": "Inesistente"})

    assert resp.status_code == 200
    assert resp.json() == []
    assert resp.headers["X-Total-Count"] == "0"


def test_showings_single_date_with_city_wins_over_range(client, catalog):
    """`date` singola continua a filtrare per città e vince sul range."""
    resp = client.get(
        "/api/v1/showings",
        params={**WINDOW, "date": DAY.isoformat(), "city": "Perugia"},
    )

    assert resp.status_code == 200
    body = resp.json()
    assert [s["date"] for s in body] == [DAY.isoformat()]
    assert {s["cinema"]["city"] for s in body} == {"Perugia"}
    assert resp.headers["X-Total-Count"] == "1"


def test_showings_inverted_range_with_city_still_returns_422(client, catalog):
    """Il range invertito resta un errore anche quando arriva un filtro."""
    resp = client.get(
        "/api/v1/showings",
        params={
            "city": "Perugia",
            "date_from": (DAY + timedelta(days=1)).isoformat(),
            "date_to": DAY.isoformat(),
        },
    )

    assert resp.status_code == 422
    assert "date_from" in resp.json()["detail"]


# ============ GET /showings — limiti ============


def test_showings_limit_returns_two_rows_but_total_ignores_limit(client, catalog):
    """Con limit 2 la pagina ha due righe, il totale resta quello vero (4)."""
    resp = client.get("/api/v1/showings", params={**WINDOW, "limit": 2})

    assert resp.status_code == 200
    assert len(resp.json()) == 2
    assert resp.headers["X-Total-Count"] == "4"


def test_showings_offset_skips_rows_without_changing_total(client, catalog):
    """L'offset salta le prime righe dell'ordine stabile, il totale non cambia."""
    resp = client.get("/api/v1/showings", params={**WINDOW, "limit": 2, "offset": 2})

    assert resp.status_code == 200
    assert len(resp.json()) == 2
    assert resp.headers["X-Total-Count"] == "4"


@pytest.mark.parametrize("limit", [0, SHOWINGS_MAX_LIMIT + 1])
def test_showings_limit_out_of_bounds_returns_422(client, limit):
    """limiti fuori dai bound dichiarati (min 1, max) sono errori della richiesta."""
    resp = client.get("/api/v1/showings", params={"limit": limit})

    assert resp.status_code == 422

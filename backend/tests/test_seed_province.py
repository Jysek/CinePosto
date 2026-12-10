"""Test del campo `province` lungo la catena backend: seed dai JSON e API.

Il campo e' nullable per design: un cinemas.json vecchio senza `province` lascia
la colonna a NULL, senza default inventati; il JSON nuovo la porta per ogni sala.
"""

import json

from sqlalchemy import select

from app.models import Cinema
from app.seed_from_json import seed_from_json


def _write_output(tmp_path, entries) -> None:
    (tmp_path / "cinemas.json").write_text(json.dumps({"cinemas": entries}), encoding="utf-8")
    (tmp_path / "films.json").write_text(json.dumps({"films": []}), encoding="utf-8")
    (tmp_path / "showings.json").write_text(
        json.dumps(
            {
                "generated_at": "2026-12-10T00:20:16+01:00",
                "date_from": "2026-12-10",
                "date_to": "2026-12-17",
                "showings": [],
            }
        ),
        encoding="utf-8",
    )


def _cinema_entry(slug: str, **extra) -> dict:
    base = {
        "slug": slug,
        "name": f"Cinema {slug}",
        "city": "Perugia",
        "address": "Via Test 1",
        "region": "Umbria",
        "lat": 43.11,
        "lon": 12.39,
    }
    base.update(extra)
    return base


def test_seed_persists_province_and_api_exposes_it(session, client, tmp_path):
    """La provincia nel cinemas.json arriva alla riga del DB e alla risposta API."""
    _write_output(tmp_path, [_cinema_entry("cinema-zenith", province="Perugia")])

    seed_from_json(session, tmp_path)

    cinema = session.scalar(select(Cinema).where(Cinema.slug == "cinema-zenith"))
    assert cinema.province == "Perugia"

    resp = client.get("/api/v1/cinema")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["province"] == "Perugia"


def test_seed_leaves_province_null_when_the_field_is_missing(session, client, tmp_path):
    """Un JSON legacy senza provincia si salva con NULL: la mancanza resta visibile."""
    _write_output(tmp_path, [_cinema_entry("sala-senza-provincia")])

    seed_from_json(session, tmp_path)

    cinema = session.scalar(select(Cinema).where(Cinema.slug == "sala-senza-provincia"))
    assert cinema.province is None

    resp = client.get("/api/v1/cinema")
    assert resp.status_code == 200
    assert resp.json()[0]["province"] is None

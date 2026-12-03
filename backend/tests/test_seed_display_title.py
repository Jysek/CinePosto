"""Test del titolo per sala nel seed: `display_title` + `display_title_normalized`.

Regola (decisione 4 del brief): la forma pubblicata dalla sala vive sullo spettacolo,
la scheda Film resta canonica. Nel JSON è opzionale; il seed ricalcola la forma
normalizzata con il `normalize_title` del backend e aggrega le forme confluite sulla
stessa riga `(film, cinema, data)` scegliendo la più frequente, a pari merito la prima.
Gli helper della run di test sono quelli di `test_seed_archive.py`: i JSON hanno lo
stesso formato di `scraper/output/`.
"""

from sqlalchemy import select

from app.models import Showing
from app.repositories.film_repo import normalize_title
from app.seed_from_json import seed_from_json
from tests.test_seed_archive import WINDOW_FROM, _film_entry, _showing_entry, _write_run

FORM = "SHREK - 25MO ANNIVERSARIO"


def _showing_with_display(film_title: str, day, display_title: str | None, times=("20:00",)) -> dict:
    """Record showing con la forma di sala opzionale (None = campo assente)."""
    entry = _showing_entry(film_title, day, times=times)
    if display_title is not None:
        entry["display_title"] = display_title
    return entry


def _showing_row(session) -> Showing:
    """L'unico showing in DB (i test qui scrivono una sola riga aggregata)."""
    return session.scalars(select(Showing)).one()


def test_seed_stores_display_title_and_normalizes_it(session, tmp_path):
    """La forma della sala arriva nel DB e la colonna normalizzata è calcolata dal backend."""
    _write_run(tmp_path, films=[_film_entry("Film")], showings=[_showing_with_display("Film", WINDOW_FROM, FORM)])
    seed_from_json(session, tmp_path)

    showing = _showing_row(session)
    assert showing.display_title == FORM
    assert showing.display_title_normalized == normalize_title(FORM)


def test_seed_leaves_display_title_null_when_the_field_is_absent(session, tmp_path):
    """Nessuna forma di sala nei JSON → entrambe le colonne restano NULL."""
    _write_run(tmp_path, films=[_film_entry("Film")], showings=[_showing_entry("Film", WINDOW_FROM)])
    seed_from_json(session, tmp_path)

    showing = _showing_row(session)
    assert showing.display_title is None
    assert showing.display_title_normalized is None


def test_seed_chooses_the_most_frequent_form_on_the_same_row(session, tmp_path):
    """Due forme confluite sulla stessa riga: vince la più frequente, non l'ultima."""
    showings = [
        _showing_with_display("Film", WINDOW_FROM, "Dune C.A.", times=("18:00",)),
        _showing_with_display("Film", WINDOW_FROM, "Dune", times=("19:00",)),
        _showing_with_display("Film", WINDOW_FROM, "Dune C.A.", times=("20:00",)),
    ]
    _write_run(tmp_path, films=[_film_entry("Film")], showings=showings)
    seed_from_json(session, tmp_path)

    showing = _showing_row(session)
    assert showing.display_title == "Dune C.A."
    assert showing.times == '["18:00", "19:00", "20:00"]'  # gli orari restano tutti


def test_seed_breaks_the_tie_with_the_first_form_seen(session, tmp_path):
    """Pari merito: vince la prima forma nell'ordine dei JSON."""
    showings = [
        _showing_with_display("Film", WINDOW_FROM, "Forma A", times=("18:00",)),
        _showing_with_display("Film", WINDOW_FROM, "Forma B", times=("20:00",)),
    ]
    _write_run(tmp_path, films=[_film_entry("Film")], showings=showings)
    seed_from_json(session, tmp_path)

    assert _showing_row(session).display_title == "Forma A"


def test_reseed_clears_the_display_title_that_disappears(session, tmp_path):
    """Assenza → NULL: una forma sparita dai JSON non resta appesa alla riga."""
    _write_run(
        tmp_path,
        films=[_film_entry("Film")],
        showings=[_showing_with_display("Film", WINDOW_FROM, FORM)],
    )
    seed_from_json(session, tmp_path)
    assert _showing_row(session).display_title == FORM

    _write_run(tmp_path, films=[_film_entry("Film")], showings=[_showing_entry("Film", WINDOW_FROM)])
    seed_from_json(session, tmp_path)

    showing = _showing_row(session)
    assert showing.display_title is None
    assert showing.display_title_normalized is None


def test_reimport_of_the_same_run_keeps_the_title(session, tmp_path):
    """Rieseguire lo stesso seed non cambia la forma né crea righe duplicate."""
    showings = [_showing_with_display("Film", WINDOW_FROM, FORM)]
    _write_run(tmp_path, films=[_film_entry("Film")], showings=showings)

    first = seed_from_json(session, tmp_path)
    second = seed_from_json(session, tmp_path)

    assert first["showings"] == second["showings"] == 1
    assert _showing_row(session).display_title == FORM

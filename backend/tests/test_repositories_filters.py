"""Test dei filtri dei repository: cinema per regione, provincia e ricerca.

I test usano una session in-memory: niente FastAPI, solo il comportamento delle
query. I nomi dei test descrivono l'effetto osservabile, non la funzione.
"""

from datetime import date, datetime, timedelta

from app.models import Cinema, Film, Showing
from app.repositories import cinema_repo, film_repo, showing_repo


def _add_cinema(
    session,
    slug: str,
    name: str,
    *,
    city: str = "Perugia",
    region: str = "Umbria",
    province: str | None = "Perugia",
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


def _three_cinemas(session) -> None:
    """Tre sale in regioni e province diverse per i test dei filtri."""
    _add_cinema(session, "aurora-umbria", "Aurora", city="Perugia", region="Umbria", province="Perugia")
    _add_cinema(session, "bella-lazio", "Bella", city="Roma", region="Lazio", province="Roma")
    _add_cinema(session, "cinema-terni", "Cinema Terni", city="Terni", region="Umbria", province="Terni")


def test_list_filtered_returns_only_the_cinemas_of_the_region(session):
    """Il filtro per regione restituisce solo le sale di quella regione."""
    _three_cinemas(session)

    result = cinema_repo.list_filtered(session, region="Umbria")

    assert [c.slug for c in result] == ["aurora-umbria", "cinema-terni"]


def test_list_filtered_returns_only_the_cinemas_of_the_province(session):
    """Il filtro per provincia restituisce solo le sale di quella provincia."""
    _three_cinemas(session)

    result = cinema_repo.list_filtered(session, province="Roma")

    assert [c.slug for c in result] == ["bella-lazio"]


def test_list_filtered_matches_a_name_substring(session):
    """La ricerca trova un cinema dal pezzo di nome, senza distinzione di maiuscole."""
    _three_cinemas(session)

    result = cinema_repo.list_filtered(session, query="aur")

    assert [c.slug for c in result] == ["aurora-umbria"]


def test_list_filtered_matches_a_city_substring(session):
    """La ricerca trova un cinema anche dal pezzo di città."""
    _three_cinemas(session)

    result = cinema_repo.list_filtered(session, query="tern")

    assert [c.slug for c in result] == ["cinema-terni"]


def test_list_filtered_combines_region_and_query_with_and(session):
    """Regione e ricerca valgono insieme: non basta soddisfarne una."""
    _three_cinemas(session)

    result = cinema_repo.list_filtered(session, region="Umbria", query="terni")

    assert [c.slug for c in result] == ["cinema-terni"]


def test_list_filtered_orders_by_name_then_slug_when_names_are_equal(session):
    """A parità di nome l'ordine lo decide lo slug: il risultato resta stabile."""
    _add_cinema(session, "zeta", "Alfa", city="Roma", region="Lazio", province="Roma")
    _add_cinema(session, "beta", "Alfa", city="Roma", region="Lazio", province="Roma")

    result = cinema_repo.list_filtered(session, region="Lazio")

    assert [(c.name, c.slug) for c in result] == [("Alfa", "beta"), ("Alfa", "zeta")]


def test_list_filtered_ignores_case_and_surrounding_spaces(session):
    """Maiuscole e spazi in testa/coda non cambiano il risultato, né in DB né in ingresso."""
    _add_cinema(
        session,
        "sala-spazi",
        "Sala Spazi",
        city="  Perugia  ",
        region="  Umbria  ",
        province="  Perugia  ",
    )

    assert [c.slug for c in cinema_repo.list_filtered(session, region=" uMBRIA ")] == ["sala-spazi"]
    assert [c.slug for c in cinema_repo.list_filtered(session, province="PERUGIA ")] == ["sala-spazi"]
    assert [c.slug for c in cinema_repo.list_filtered(session, query="  sala  ")] == ["sala-spazi"]


def test_list_filtered_without_filters_returns_all_ordered_by_name(session):
    """Senza filtri il repository restituisce tutte le sale in ordine di nome."""
    _three_cinemas(session)

    result = cinema_repo.list_filtered(session)

    assert [c.name for c in result] == ["Aurora", "Bella", "Cinema Terni"]


# ============ ShowingRepository — list_page ============

DAY = date(2026, 12, 10)


def _add_film(session, title: str, *, removed: bool = False) -> Film:
    film = Film(title=title, title_normalized=film_repo.normalize_title(title), year=2026)
    if removed:
        film.removed_at = datetime.now()
    session.add(film)
    session.commit()
    return film


def _add_showing(
    session,
    film: Film,
    cinema: Cinema,
    showing_date: date,
    *,
    removed: bool = False,
) -> Showing:
    showing = Showing(
        film_id=film.id,
        cinema_slug=cinema.slug,
        date=showing_date,
        times='["20:00"]',
    )
    if removed:
        showing.removed_at = datetime.now()
    session.add(showing)
    session.commit()
    return showing


def _two_city_setup(session) -> tuple[Cinema, Cinema, Film]:
    """Due sale in città e regioni diverse con un film attivo."""
    aurora = _add_cinema(session, "aurora-umbria", "Aurora", city="Perugia", region="Umbria", province="Perugia")
    bella = _add_cinema(session, "bella-lazio", "Bella", city="Roma", region="Lazio", province="Roma")
    film = _add_film(session, "Film Test")
    return aurora, bella, film


def test_list_page_filters_by_city(session):
    """Il filtro città restituisce solo gli spettacoli delle sale di quella città."""
    aurora, bella, film = _two_city_setup(session)
    _add_showing(session, film, aurora, DAY)
    _add_showing(session, film, bella, DAY)

    page = showing_repo.list_page(session, DAY, DAY, city="  pERUGIA ", limit=10, offset=0)

    assert [s.cinema_slug for s in page.items] == ["aurora-umbria"]
    assert page.total == 1


def test_list_page_filters_by_region(session):
    """Il filtro regione restituisce solo gli spettacoli delle sale di quella regione."""
    aurora, bella, film = _two_city_setup(session)
    _add_showing(session, film, aurora, DAY)
    _add_showing(session, film, bella, DAY)

    page = showing_repo.list_page(session, DAY, DAY, region=" LAZIO ", limit=10, offset=0)

    assert [s.cinema_slug for s in page.items] == ["bella-lazio"]
    assert page.total == 1


def test_list_page_filters_by_cinema_slug(session):
    """Il filtro sala è esatto: restituisce solo gli spettacoli di quello slug."""
    aurora, bella, film = _two_city_setup(session)
    _add_showing(session, film, aurora, DAY)
    _add_showing(session, film, bella, DAY)

    page = showing_repo.list_page(session, DAY, DAY, cinema_slug="bella-lazio", limit=10, offset=0)

    assert [s.cinema_slug for s in page.items] == ["bella-lazio"]
    assert page.total == 1


def test_list_page_total_does_not_depend_on_limit(session):
    """Cinque righe con limit 2: la pagina ne mostra 2, il totale resta 5."""
    aurora = _add_cinema(session, "aurora-umbria", "Aurora", city="Perugia", region="Umbria", province="Perugia")
    film = _add_film(session, "Film Test")
    days = [DAY + timedelta(days=i) for i in range(5)]
    for day in days:
        _add_showing(session, film, aurora, day)

    page = showing_repo.list_page(session, days[0], days[-1], limit=2, offset=0)

    assert len(page.items) == 2
    assert page.total == 5


def test_list_page_applies_offset(session):
    """L'offset salta le prime righe dell'ordine stabile, il totale non cambia."""
    aurora = _add_cinema(session, "aurora-umbria", "Aurora", city="Perugia", region="Umbria", province="Perugia")
    film = _add_film(session, "Film Test")
    days = [DAY + timedelta(days=i) for i in range(5)]
    for day in days:
        _add_showing(session, film, aurora, day)

    page = showing_repo.list_page(session, days[0], days[-1], limit=2, offset=2)

    assert [s.date for s in page.items] == days[2:4]
    assert page.total == 5


def test_list_page_includes_both_range_edges(session):
    """Il range è inclusivo: contano sia date_from sia date_to, non quelle fuori."""
    aurora = _add_cinema(session, "aurora-umbria", "Aurora", city="Perugia", region="Umbria", province="Perugia")
    film = _add_film(session, "Film Test")
    date_from, date_to = DAY, DAY + timedelta(days=2)
    for day in (date_from - timedelta(days=1), date_from, date_to, date_to + timedelta(days=1)):
        _add_showing(session, film, aurora, day)

    page = showing_repo.list_page(session, date_from, date_to, limit=10, offset=0)

    assert [s.date for s in page.items] == [date_from, date_to]
    assert page.total == 2


def test_list_page_orders_by_date_then_cinema_name(session):
    """A parità di data l'ordine è il nome del cinema, non l'ordine di inserimento."""
    zeta = _add_cinema(session, "zeta-roma", "Zeta", city="Roma", region="Lazio", province="Roma")
    alfa = _add_cinema(session, "alfa-roma", "Alfa", city="Roma", region="Lazio", province="Roma")
    film = _add_film(session, "Film Test")
    _add_showing(session, film, zeta, DAY)
    _add_showing(session, film, alfa, DAY)
    _add_showing(session, film, zeta, DAY + timedelta(days=1))

    page = showing_repo.list_page(session, DAY, DAY + timedelta(days=1), limit=10, offset=0)

    assert [(s.date, s.cinema.name) for s in page.items] == [
        (DAY, "Alfa"),
        (DAY, "Zeta"),
        (DAY + timedelta(days=1), "Zeta"),
    ]


def test_list_page_excludes_archived_showings_and_archived_films(session):
    """Archiviati e film archiviati non compaiono, come per `_active_only`."""
    aurora = _add_cinema(session, "aurora-umbria", "Aurora", city="Perugia", region="Umbria", province="Perugia")
    active_film = _add_film(session, "Film Attivo")
    archived_film = _add_film(session, "Film Archiviato", removed=True)
    _add_showing(session, active_film, aurora, DAY)
    _add_showing(session, active_film, aurora, DAY + timedelta(days=1), removed=True)
    _add_showing(session, archived_film, aurora, DAY + timedelta(days=2))

    page = showing_repo.list_page(session, DAY, DAY + timedelta(days=3), limit=10, offset=0)

    assert [s.film.title for s in page.items] == ["Film Attivo"]
    assert page.total == 1

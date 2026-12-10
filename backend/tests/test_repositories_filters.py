"""Test dei filtri dei repository: cinema per regione, provincia e ricerca.

I test usano una session in-memory: niente FastAPI, solo il comportamento delle
query. I nomi dei test descrivono l'effetto osservabile, non la funzione.
"""

from app.models import Cinema
from app.repositories import cinema_repo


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

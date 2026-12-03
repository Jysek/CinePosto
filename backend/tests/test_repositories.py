"""Test unit del layer data-access.

Testiamo direttamente i repository con una session in-memory,
senza far girare FastAPI. Test veloci e mirati.
"""

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import select

from app.models.cinema import Cinema
from app.models.film import Film
from app.models.showing import Showing
from app.repositories import cinema_repo, film_repo, showing_repo

# ============ CinemaRepository ============


def test_upsert_insert_new_cinema(session):
    """upsert crea un cinema se non esiste."""
    data = {
        "slug": "postmodernissimo",
        "name": "PostModernissimo",
        "city": "Perugia",
        "address": "Via del Carmine 4",
        "region": "Umbria",
        "lat": 43.11,
        "lon": 12.39,
    }
    result = cinema_repo.upsert(session, data)
    session.commit()

    assert result.slug == "postmodernissimo"
    assert cinema_repo.get_by_slug(session, "postmodernissimo") is not None


def test_upsert_updates_existing_cinema(session, sample_cinema):
    """upsert aggiorna un cinema se lo slug esiste gia'."""
    data = {
        "slug": sample_cinema.slug,
        "name": "Nome Aggiornato",
        "city": sample_cinema.city,
        "address": "Via Nuova 2",
        "region": sample_cinema.region,
        "lat": sample_cinema.lat,
        "lon": sample_cinema.lon,
    }
    cinema_repo.upsert(session, data)
    session.commit()

    updated = cinema_repo.get_by_slug(session, sample_cinema.slug)
    assert updated.name == "Nome Aggiornato"
    assert updated.address == "Via Nuova 2"


def test_list_all_ordered_by_name(session):
    """list_all restituisce cinema in ordine alfabetico di nome."""
    cinemas = [
        Cinema(slug="uci", name="UCI", city="Perugia", address="A", region="Umbria", lat=1, lon=1),
        Cinema(slug="pmm", name="PostModernissimo", city="Perugia", address="B", region="Umbria", lat=1, lon=1),
        Cinema(slug="ts", name="The Space", city="Corciano", address="C", region="Umbria", lat=1, lon=1),
    ]
    session.add_all(cinemas)
    session.commit()

    result = cinema_repo.list_all(session)
    names = [c.name for c in result]
    assert names == sorted(names)


# ============ FilmRepository — normalize_title ============


@pytest.mark.parametrize(
    "input_title,expected",
    [
        ("Dune", "dune"),
        ("Città Perduta", "citta perduta"),  # rimuove accenti
        ("Ricchi…da morire – Delitti", "ricchi da morire delitti"),  # punteggiatura speciale
        ("  spazi   multipli  ", "spazi multipli"),  # collassa spazi
        ("It's Wonderful!", "it s wonderful"),  # apostrofi
    ],
)
def test_normalize_title(input_title, expected):
    """La normalizzazione produce forme consistenti per dedup."""
    assert film_repo.normalize_title(input_title) == expected


def test_normalize_title_folds_ampersand_to_e():
    """La congiunzione '&' e la parola 'e' producono la stessa chiave naturale.

    UCI scrive "AMORI & INCANTESIMI 2", The Space "Amori e incantesimi 2":
    senza questa regola il backend li considera due film diversi.
    """
    assert film_repo.normalize_title("AMORI & INCANTESIMI 2") == film_repo.normalize_title("Amori e incantesimi 2")


def test_normalize_title_is_case_insensitive():
    """Maiuscole e minuscole non producono due chiavi diverse."""
    assert film_repo.normalize_title("MATRIX") == film_repo.normalize_title("Matrix")


def test_normalize_title_strips_accents_and_punctuation():
    """Accenti e punteggiatura spariscono, le parole restano."""
    assert film_repo.normalize_title("Maigret, l'amore e la morte") == "maigret l amore e la morte"


def test_normalize_title_keeps_trailing_numbers():
    """Le cifre finali restano: un sequel non è il primo film.

    Il taglio delle cifre esiste nello scraper e va verificato in fase 13,
    non replicato qui.
    """
    assert film_repo.normalize_title("Amori e incantesimi 2") != film_repo.normalize_title("Amori e incantesimi")


# ============ FilmRepository — CRUD + search ============


def test_upsert_from_scraper_insert_and_lookup_by_natural_key(session):
    """upsert_from_scraper crea un film e lo si ritrova con la chiave naturale."""
    data = {"title": "Dune", "year": 2021, "director": "Denis Villeneuve"}
    film = film_repo.upsert_from_scraper(session, data)
    session.commit()

    assert film.id is not None
    assert film.title_normalized == "dune"

    found = film_repo.get_by_natural_key(session, "dune", 2021)
    assert found is not None
    assert found.id == film.id


def test_upsert_from_scraper_updates_only_non_null(session):
    """Un secondo upsert con campi null NON sovrascrive i valori esistenti."""
    # 1. Insert iniziale con sinossi
    film_repo.upsert_from_scraper(
        session,
        {
            "title": "Dune",
            "year": 2021,
            "synopsis": "Sinossi vera",
        },
    )
    session.commit()

    # 2. Secondo upsert senza sinossi → non deve cancellarla
    film_repo.upsert_from_scraper(
        session,
        {
            "title": "Dune",
            "year": 2021,
            "director": "Villeneuve",
        },
    )
    session.commit()

    found = film_repo.get_by_natural_key(session, "dune", 2021)
    assert found.synopsis == "Sinossi vera"  # preservata
    assert found.director == "Villeneuve"  # aggiornata


def test_upsert_does_not_replace_full_synopsis_with_shorter_one(session):
    """Una sinossi intera non si perde se l'upsert successivo ne porta una tronca."""
    full = "Sinossi intera " * 20
    truncated = "Sinossi tagliata a metà par..."
    film_repo.upsert_from_scraper(session, {"title": "Naza", "year": 2026, "synopsis": full})
    session.commit()

    film_repo.upsert_from_scraper(session, {"title": "Naza", "year": 2026, "synopsis": truncated})
    session.commit()

    found = film_repo.get_by_natural_key(session, "naza", 2026)
    assert found.synopsis == full


def test_upsert_replaces_truncated_synopsis_with_full_one(session):
    """Una sinossi tronca viene invece aggiornata quando ne arriva una intera."""
    truncated = "Sinossi tagliata a metà par..."
    full = "Sinossi intera " * 20
    film_repo.upsert_from_scraper(session, {"title": "Naza", "year": 2026, "synopsis": truncated})
    session.commit()

    film_repo.upsert_from_scraper(session, {"title": "Naza", "year": 2026, "synopsis": full})
    session.commit()

    found = film_repo.get_by_natural_key(session, "naza", 2026)
    assert found.synopsis == full


def test_upsert_replaces_longer_html_synopsis_with_shorter_plain_text(session):
    """Una sinossi HTML più lunga in caratteri grezzi cede a una plain più corta.

    I tag gonfiano la stringa senza aggiungere trama: il confronto deve vedere il
    testo semplice, altrimenti la riga HTML vecchia vince per sempre.
    """
    html_synopsis = "<p><strong>Sinossi</strong> pulita</p>"  # grezza più lunga, plain "Sinossi pulita"
    plain_synopsis = "Sinossi pulita e completa"  # grezza più corta, plain più lunga
    assert len(html_synopsis) > len(plain_synopsis)
    assert len(plain_synopsis) > len("Sinossi pulita")

    film_repo.upsert_from_scraper(session, {"title": "Naza", "year": 2026, "synopsis": html_synopsis})
    session.commit()

    film_repo.upsert_from_scraper(session, {"title": "Naza", "year": 2026, "synopsis": plain_synopsis})
    session.commit()

    found = film_repo.get_by_natural_key(session, "naza", 2026)
    assert found.synopsis == plain_synopsis


def test_upsert_updates_title_when_the_natural_key_stays_the_same(session):
    """Stessa chiave naturale, forma del titolo diversa: si aggiorna solo il titolo visibile."""
    film_repo.upsert_from_scraper(session, {"title": "MATRIX", "year": 1999})
    session.commit()

    updated = film_repo.upsert_from_scraper(session, {"title": "Matrix", "year": 1999})
    session.commit()

    assert updated.title == "Matrix"
    assert updated.title_normalized == "matrix"  # chiave invariata
    assert updated.year == 1999


def test_upsert_does_not_overwrite_metadata_with_none_or_empty_string(session):
    """`None` e `""` non cancellano i metadati già presenti sulla riga."""
    film_repo.upsert_from_scraper(
        session,
        {"title": "Dune", "year": 2021, "director": "Villeneuve", "synopsis": "Sinossi vera"},
    )
    session.commit()

    film_repo.upsert_from_scraper(
        session,
        {"title": "Dune", "year": 2021, "director": "", "synopsis": "", "poster_url": None},
    )
    session.commit()

    found = film_repo.get_by_natural_key(session, "dune", 2021)
    assert found.director == "Villeneuve"
    assert found.synopsis == "Sinossi vera"
    assert found.poster_url is None  # nessun poster prima, nessun poster dopo


def test_upsert_replaces_price_synopsis_with_a_truncated_real_text(session):
    """Un prezzo in DB non vince contro una descrizione troncata ma di prosa."""
    film_repo.upsert_from_scraper(session, {"title": "Look Back", "year": 2026, "synopsis": "$23"})
    session.commit()

    truncated = "Look Back. Altro meraviglioso film in concorso alla Mostra del Cinema di ..."
    film_repo.upsert_from_scraper(session, {"title": "Look Back", "year": 2026, "synopsis": truncated})
    session.commit()

    found = film_repo.get_by_natural_key(session, "look back", 2026)
    assert found.synopsis == truncated


def test_upsert_clears_a_stale_wikidata_one_liner_when_no_synopsis_arrives(session):
    """Un one-liner già persistito si bonifica anche se la run non porta una trama."""
    film_repo.upsert_from_scraper(
        session,
        {"title": "Dio ride", "year": 2026, "synopsis": "del 2026 diretto da Giovanni Veronesi"},
    )
    session.commit()

    film_repo.upsert_from_scraper(session, {"title": "Dio ride", "year": 2026, "synopsis": None})
    session.commit()

    found = film_repo.get_by_natural_key(session, "dio ride", 2026)
    assert found.synopsis is None


def test_upsert_clears_a_p18_cast_photo_when_no_poster_arrives(session):
    """Un P18 che è una foto di cast/festival non resta come copertina."""
    cast_photo = (
        "https://commons.wikimedia.org/wiki/Special:FilePath/"
        "Paolo Rossi, Giovanni Veronesi at 83rd Venice International Film Festival-32.jpg"
    )
    film_repo.upsert_from_scraper(session, {"title": "Dio ride", "year": 2026, "poster_url": cast_photo})
    session.commit()

    film_repo.upsert_from_scraper(session, {"title": "Dio ride", "year": 2026, "poster_url": None})
    session.commit()

    found = film_repo.get_by_natural_key(session, "dio ride", 2026)
    assert found.poster_url is None


def test_upsert_keeps_a_good_poster_when_no_poster_arrives(session):
    """Un poster TMDb resta quando la run non ne porta uno nuovo."""
    poster = "https://image.tmdb.org/t/p/w500/poster.jpg"
    film_repo.upsert_from_scraper(session, {"title": "Dio ride", "year": 2026, "poster_url": poster})
    session.commit()

    film_repo.upsert_from_scraper(session, {"title": "Dio ride", "year": 2026, "poster_url": None})
    session.commit()

    found = film_repo.get_by_natural_key(session, "dio ride", 2026)
    assert found.poster_url == poster


def test_upsert_does_not_duplicate_when_only_the_year_is_null(session):
    """Un anno NULL nel JSON non crea una seconda riga se il film esiste già con l'anno.

    È la classe di doppioni `AMORI & INCANTESIMI 2`: Wikidata non riconosce il film
    in una run (`year=None`) e lo riconosce in quella dopo (`year=2026`).
    """
    film_repo.upsert_from_scraper(session, {"title": "Amori e incantesimi 2", "year": 2026})
    session.commit()

    film_repo.upsert_from_scraper(session, {"title": "AMORI & INCANTESIMI 2", "year": None})
    session.commit()

    films = list(session.scalars(select(Film)))
    assert len(films) == 1
    assert films[0].year == 2026  # l'anno valorizzato sopravvive, il NULL lo adotta


def test_upsert_fills_missing_year_of_existing_row(session):
    """Se la riga esistente ha l'anno NULL, l'upsert con anno valorizzato lo adotta."""
    film_repo.upsert_from_scraper(session, {"title": "Amori e incantesimi 2", "year": None})
    session.commit()

    film_repo.upsert_from_scraper(session, {"title": "Amori e incantesimi 2", "year": 2026})
    session.commit()

    films = list(session.scalars(select(Film)))
    assert len(films) == 1
    assert films[0].year == 2026


def test_upsert_keeps_remakes_apart_when_the_year_is_unknown(session):
    """Due remake omonimi non si fondono per un anno NULL: il candidato è ambiguo."""
    film_repo.upsert_from_scraper(session, {"title": "Dune", "year": 1984})
    film_repo.upsert_from_scraper(session, {"title": "Dune", "year": 2021})
    session.commit()

    result = film_repo.upsert_from_scraper(session, {"title": "Dune", "year": None})
    session.commit()

    films = list(session.scalars(select(Film)))
    assert len(films) == 3  # nessuna invenzione: l'anno sconosciuto resta una riga a sé
    assert result.year is None


def test_search_by_title_ignora_accenti(session):
    """La ricerca deve trovare 'città' anche cercando 'citta'."""
    film_repo.upsert_from_scraper(session, {"title": "Città Perduta", "year": 2024})
    session.commit()

    result = film_repo.search_by_title(session, "citta")
    assert len(result) == 1
    assert result[0].title == "Città Perduta"


# ============ FilmRepository — ricerca per forma di sala ============


def _add_film_with_display(
    session,
    cinema,
    title: str,
    display_title: str,
    *,
    film_removed: bool = False,
    showing_removed: bool = False,
) -> Film:
    """Film + spettacolo con una forma di sala, per i test della ricerca."""
    film = Film(title=title, title_normalized=film_repo.normalize_title(title), year=2026)
    if film_removed:
        film.removed_at = datetime.now()
    session.add(film)
    session.flush()
    showing = Showing(
        film_id=film.id,
        cinema_slug=cinema.slug,
        date=date.today(),
        times='["20:00"]',
        display_title=display_title,
        display_title_normalized=film_repo.normalize_title(display_title),
    )
    if showing_removed:
        showing.removed_at = datetime.now()
    session.add(showing)
    session.commit()
    return film


def test_search_by_title_finds_film_by_its_display_title(session, sample_cinema):
    """La forma della sala («25MO») trova il film anche se il titolo canonico è un altro."""
    film = _add_film_with_display(session, sample_cinema, "Shrek", "SHREK - 25MO ANNIVERSARIO")

    result = film_repo.search_by_title(session, "25mo")

    assert [f.id for f in result] == [film.id]


def test_search_by_title_keeps_the_canonical_match(session, sample_cinema):
    """La forma di sala non fa perdere il match sul titolo canonico della scheda."""
    film = _add_film_with_display(session, sample_cinema, "Shrek", "SHREK - 25MO ANNIVERSARIO")

    result = film_repo.search_by_title(session, "shrek")

    assert [f.id for f in result] == [film.id]


def test_search_by_title_finds_film_by_the_uci_display_form(session, sample_cinema):
    """«C.A.» (la forma UCI) trova il film; anche il canonico continua a trovarlo."""
    film = _add_film_with_display(session, sample_cinema, "Dune", "Dune C.A.")

    assert [f.id for f in film_repo.search_by_title(session, "C.A.")] == [film.id]
    assert [f.id for f in film_repo.search_by_title(session, "dune")] == [film.id]


def test_search_by_title_hides_a_film_archived_even_if_the_display_title_matches(session, sample_cinema):
    """Un film archiviato non compare, anche se uno spettacolo ha la forma cercata."""
    _add_film_with_display(session, sample_cinema, "Shrek", "SHREK - 25MO ANNIVERSARIO", film_removed=True)

    assert film_repo.search_by_title(session, "25mo") == []


def test_search_by_title_hides_the_form_of_an_archived_showing(session, sample_cinema):
    """Uno spettacolo archiviato non riporta in vita il suo film nella ricerca."""
    _add_film_with_display(session, sample_cinema, "Shrek", "SHREK - 25MO ANNIVERSARIO", showing_removed=True)

    assert film_repo.search_by_title(session, "25mo") == []


def test_list_in_programming(session, sample_film):
    """list_in_programming restituisce film con almeno un showing nel range."""
    # Cinema di test
    c = Cinema(slug="c1", name="C1", city="P", address="A", region="U", lat=1, lon=1)
    session.add(c)
    # Showing di sample_film oggi
    session.add(
        Showing(
            film_id=sample_film.id,
            cinema_slug="c1",
            date=date.today(),
            times='["20:00"]',
        )
    )
    session.commit()

    today = date.today()
    result = film_repo.list_in_programming(session, today, today)
    assert sample_film in result

    # Range che non copre la data → lista vuota
    future = today + timedelta(days=10)
    result2 = film_repo.list_in_programming(session, future, future)
    assert sample_film not in result2


# ============ ShowingRepository ============


def test_showing_upsert_and_joinedload(session, sample_cinema, sample_film):
    """Upsert di uno showing + fetch con eager loading di film e cinema."""
    showing_repo.upsert(
        session,
        {
            "film_id": sample_film.id,
            "cinema_slug": sample_cinema.slug,
            "date": date.today(),
            "times": '["19:30", "22:00"]',
        },
    )
    session.commit()

    result = showing_repo.list_by_date(session, date.today())
    assert len(result) == 1
    s = result[0]
    # Grazie a joinedload, .film e .cinema sono gia' popolati (nessuna nuova query)
    assert s.film.title == sample_film.title
    assert s.cinema.name == sample_cinema.name


def test_count_by_cinema_only_future(session, sample_cinema, sample_film):
    """count_by_cinema conta solo gli spettacoli >= oggi (esclude passati)."""
    yesterday = date.today() - timedelta(days=1)
    tomorrow = date.today() + timedelta(days=1)

    session.add_all(
        [
            Showing(film_id=sample_film.id, cinema_slug=sample_cinema.slug, date=yesterday, times='["20:00"]'),
            Showing(film_id=sample_film.id, cinema_slug=sample_cinema.slug, date=tomorrow, times='["21:00"]'),
        ]
    )
    session.commit()

    count = showing_repo.count_by_cinema(session, sample_cinema.slug)
    assert count == 1  # solo domani, ieri escluso


def test_latest_scraped_at_returns_none_when_no_showings(session):
    """Nessuno spettacolo nel DB → nessun istante di scraping."""
    assert showing_repo.latest_scraped_at(session) is None


def test_latest_scraped_at_returns_the_most_recent_timestamp(session, sample_cinema, sample_film):
    """Più righe → ritorna il timestamp più recente, non l'ultima inserita in ordine."""
    older = datetime.now(UTC).replace(tzinfo=None) - timedelta(hours=48)
    newer = datetime.now(UTC).replace(tzinfo=None) - timedelta(hours=1)
    session.add_all(
        [
            Showing(
                film_id=sample_film.id,
                cinema_slug=sample_cinema.slug,
                date=date.today(),
                times='["20:00"]',
                scraped_at=newer,
            ),
            Showing(
                film_id=sample_film.id,
                cinema_slug=sample_cinema.slug,
                date=date.today() + timedelta(days=1),
                times='["21:00"]',
                scraped_at=older,
            ),
        ]
    )
    session.commit()

    assert showing_repo.latest_scraped_at(session) == newer

"""Test end-to-end degli endpoint HTTP.

Testiamo la catena completa router → service → repo → DB in-memory
con TestClient di FastAPI. Ogni test parte da un DB pulito.
"""

from datetime import UTC, date, datetime, timedelta
import logging

from app.config import get_settings
from app.models.cinema import Cinema
from app.models.film import Film
from app.models.showing import Showing
from app.repositories import dataset_meta_repo
from app.repositories.film_repo import normalize_title

# ============ /health ============


def test_health_returns_ok(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


# ============ /api/v1/cinema ============


def test_list_cinemas_empty(client):
    """Nessun cinema in DB → lista vuota, non errore."""
    resp = client.get("/api/v1/cinema")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_cinemas_with_data(client, session):
    """Con 2 cinema in DB → ritorna 2 cinema ordinati per nome."""
    session.add_all(
        [
            Cinema(slug="uci", name="UCI", city="Perugia", address="A", region="Umbria", lat=1, lon=1),
            Cinema(slug="pmm", name="PostModernissimo", city="Perugia", address="B", region="Umbria", lat=1, lon=1),
        ]
    )
    session.commit()

    resp = client.get("/api/v1/cinema")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 2
    # Ordine alfabetico
    assert body[0]["name"] == "PostModernissimo"
    assert body[1]["name"] == "UCI"
    # Filtraggio degli attributi: no relazioni, no id interni SQLAlchemy
    assert "showings" not in body[0]


def test_get_cinema_by_slug_returns_with_count(client, sample_cinema):
    resp = client.get(f"/api/v1/cinema/{sample_cinema.slug}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["slug"] == sample_cinema.slug
    assert body["showings_count"] == 0  # nessun showing associato


def test_get_cinema_not_found(client):
    """Slug inesistente → 404."""
    resp = client.get("/api/v1/cinema/non-esiste")
    assert resp.status_code == 404
    assert "non trovato" in resp.json()["detail"].lower()


# ============ /api/v1/film ============


def test_films_today_empty(client):
    resp = client.get("/api/v1/film/oggi")
    assert resp.status_code == 200
    assert resp.json() == []


def test_get_film_detail_not_found(client):
    resp = client.get("/api/v1/film/9999")
    assert resp.status_code == 404


def test_get_film_detail_returns_detail_schema(client, session, sample_film, sample_cinema):
    """Il dettaglio film include il campo showings (denormalizzato)."""
    session.add(
        Showing(
            film_id=sample_film.id,
            cinema_slug=sample_cinema.slug,
            date=date.today(),
            times='["20:00"]',
        )
    )
    session.commit()

    resp = client.get(f"/api/v1/film/{sample_film.id}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == sample_film.id
    assert body["title"] == sample_film.title
    assert "synopsis" in body  # campo di FilmDetail
    assert "showings" in body
    assert len(body["showings"]) == 1
    # times deve essere una lista di stringhe (il validator ha parsato la stringa JSON)
    assert body["showings"][0]["times"] == ["20:00"]


def test_film_detail_showings_carry_cinema_and_omit_film(client, session, sample_film, sample_cinema):
    """Ogni spettacolo porta il cinema; il film non si ripete, è già il padre.

    Il client raggruppa gli orari per sala: senza `cinema` dovrebbe interrogare
    ogni cinema; con il film annidato la stessa scheda tornerebbe N volte.
    """
    session.add(
        Showing(
            film_id=sample_film.id,
            cinema_slug=sample_cinema.slug,
            date=date.today(),
            times='["20:00"]',
        )
    )
    session.commit()

    body = client.get(f"/api/v1/film/{sample_film.id}").json()

    assert len(body["showings"]) == 1
    assert body["showings"][0]["cinema"]["slug"] == sample_cinema.slug
    assert "film" not in body["showings"][0]


# ============ Titolo per sala (`display_title`) ============

DISPLAY_FORM = "SHREK - 25MO ANNIVERSARIO"


def _showing_with_display(session, cinema, film, display_title: str | None) -> Showing:
    """Spettacolo con (o senza) la forma pubblicata dalla sala."""
    showing = Showing(
        film_id=film.id,
        cinema_slug=cinema.slug,
        date=date.today(),
        times='["20:00"]',
        display_title=display_title,
        display_title_normalized=normalize_title(display_title) if display_title else None,
    )
    session.add(showing)
    session.commit()
    return showing


def test_film_detail_showings_expose_display_title(client, session, sample_film, sample_cinema):
    """/film/{id} porta la forma della sala su ogni showing; il titolo del film resta canonico."""
    _showing_with_display(session, sample_cinema, sample_film, DISPLAY_FORM)

    body = client.get(f"/api/v1/film/{sample_film.id}").json()

    assert body["title"] == sample_film.title
    assert body["showings"][0]["display_title"] == DISPLAY_FORM


def test_showings_endpoint_exposes_display_title(client, session, sample_film, sample_cinema):
    """/showings espone `display_title` accanto al film canonico annidato."""
    _showing_with_display(session, sample_cinema, sample_film, DISPLAY_FORM)

    body = client.get("/api/v1/showings", params={"date": date.today().isoformat()}).json()

    assert len(body) == 1
    assert body[0]["film"]["title"] == sample_film.title
    assert body[0]["display_title"] == DISPLAY_FORM


def test_display_title_is_null_when_it_matches_the_canonical_title(client, session, sample_film, sample_cinema):
    """Forma uguale al canonico → il campo è presente ma `null`: il client ripiega sul titolo."""
    _showing_with_display(session, sample_cinema, sample_film, None)

    body = client.get(f"/api/v1/film/{sample_film.id}").json()

    assert body["showings"][0]["display_title"] is None


# ============ /api/v1/showings ============


def test_showings_range_returns_showings_of_every_cinema_in_window(client, session, sample_cinema, sample_film):
    """Il range è l'unione delle programmazioni: la finestra taglia, non la sala.

    Due cinema, due film, una data dentro la finestra di default e una fuori:
    la Home deve vedere entrambe le sale in una sola chiamata.
    """
    other_cinema = Cinema(
        slug="altro-cinema",
        name="Altro Cinema",
        city="Terni",
        address="Via Altro 2",
        region="Umbria",
        lat=42.56,
        lon=12.64,
    )
    other_film = Film(title="Altro Film", title_normalized="altro film", year=2026)
    session.add_all([other_cinema, other_film])
    session.commit()
    session.refresh(other_film)

    today = date.today()
    inside = today + timedelta(days=3)
    outside = today + timedelta(days=30)  # oltre gli 8 giorni della finestra
    session.add_all(
        [
            Showing(film_id=sample_film.id, cinema_slug=sample_cinema.slug, date=inside, times='["18:00"]'),
            Showing(film_id=other_film.id, cinema_slug=other_cinema.slug, date=inside, times='["21:00"]'),
            Showing(film_id=other_film.id, cinema_slug=other_cinema.slug, date=outside, times='["22:00"]'),
        ]
    )
    session.commit()

    resp = client.get("/api/v1/showings")

    assert resp.status_code == 200
    body = resp.json()
    assert {(s["cinema"]["slug"], s["date"]) for s in body} == {
        (sample_cinema.slug, inside.isoformat()),
        (other_cinema.slug, inside.isoformat()),
    }
    # Il range esplicito della stessa finestra deve dare la stessa risposta.
    explicit = client.get(
        "/api/v1/showings",
        params={
            "date_from": today.isoformat(),
            "date_to": (today + timedelta(days=7)).isoformat(),
        },
    )
    assert explicit.json() == body


def test_showings_single_date_returns_only_that_date_and_wins_over_range(client, session, sample_cinema, sample_film):
    """`date` singola resta invariata e, se arriva anche un range, decide lei."""
    today = date.today()
    later = today + timedelta(days=2)
    session.add_all(
        [
            Showing(film_id=sample_film.id, cinema_slug=sample_cinema.slug, date=today, times='["20:00"]'),
            Showing(film_id=sample_film.id, cinema_slug=sample_cinema.slug, date=later, times='["21:30"]'),
        ]
    )
    session.commit()

    body = client.get(
        "/api/v1/showings",
        params={
            "date": today.isoformat(),
            "date_from": today.isoformat(),
            "date_to": later.isoformat(),
        },
    ).json()

    assert [s["date"] for s in body] == [today.isoformat()]


def test_showings_inverted_range_returns_422(client):
    """Range invertito = errore della richiesta, non lista vuota silenziosa."""
    today = date.today()
    resp = client.get(
        "/api/v1/showings",
        params={
            "date_from": (today + timedelta(days=7)).isoformat(),
            "date_to": today.isoformat(),
        },
    )

    assert resp.status_code == 422
    assert "date_from" in resp.json()["detail"]


# ============ /api/v1/cinema/{slug}/showings ============


def test_cinema_showings_inverted_range_returns_422(client, sample_cinema):
    """Anche la programmazione di una sala rifiuta un range invertito."""
    today = date.today()
    resp = client.get(
        f"/api/v1/cinema/{sample_cinema.slug}/showings",
        params={
            "date_from": (today + timedelta(days=7)).isoformat(),
            "date_to": today.isoformat(),
        },
    )

    assert resp.status_code == 422
    assert "date_from" in resp.json()["detail"]


def test_cinema_showings_returns_404_before_validating_the_range(client):
    """Slug sbagliato e range invertito insieme: vince il 404.

    L'ordine conta: uno slug inesistente è una risorsa mancante, non una
    richiesta malformata, e non deve diventare un 422 per via del range.
    """
    today = date.today()
    resp = client.get(
        "/api/v1/cinema/non-esiste/showings",
        params={
            "date_from": (today + timedelta(days=7)).isoformat(),
            "date_to": today.isoformat(),
        },
    )

    assert resp.status_code == 404
    assert "non trovato" in resp.json()["detail"].lower()


# ============ /api/v1/film/search ============


def test_search_requires_min_2_chars(client):
    """Query di 1 carattere → 422 Unprocessable (validazione FastAPI)."""
    resp = client.get("/api/v1/film/search?q=a")
    assert resp.status_code == 422


def test_search_returns_matching_films(client, session):
    """Ricerca case-insensitive con normalizzazione accenti."""
    session.add_all(
        [
            Film(title="Dune", title_normalized="dune", year=2021),
            Film(title="Città Perduta", title_normalized="citta perduta", year=2024),
        ]
    )
    session.commit()

    resp = client.get("/api/v1/film/search?q=citta")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body) == 1
    assert body[0]["title"] == "Città Perduta"


# ============ /api/v1/admin/reimport ============


def test_admin_reimport_requires_token(client):
    """Senza header X-Admin-Token → 422."""
    resp = client.post("/api/v1/admin/reimport")
    assert resp.status_code == 422


def test_admin_reimport_rejects_wrong_token(client):
    resp = client.post(
        "/api/v1/admin/reimport",
        headers={"X-Admin-Token": "token-sbagliato"},
    )
    assert resp.status_code == 403


# ============ /api/v1/dataset ============


# SQLite scrive `scraped_at` come datetime naive in UTC: i test lo simulano
# esplicitamente, per non dipendere dall'orologio del server.
def _naive_utc(hours_ago: int = 0) -> datetime:
    return datetime.now(UTC).replace(tzinfo=None) - timedelta(hours=hours_ago)


def _add_showing(session, cinema, film, scraped_at: datetime, day_offset: int = 0) -> Showing:
    showing = Showing(
        film_id=film.id,
        cinema_slug=cinema.slug,
        # day_offset diverso per riga: UNIQUE(film_id, cinema_slug, date)
        date=date.today() + timedelta(days=day_offset),
        times='["20:00"]',
        scraped_at=scraped_at,
    )
    session.add(showing)
    session.commit()
    return showing


def _set_generated_at(session, generated_at: datetime) -> None:
    """Scrive la meta come fa il seed: e' la fonte della freschezza."""
    dataset_meta_repo.upsert_generated_at(session, generated_at)
    session.commit()


def test_dataset_info_is_public_and_returns_counts(client, session, sample_cinema, sample_film):
    """GET /dataset senza token → 200 e conteggi coerenti con le righe inserite."""
    _add_showing(session, sample_cinema, sample_film, _naive_utc(), day_offset=0)
    _add_showing(session, sample_cinema, sample_film, _naive_utc(), day_offset=1)

    resp = client.get("/api/v1/dataset")  # nessun header X-Admin-Token
    assert resp.status_code == 200
    body = resp.json()
    assert body["showings"] == 2
    assert body["cinemas"] == 1


def test_dataset_info_is_not_stale_when_scraped_recently(client, session, sample_cinema, sample_film):
    """Dato appena inserito → is_stale False e timestamp in ISO con offset UTC."""
    _add_showing(session, sample_cinema, sample_film, _naive_utc())

    body = client.get("/api/v1/dataset").json()
    assert body["is_stale"] is False
    assert body["age_hours"] < 1
    # Offset esplicito: `new Date(iso)` in JS converte da solo nell'ora locale.
    assert body["latest_scraped_at"].endswith("+00:00")


def test_dataset_info_is_stale_when_older_than_threshold(client, session, sample_cinema, sample_film):
    """Scraping di 48 h fa → oltre la soglia → is_stale True."""
    _add_showing(session, sample_cinema, sample_film, _naive_utc(hours_ago=48))

    body = client.get("/api/v1/dataset").json()
    assert body["is_stale"] is True
    assert body["age_hours"] > body["stale_after_hours"]


def test_dataset_info_is_stale_on_empty_database(client):
    """DB vuoto → stale senza errore: 'nessun dato' è uno stato legittimo, non un 500."""
    resp = client.get("/api/v1/dataset")
    assert resp.status_code == 200
    body = resp.json()
    assert body["is_stale"] is True
    assert body["latest_scraped_at"] is None
    assert body["age_hours"] is None
    assert body["showings"] == 0
    assert body["cinemas"] == 0
    assert body["sources"] == []


def test_dataset_info_reports_the_configured_threshold(client):
    """La soglia nella risposta è quella di Settings, non un numero cablato nel router."""
    body = client.get("/api/v1/dataset").json()
    assert body["stale_after_hours"] == get_settings().dataset_stale_after_hours


def test_dataset_info_is_not_stale_when_run_inserted_no_new_showings(client, session, sample_cinema, sample_film):
    """Run che non inserisce righe nuove: showings di 10 giorni fa, run di adesso.

    L'istante che conta è quello della run: le righe non vengono reinserite perché
    il palinsesto non è cambiato, quindi `scraped_at` resta vecchio e non è la fonte.
    """
    _add_showing(session, sample_cinema, sample_film, _naive_utc(hours_ago=240), day_offset=0)
    _add_showing(session, sample_cinema, sample_film, _naive_utc(hours_ago=240), day_offset=1)
    _set_generated_at(session, _naive_utc())

    body = client.get("/api/v1/dataset").json()
    assert body["is_stale"] is False
    assert body["age_hours"] < 1


def test_dataset_info_is_stale_when_seeded_from_old_json(client, session, sample_cinema, sample_film):
    """Seed su JSON vecchi: righe appena inserite, ma la run è di 48 h fa → stale."""
    _add_showing(session, sample_cinema, sample_film, _naive_utc())
    _set_generated_at(session, _naive_utc(hours_ago=48))

    body = client.get("/api/v1/dataset").json()
    assert body["is_stale"] is True
    assert body["age_hours"] > body["stale_after_hours"]


def test_dataset_info_falls_back_to_max_scraped_at_without_meta(client, session, sample_cinema, sample_film, caplog):
    """Senza meta (DB seedato prima della tabella) resta la semantica di prima: max(scraped_at)."""
    _add_showing(session, sample_cinema, sample_film, _naive_utc(hours_ago=48), day_offset=0)
    newest = _naive_utc(hours_ago=2)
    _add_showing(session, sample_cinema, sample_film, newest, day_offset=1)

    with caplog.at_level(logging.WARNING, logger="app.services.dataset_service"):
        body = client.get("/api/v1/dataset").json()

    assert body["latest_scraped_at"] == newest.replace(tzinfo=UTC).isoformat()
    assert body["is_stale"] is False
    # Il ponte non e' silenzioso: chi guarda i log deve sapere che la fonte e' l'insert.
    assert "fallback su max(Showing.scraped_at)" in caplog.text


def test_admin_dataset_info_uses_the_same_source_and_format(client, session, sample_cinema, sample_film):
    """L'admin legge la run come l'API pubblica e restituisce lo stesso ISO con offset."""
    _add_showing(session, sample_cinema, sample_film, _naive_utc(hours_ago=240))
    _set_generated_at(session, _naive_utc())

    resp = client.get("/api/v1/admin/dataset-info", headers={"X-Admin-Token": get_settings().admin_token})

    assert resp.status_code == 200
    body = resp.json()
    assert body["latest_scraped_at"].endswith("+00:00")
    assert body["showings"] == 1


# ============ /api/v1/dataset — conteggi per sala ============


def _add_cinema(session, slug: str, name: str) -> Cinema:
    cinema = Cinema(
        slug=slug,
        name=name,
        city="Perugia",
        address="Via Test 2",
        region="Umbria",
        lat=43.12,
        lon=12.40,
    )
    session.add(cinema)
    session.commit()
    return cinema


def test_dataset_info_lists_the_silent_cinema_with_zero_showings(client, session, sample_cinema, sample_film):
    """Due sale, una senza spettacoli: `sources` ha due voci ordinate per nome, la muta a 0."""
    _add_cinema(session, "cinema-muto", "Cinema Muto")
    _add_showing(session, sample_cinema, sample_film, _naive_utc())

    body = client.get("/api/v1/dataset").json()

    assert body["cinemas"] == 2
    assert body["sources"] == [
        {"slug": "cinema-muto", "name": "Cinema Muto", "showings": 0},
        {"slug": "test-cinema", "name": "Test Cinema", "showings": 1},
    ]


def test_dataset_info_counts_showings_for_each_cinema(client, session, sample_cinema, sample_film):
    """I conteggi per sala sono i propri, non il totale del DB ripetuto su ogni voce."""
    secondo = _add_cinema(session, "secondo-cinema", "Secondo Cinema")
    _add_showing(session, sample_cinema, sample_film, _naive_utc(), day_offset=0)
    _add_showing(session, secondo, sample_film, _naive_utc(), day_offset=0)
    _add_showing(session, secondo, sample_film, _naive_utc(), day_offset=1)

    body = client.get("/api/v1/dataset").json()

    per_cinema = {source["slug"]: source["showings"] for source in body["sources"]}
    assert per_cinema == {"secondo-cinema": 2, "test-cinema": 1}
    assert body["showings"] == 3


def test_dataset_info_does_not_count_archived_showings_in_sources(client, session, sample_cinema, sample_film):
    """Uno spettacolo archiviato resta nel totale storico ma non conta per la sala."""
    showing = _add_showing(session, sample_cinema, sample_film, _naive_utc())
    showing.removed_at = _naive_utc()
    session.commit()

    body = client.get("/api/v1/dataset").json()

    assert body["sources"] == [{"slug": "test-cinema", "name": "Test Cinema", "showings": 0}]
    # `showings` continua a essere il conteggio totale del DB, archiviate incluse.
    assert body["showings"] == 1


def test_admin_dataset_info_agrees_with_the_public_counts(client, session, sample_cinema, sample_film):
    """L'admin e il dataset pubblico dichiarano gli stessi conteggi, sala muta inclusa."""
    _add_cinema(session, "cinema-muto", "Cinema Muto")
    _add_showing(session, sample_cinema, sample_film, _naive_utc())

    public = client.get("/api/v1/dataset").json()
    admin = client.get("/api/v1/admin/dataset-info", headers={"X-Admin-Token": get_settings().admin_token}).json()

    assert admin["cinemas"] == public["cinemas"] == 2
    assert admin["showings"] == public["showings"] == 1
    assert admin["latest_scraped_at"] == public["latest_scraped_at"]
    assert len(public["sources"]) == admin["cinemas"]

"""Data access layer: query su Showing (spettacoli)."""

from datetime import date as date_type
from datetime import datetime
from typing import NamedTuple

from sqlalchemy import ColumnElement, and_, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.cinema import Cinema
from app.models.film import Film
from app.models.showing import Showing


class CinemaShowings(NamedTuple):
    """Spettacoli attivi di una sala: slug, nome e conteggio."""

    slug: str
    name: str
    showings: int


class ShowingsPage(NamedTuple):
    """Pagina di spettacoli: righe della pagina e totale che soddisfa i filtri."""

    items: list[Showing]
    total: int


def _active_only() -> tuple[ColumnElement[bool], ...]:
    """Condizioni di visibilità condivise dalle letture pubbliche.

    Uno spettacolo conta solo se è attivo (non archiviato) **e** il suo film è
    attivo: gli showings di un film archiviato non devono comparire, nemmeno
    quelli fuori finestra che l'archiviazione non tocca perché sono storia.
    """
    return (Showing.removed_at.is_(None), Showing.film.has(Film.removed_at.is_(None)))


def get_by_id(db: Session, showing_id: int) -> Showing | None:
    """Ritorna lo spettacolo con la PK data, o None se non esiste."""
    return db.get(Showing, showing_id)


def list_by_date(db: Session, target_date: date_type) -> list[Showing]:
    """Tutti gli spettacoli di una data specifica, con Film e Cinema pre-caricati.
    Il `joinedload` evita il classico problema N+1: senza, l'ORM farebbe
    1 query per la lista + N query per caricare cinema e film di ognuno.
    Con joinedload → 1 query JOIN sola.
    """
    stmt = (
        select(Showing)
        .options(joinedload(Showing.film), joinedload(Showing.cinema))
        .where(*_active_only(), Showing.date == target_date)
        .order_by(Showing.date)
    )
    return list(db.scalars(stmt))


def list_by_date_range(db: Session, date_from: date_type, date_to: date_type) -> list[Showing]:
    """Spettacoli nel range di date (estremi inclusi), con Film e Cinema pre-caricati."""
    stmt = (
        select(Showing)
        .options(joinedload(Showing.film), joinedload(Showing.cinema))
        .where(*_active_only(), Showing.date >= date_from, Showing.date <= date_to)
        .order_by(Showing.date)
    )
    return list(db.scalars(stmt))


def list_by_cinema_in_range(db: Session, cinema_slug: str, date_from: date_type, date_to: date_type) -> list[Showing]:
    """Programmazione di un singolo cinema nel range di date (estremi inclusi).

    Eager loading del solo Film: il Cinema è già noto al chiamante (è il filtro).
    """
    stmt = (
        select(Showing)
        .options(joinedload(Showing.film))  # solo film, cinema noto
        .where(
            *_active_only(),
            Showing.cinema_slug == cinema_slug,
            Showing.date >= date_from,
            Showing.date <= date_to,
        )
        .order_by(Showing.date)
    )
    return list(db.scalars(stmt))


def list_by_film(db: Session, film_id: int, from_date: date_type) -> list[Showing]:
    """Prossimi spettacoli di un dato film a partire da una data. Include cinema."""
    stmt = (
        select(Showing)
        .options(joinedload(Showing.cinema))
        .where(*_active_only(), Showing.film_id == film_id, Showing.date >= from_date)
        .order_by(Showing.date)
    )
    return list(db.scalars(stmt))


def _page_conditions(
    date_from: date_type,
    date_to: date_type,
    *,
    city: str | None,
    region: str | None,
    cinema_slug: str | None,
) -> tuple[ColumnElement[bool], ...]:
    """Filtri condivisi da items e count: se divergono, il totale mente."""
    conditions: list[ColumnElement[bool]] = [
        *_active_only(),
        Showing.date >= date_from,
        Showing.date <= date_to,
    ]
    if cinema_slug:
        conditions.append(Showing.cinema_slug == cinema_slug)
    if city:
        conditions.append(func.lower(func.trim(Cinema.city)) == city.strip().lower())
    if region:
        conditions.append(func.lower(func.trim(Cinema.region)) == region.strip().lower())
    return tuple(conditions)


def list_page(
    db: Session,
    date_from: date_type,
    date_to: date_type,
    *,
    city: str | None = None,
    region: str | None = None,
    cinema_slug: str | None = None,
    limit: int,
    offset: int,
) -> ShowingsPage:
    """Pagina di spettacoli attivi nel range, filtrati per città, regione o sala.

    `limit`/`offset` tagliano solo gli items: il totale si conta con gli stessi
    filtri e lo stesso join, quindi non dipende dalla pagina richiesta. L'ordine
    e' stabile (`date`, nome cinema, id) per non duplicare o saltare righe tra
    una pagina e la successiva.
    """
    conditions = _page_conditions(date_from, date_to, city=city, region=region, cinema_slug=cinema_slug)

    items_stmt = (
        select(Showing)
        .join(Cinema, Showing.cinema_slug == Cinema.slug)
        .options(joinedload(Showing.film), joinedload(Showing.cinema))
        .where(*conditions)
        .order_by(Showing.date, Cinema.name, Showing.id)
        .limit(limit)
        .offset(offset)
    )
    items = list(db.scalars(items_stmt))

    total_stmt = (
        select(func.count()).select_from(Showing).join(Cinema, Showing.cinema_slug == Cinema.slug).where(*conditions)
    )
    total = db.scalar(total_stmt) or 0
    return ShowingsPage(items=items, total=total)


def count_by_cinema(db: Session, cinema_slug: str) -> int:
    """Numero di spettacoli attivi (futuri) per un cinema. Usato in CinemaWithCount."""
    # COUNT eseguito dal DB: evita di caricare tutte le righe solo per contarle
    stmt = (
        select(func.count())
        .select_from(Showing)
        .where(
            *_active_only(),
            Showing.cinema_slug == cinema_slug,
            Showing.date >= date_type.today(),
        )
    )
    return db.scalar(stmt)


def count_active_in_window(db: Session, cinema_slug: str, date_from: date_type, date_to: date_type) -> int:
    """Showings non archiviati del cinema nella finestra. Serve alla guardia del seed.

    Conta solo gli attivi: sono le sole righe che l'archiviazione potrebbe toccare,
    quindi sono il denominatore onesto del ratio importati/esistenti.
    """
    stmt = (
        select(func.count())
        .select_from(Showing)
        .where(
            Showing.cinema_slug == cinema_slug,
            Showing.date >= date_from,
            Showing.date <= date_to,
            Showing.removed_at.is_(None),
        )
    )
    return db.scalar(stmt)


def count_all(db: Session) -> int:
    """Numero totale di spettacoli nel DB (usato dal riepilogo pubblico del dataset)."""
    return db.scalar(select(func.count()).select_from(Showing))


def count_active_by_cinema(db: Session) -> list[CinemaShowings]:
    """Spettacoli attivi per sala, **incluse le sale a zero**, con una sola query.

    Il LEFT JOIN parte da Cinema, non da Showing: una sala muta deve comparire con
    `showings = 0`, altrimenti non si distingue da una sala assente e la sentinella
    sui conteggi non ha niente da guardare. Il conteggio è quello di `_active_only`,
    gli stessi spettacoli che le API pubbliche mostrano.
    """
    stmt = (
        select(Cinema.slug, Cinema.name, func.count(Showing.id))
        .select_from(Cinema)
        .outerjoin(Showing, and_(Showing.cinema_slug == Cinema.slug, *_active_only()))
        .group_by(Cinema.slug, Cinema.name)
        .order_by(Cinema.name)
    )
    return [CinemaShowings(slug, name, count) for slug, name, count in db.execute(stmt)]


def latest_scraped_at(db: Session) -> datetime | None:
    """Ultimo istante di scraping registrato (None se il DB è vuoto).

    `Showing.scraped_at` ha `server_default=func.now()`: SQLite lo scrive in UTC.
    Qui NON si converte: il fuso si gestisce al confine (service/API).
    """
    return db.scalar(select(func.max(Showing.scraped_at)))


def upsert(db: Session, data: dict) -> Showing:
    """Insert or update per Showing. Usato dal seed.
    UNIQUE key = (film_id, cinema_slug, date).
    """
    stmt = select(Showing).where(
        Showing.film_id == data["film_id"],
        Showing.cinema_slug == data["cinema_slug"],
        Showing.date == data["date"],
    )
    showing = db.scalars(stmt).one_or_none()

    if showing is None:
        showing = Showing(**data)
        db.add(showing)
    else:
        # Aggiorna orari, lingua, sala, url e titolo di sala — questi cambiano tra
        # scraping. `display_title` segue la regola «assenza → NULL»: il seed passa
        # sempre la chiave, così una forma sparita dai JSON non resta appesa.
        for key in ("times", "language", "screen", "buy_url", "display_title", "display_title_normalized"):
            if key in data:
                setattr(showing, key, data[key])

    db.flush()
    return showing


def archive_not_in(
    db: Session,
    cinema_slug: str,
    date_from: date_type,
    date_to: date_type,
    keep_keys: set[tuple[int, date_type]],
) -> int:
    """Archivia gli showings del cinema nella finestra non presenti fra quelli importati.

    `keep_keys` sono le coppie (film_id, date) arrivate dai JSON; tutto ciò che
    nella finestra non è fra quelle è un residuo di run passate e si archivia
    (`removed_at = now`, soft delete — mai DELETE). Fuori finestra non si tocca
    nulla: sono storia.
    """
    rows = list(
        db.scalars(
            select(Showing).where(
                Showing.cinema_slug == cinema_slug,
                Showing.date >= date_from,
                Showing.date <= date_to,
                Showing.removed_at.is_(None),
            )
        )
    )
    archived = 0
    for showing in rows:
        if (showing.film_id, showing.date) not in keep_keys:
            showing.removed_at = func.now()
            archived += 1
    return archived


def reactivate_in(
    db: Session,
    cinema_slug: str,
    date_from: date_type,
    date_to: date_type,
    keep_keys: set[tuple[int, date_type]],
) -> int:
    """Riattiva gli showings archiviati che ricompaiono fra quelli importati.

    `removed_at` torna NULL: lo spettacolo torna in programmazione con i suoi dati.
    """
    rows = list(
        db.scalars(
            select(Showing).where(
                Showing.cinema_slug == cinema_slug,
                Showing.date >= date_from,
                Showing.date <= date_to,
                Showing.removed_at.is_not(None),
            )
        )
    )
    reactivated = 0
    for showing in rows:
        if (showing.film_id, showing.date) in keep_keys:
            showing.removed_at = None
            reactivated += 1
    return reactivated

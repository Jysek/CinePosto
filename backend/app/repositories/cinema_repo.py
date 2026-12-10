"""Data access layer: query su Cinema. SOLO query, niente logica business."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.cinema import Cinema


def get_by_slug(db: Session, slug: str) -> Cinema | None:
    """Ritorna il cinema col dato slug, o None se non esiste."""
    return db.scalars(select(Cinema).where(Cinema.slug == slug)).one_or_none()


def list_all(db: Session) -> list[Cinema]:
    """Ritorna tutti i cinema, ordinati per nome."""
    return list(db.scalars(select(Cinema).order_by(Cinema.name)))


def list_filtered(
    db: Session,
    *,
    region: str | None = None,
    province: str | None = None,
    query: str | None = None,
) -> list[Cinema]:
    """Cinema filtrati per regione, provincia e ricerca su nome o città.

    Confronti case-insensitive sui valori trimmatti: DB e parametro possono
    arrivare con spazi e maiuscole diverse (es. "Perugia " / "perugia").
    `query` cerca una sottostringa in nome O città. L'ordinamento e' stabile:
    `name` da solo non basta, due sale possono chiamarsi allo stesso modo.
    """
    stmt = select(Cinema)
    if region:
        stmt = stmt.where(func.lower(func.trim(Cinema.region)) == region.strip().lower())
    if province:
        stmt = stmt.where(func.lower(func.trim(Cinema.province)) == province.strip().lower())
    if query:
        pattern = f"%{query.strip().lower()}%"
        stmt = stmt.where(
            or_(
                func.lower(func.trim(Cinema.name)).like(pattern),
                func.lower(func.trim(Cinema.city)).like(pattern),
            )
        )
    return list(db.scalars(stmt.order_by(Cinema.name, Cinema.slug)))


def count_all(db: Session) -> int:
    """Numero totale di cinema nel DB (usato dal riepilogo pubblico del dataset)."""
    return db.scalar(select(func.count()).select_from(Cinema))


def upsert(db: Session, data: dict) -> Cinema:
    """Insert-or-update: se esiste il cinema con quel slug lo aggiorna, altrimenti lo crea. Usato dal seed_from_json."""
    slug = data["slug"]
    cinema = get_by_slug(db, slug)

    if cinema is None:
        # Non esiste → INSERT
        cinema = Cinema(**data)
        db.add(cinema)
    else:
        # Esiste → UPDATE dei campi (tranne slug che è PK)
        for key, value in data.items():
            if key != "slug":
                setattr(cinema, key, value)

    db.flush()  # forza l'esecuzione della query SENZA fare commit
    return cinema

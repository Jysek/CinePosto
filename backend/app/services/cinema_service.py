"""Business logic per Cinema.
I service orchestrano i repository; NON toccano direttamente il DB.
Restituiscono oggetti Model (o tuple), NON schemi Pydantic (quello lo fa il
router).
"""

from sqlalchemy.orm import Session

from app.config import CINEMAS_DEFAULT_LIMIT
from app.models.cinema import Cinema
from app.repositories import cinema_repo, showing_repo


def list_cinemas(
    db: Session,
    *,
    region: str | None = None,
    province: str | None = None,
    query: str | None = None,
    limit: int = CINEMAS_DEFAULT_LIMIT,
    offset: int = 0,
) -> tuple[list[Cinema], int]:
    """Cinema filtrati (regione, provincia, ricerca) e totale che soddisfa i filtri.

    Il default del limite vive qui, non nel router: l'endpoint non calcola il
    totale e non conosce la regola di paginazione. Il totale non dipende da
    `limit`/`offset` e usa le stesse condizioni della lista.
    """
    items = cinema_repo.list_filtered(
        db,
        region=region,
        province=province,
        query=query,
        limit=limit,
        offset=offset,
    )
    total = cinema_repo.count_filtered(db, region=region, province=province, query=query)
    return items, total


def get_cinema(db: Session, slug: str) -> Cinema | None:
    """Ritorna un cinema per slug, o None se non trovato."""
    return cinema_repo.get_by_slug(db, slug)


def get_cinema_with_count(db: Session, slug: str) -> tuple[Cinema, int] | None:
    """Cinema + numero di spettacoli futuri.
    Usato dall'endpoint dettaglio; il router poi costruisce lo schema
    `CinemaWithCount` combinando i due.
    """
    cinema = cinema_repo.get_by_slug(db, slug)
    if cinema is None:
        return None
    count = showing_repo.count_by_cinema(db, slug)
    return cinema, count

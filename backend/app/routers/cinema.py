"""Endpoint REST per Cinema."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.config import CINEMAS_DEFAULT_LIMIT, CINEMAS_MAX_LIMIT
from app.database import get_db
from app.schemas import CinemaOut, CinemaWithCount, ShowingDetail
from app.services import cinema_service, showing_service

router = APIRouter(prefix="/cinema", tags=["cinema"])


@router.get("", response_model=list[CinemaOut])
def list_cinemas(
    response: Response,
    region: str | None = Query(None, description="Regione della sala (es. Lazio), case-insensitive."),
    province: str | None = Query(None, description="Provincia della sala (es. Perugia), case-insensitive."),
    q: str | None = Query(None, min_length=2, max_length=80, description="Ricerca in nome o città."),
    limit: int = Query(CINEMAS_DEFAULT_LIMIT, ge=1, le=CINEMAS_MAX_LIMIT, description="Righe nella pagina."),
    offset: int = Query(0, ge=0, description="Righe da saltare prima della pagina."),
    db: Session = Depends(get_db),
):
    """Lista dei cinema, filtrata e paginata, ordinata per nome.

    Il totale che soddisfa i filtri arriva nell'header `X-Total-Count`,
    indipendente da `limit`/`offset`. Una città o regione senza cinema è una
    lista vuota con totale 0, non un 404.
    """
    items, total = cinema_service.list_cinemas(
        db,
        region=region,
        province=province,
        query=q,
        limit=limit,
        offset=offset,
    )
    response.headers["X-Total-Count"] = str(total)
    return items


@router.get("/{slug}", response_model=CinemaWithCount)
def get_cinema(slug: str, db: Session = Depends(get_db)):
    """Dettaglio cinema + conteggio spettacoli futuri."""
    result = cinema_service.get_cinema_with_count(db, slug)
    if result is None:
        raise HTTPException(status_code=404, detail="Cinema non trovato")
    cinema, count = result
    # Ricostruiamo lo schema combinando l'oggetto SQLAlchemy + il count calcolato.
    return CinemaWithCount(**cinema.__dict__, showings_count=count)


@router.get("/{slug}/showings", response_model=list[ShowingDetail])
def list_cinema_showings(
    slug: str,
    date_from: date | None = Query(None, description="Formato YYYY-MM-DD, default: oggi"),
    date_to: date | None = Query(None, description="Formato YYYY-MM-DD, default: +7 giorni"),
    db: Session = Depends(get_db),
):
    """Programmazione di un cinema in un range di date (default: prossimi 7 giorni)."""
    # Verifica che il cinema esista (altrimenti 404, non lista vuota silenziosa).
    # Scatta prima di toccare il range: uno slug sbagliato non deve diventare un 422.
    if cinema_service.get_cinema(db, slug) is None:
        raise HTTPException(status_code=404, detail="Cinema non trovato")

    # Stessi default di /showings: la finestra vive nel service, non nel router.
    try:
        return showing_service.list_cinema_showings(db, slug, date_from=date_from, date_to=date_to)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

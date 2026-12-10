"""Endpoint REST per Showings (spettacoli)."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.config import SHOWINGS_DEFAULT_LIMIT, SHOWINGS_MAX_LIMIT
from app.database import get_db
from app.schemas import ShowingDetail
from app.services import showing_service

router = APIRouter(prefix="/showings", tags=["showings"])


@router.get("", response_model=list[ShowingDetail])
def list_showings(
    response: Response,
    target_date: date | None = Query(
        None,
        alias="date",
        description="Data singola in formato YYYY-MM-DD. Se presente vince su date_from/date_to.",
    ),
    date_from: date | None = Query(
        None,
        description="Inizio range YYYY-MM-DD, default: oggi.",
    ),
    date_to: date | None = Query(
        None,
        description="Fine range YYYY-MM-DD (inclusa), default: date_from + 7 giorni.",
    ),
    city: str | None = Query(None, description="Città della sala, case-insensitive."),
    region: str | None = Query(None, description="Regione della sala, case-insensitive."),
    cinema_slug: str | None = Query(None, description="Slug esatto della sala."),
    limit: int = Query(SHOWINGS_DEFAULT_LIMIT, ge=1, le=SHOWINGS_MAX_LIMIT, description="Righe nella pagina."),
    offset: int = Query(0, ge=0, description="Righe da saltare prima della pagina."),
    db: Session = Depends(get_db),
):
    """Spettacoli di tutti i cinema in una data o in un range di date.

    `date` singola resta il comportamento storico; senza `date` vale il range
    `date_from..date_to` (default: gli 8 giorni da oggi), così il client ottiene
    in una sola chiamata quello che prima chiedeva a ogni singola sala.
    `city`, `region` e `cinema_slug` filtrano la pagina; il totale che soddisfa
    i filtri arriva nell'header `X-Total-Count` e non dipende da `limit`/`offset`.
    Un range invertito è un errore della richiesta → 422.
    """
    try:
        page = showing_service.list_showings(
            db,
            target_date=target_date,
            date_from=date_from,
            date_to=date_to,
            city=city,
            region=region,
            cinema_slug=cinema_slug,
            limit=limit,
            offset=offset,
        )
    except ValueError as exc:
        # Errore di dominio del service tradotto in HTTP solo qui: il service
        # non importa FastAPI.
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    response.headers["X-Total-Count"] = str(page.total)
    return page.items

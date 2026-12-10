"""Router del proxy locandine: `GET /img/poster?u=<url https>`.

Contratto:
- `u` è obbligatorio e deve essere un URL `https` con host in allowlist (i
  `poster_url` dei film nel DB più `POSTER_ALLOWED_HOSTS`).
- Host non ammesso o URL fuori regola → `403`; locandina non recuperabile →
  `404` con corpo vuoto, mai un `500`: l'app ha già il proprio fallback.
- Successo → bytes dell'immagine, `Cache-Control: public, max-age=2592000,
  immutable` (30 giorni: una locandina non cambia), `X-Content-Type-Options:
  nosniff` e una CSP che neutralizza qualsiasi contenuto attivo (es. SVG).

Il prefisso `/api/v1/img/` è escluso da ETag e dal budget API in `app/main.py`
e `app/middleware/ratelimit.py`; ha un budget proprio: queste risposte hanno già
una cache propria e una pagina con 20 poster non deve consumare le 120 richieste
delle API.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.services import poster_proxy

router = APIRouter(prefix="/img", tags=["images"])

_POSTER_CACHE_MAX_AGE_SECONDS = 2_592_000  # 30 giorni
_POSTER_RESPONSE_HEADERS = {
    "Cache-Control": f"public, max-age={_POSTER_CACHE_MAX_AGE_SECONDS}, immutable",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'none'; sandbox",
}


@router.get("/poster")
async def get_poster(
    u: str = Query(..., description="URL https della locandina."),
    db: Session = Depends(get_db),
) -> Response:
    """Restituisce la locandina, dalla cache su disco o dal CDN di origine.

    L'allowlist è la somma degli host presenti nei `poster_url` del DB e di
    quelli configurati in `POSTER_ALLOWED_HOSTS`. Gli errori di dominio sono
    tradotti qui: `PosterHostNotAllowed` → 403, `PosterNotFound` → 404 vuoto.
    """
    settings = get_settings()
    allowlist = poster_proxy.allowed_hosts_from_db(db) | settings.poster_allowed_hosts_set

    try:
        content, media_type = await poster_proxy.fetch_poster(
            u,
            allowlist=allowlist,
            cache_dir=settings.resolved_poster_cache_dir,
            timeout=settings.poster_timeout_seconds,
            max_bytes=settings.poster_max_bytes,
            max_cache_bytes=settings.poster_cache_max_bytes,
        )
    except poster_proxy.PosterHostNotAllowed as exc:
        raise HTTPException(status_code=403, detail=f"Locandina non ammessa: {exc}") from exc
    except poster_proxy.PosterNotFound:
        return Response(status_code=404)

    return Response(content=content, media_type=media_type, headers=_POSTER_RESPONSE_HEADERS)

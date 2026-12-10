"""Rotte pubbliche non-API: robots, sitemap, manifest e service worker.

Sono generate o servite dal backend perche' il web di CinePosto e' servito da
FastAPI (`WEB_DIST`). Se `WEB_DIST` non e' impostata (VM con Caddy davanti) i
file statici non ci sono: le due rotte rispondono 404, senza inventare contenuti.
"""

import os
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.services import seo_service

router = APIRouter(tags=["seo"])

_ROBOTS_CACHE_CONTROL = "public, max-age=3600"
_SITEMAP_CACHE_CONTROL = "public, max-age=600"
_MANIFEST_CACHE_CONTROL = "public, max-age=3600"
# Il service worker non si mette in cache: una versione vecchia del file
# ritarderebbe l'aggiornamento della shell. Il file e' piccolo.
_SERVICE_WORKER_CACHE_CONTROL = "no-cache"


def _web_dist_file(filename: str, media_type: str, cache_control: str) -> FileResponse:
    """Serve un file da `WEB_DIST`, o 404 se la cartella o il file mancano.

    Il path si risolve e si verifica che resti dentro `WEB_DIST`: il nome e'
    costante, ma il controllo anti-traversal resta esplicito, cosi' la rotta non
    diventa un lettore di file se un giorno il nome arriva da fuori.
    """
    web_dist = os.getenv("WEB_DIST")
    if not web_dist:
        raise HTTPException(status_code=404)
    root = Path(web_dist).resolve()
    candidate = (root / filename).resolve()
    if root not in candidate.parents or not candidate.is_file():
        raise HTTPException(status_code=404)
    return FileResponse(candidate, media_type=media_type, headers={"Cache-Control": cache_control})


@router.get("/robots.txt", include_in_schema=False)
def robots_txt():
    """robots.txt generato dalla configurazione: allow del sito, no alle API."""
    settings = get_settings()
    return Response(
        content=seo_service.robots_txt(settings.public_base_url),
        media_type="text/plain",
        headers={"Cache-Control": _ROBOTS_CACHE_CONTROL},
    )


@router.get("/sitemap.xml", include_in_schema=False)
def sitemap_xml(db: Session = Depends(get_db)):
    """Sitemap dal DB: home, cinema coperti e film in programmazione oggi."""
    settings = get_settings()
    return Response(
        content=seo_service.sitemap_xml(db, settings.public_base_url),
        media_type="application/xml",
        headers={"Cache-Control": _SITEMAP_CACHE_CONTROL},
    )


@router.get("/manifest.json", include_in_schema=False)
def manifest():
    """Manifest PWA: vive nell'export web, il backend lo serve dalla stessa origine."""
    return _web_dist_file("manifest.json", "application/manifest+json", _MANIFEST_CACHE_CONTROL)


@router.get("/sw.js", include_in_schema=False)
def service_worker():
    """Service worker (shell offline): sempre rivalidato, mai cache vecchia."""
    return _web_dist_file("sw.js", "text/javascript", _SERVICE_WORKER_CACHE_CONTROL)

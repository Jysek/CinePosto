"""FastAPI entrypoint — composizione app + router + middleware + lifecycle."""

from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import Base, engine

# Import dei moduli models — necessario perche' SQLAlchemy scopra tutte le tabelle
# prima di chiamare Base.metadata.create_all().
from app.models import Cinema, Film, Showing  # noqa: F401
from app.routers import admin, cinema, dataset, film, showings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown hook: crea le tabelle se mancano, poi cede il controllo.

    Non esistono migrazioni (`AGENTS.md`: Alembic solo quando il DB non sarà più
    ricreabile dal seed). Lo schema evolve con `Base.metadata.create_all`, che non
    modifica tabelle già esistenti: un cambio di colonna richiede un mini-script di
    migrazione idempotente in `app/maintenance/` (quello di `removed_at` gira a ogni
    seed, vedi docs/backend/architecture.md).
    """
    Base.metadata.create_all(bind=engine)
    yield
    # (nessun teardown particolare per SQLite)


def create_app() -> FastAPI:
    """Application factory: costruisce e configura l'istanza FastAPI.

    Tenere la costruzione in una funzione (invece che a livello modulo) permette
    di creare app configurate diversamente nei test e rende esplicito l'ordine
    di composizione: middleware CORS → router → route di monitoring.
    """
    settings = get_settings()

    app = FastAPI(
        title="CinePosto API",
        version="1.0.0",
        description="API REST per la programmazione dei cinema umbri.",
        lifespan=lifespan,
    )

    # CORS: le origin sono in .env (JSON array); se assente, config.py mette i default dev (localhost).
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        # L'app non usa cookie/sessioni: nessuna credenziale cross-origin.
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        # Senza questo, il browser nasconde `X-Total-Count` alle pagine: il
        # totale arriverebbe solo a curl, non all'app web.
        expose_headers=["X-Total-Count"],
    )

    # Compressione anche senza Caddy davanti (su Fly il web statico è servito da qui).
    app.add_middleware(GZipMiddleware, minimum_size=1024)

    # Router principali sotto /api/v1
    app.include_router(cinema.router, prefix="/api/v1")
    app.include_router(dataset.router, prefix="/api/v1")
    app.include_router(film.router, prefix="/api/v1")
    app.include_router(showings.router, prefix="/api/v1")
    app.include_router(admin.router, prefix="/api/v1")

    # /health resta senza versione (usato da UptimeRobot / monitoring)
    @app.get("/health", tags=["health"])
    def health():
        """Liveness probe: risponde 200 se il processo è vivo. Non tocca il DB."""
        return {"status": "ok"}

    # Web statico: su Fly una sola macchina serve API e export di Expo (deploy/fly.Dockerfile).
    # Su una VM con Caddy davanti WEB_DIST resta vuota e il web lo serve Caddy.
    # Il catch-all è registrato per ultimo, quindi non copre le rotte già registrate.
    web_dist = os.getenv("WEB_DIST")
    if web_dist and Path(web_dist).is_dir():
        web_root = Path(web_dist).resolve()
        assets = web_root / "_expo"
        if assets.is_dir():
            app.mount("/_expo", StaticFiles(directory=assets), name="expo-assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def spa_fallback(full_path: str):
            """Serve il file richiesto; per le rotte SPA sconosciute torna index.html."""
            if full_path.startswith(("api/", "docs", "redoc", "openapi.json")):
                raise HTTPException(status_code=404)
            candidate = (web_root / full_path).resolve()
            if candidate.is_file() and web_root in candidate.parents:
                return FileResponse(candidate)
            return FileResponse(web_root / "index.html")

    return app


app = create_app()

# Uso:
#   dev:   uvicorn app.main:app --reload --port 8000
#   prod:  uvicorn app.main:app --host 0.0.0.0 --port 8000  (dietro Caddy/Nginx)

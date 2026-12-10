"""FastAPI entrypoint — composizione app + router + middleware + lifecycle."""

from collections import OrderedDict
from contextlib import asynccontextmanager
import hashlib
import os
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import get_settings
from app.database import Base, engine, get_db
from app.maintenance.migrate_cinema_province import ensure_cinema_province_column_on_engine
from app.maintenance.migrate_indexes import ensure_indexes_on_engine
from app.middleware.ratelimit import RateLimiter, rate_limit_middleware

# Import dei moduli models — necessario perche' SQLAlchemy scopra tutte le tabelle
# prima di chiamare Base.metadata.create_all().
from app.models import Cinema, Film, Showing  # noqa: F401
from app.routers import admin, cinema, dataset, film, images, seo, showings
from app.services import seo_service

# Prefissi che non entrano nella cache HTTP pubblica:
# - /api/v1/img/ è il proxy locandine, che ha già una cache immutable propria;
# - /api/v1/admin/ non è pubblico e non va messo in cache da intermediari.
_HTTP_CACHE_EXCLUDED_PREFIXES = ("/api/v1/img/", "/api/v1/admin/")

# Tetto della cache dell'HTML SPA iniettato: le pagine richieste sono poche
# (home, film e cinema di oggi) e una LRU impedisce che un crawler che inventa
# URL faccia crescere la memoria senza limite.
_HTML_CACHE_MAX_ENTRIES = 256


def _is_cacheable_read(request: Request, response: Response) -> bool:
    """True solo per le letture pubbliche JSON sotto /api/v1/ da marcare con ETag."""
    if request.method != "GET":
        return False
    path = request.url.path
    if not path.startswith("/api/v1/") or path.startswith(_HTTP_CACHE_EXCLUDED_PREFIXES):
        return False
    if response.status_code != 200:
        return False
    return response.headers.get("content-type", "").startswith("application/json")


def _weak_etag(body: bytes) -> str:
    """ETag debole: l'hash è del body così com'è, non un identificatore di versione."""
    return f'W/"{hashlib.sha256(body).hexdigest()}"'


def _normalized_etag(tag: str) -> str:
    """Toglie il prefisso di debolezza per il confronto debole (RFC 9110)."""
    tag = tag.strip()
    if tag.startswith("W/"):
        tag = tag[2:]
    return tag


def _etag_matches(if_none_match: str | None, etag: str) -> bool:
    """Confronto debole: accetta una lista separata da virgole oppure `*`."""
    if not if_none_match:
        return False
    candidates = [candidate.strip() for candidate in if_none_match.split(",")]
    if "*" in candidates:
        return True
    expected = _normalized_etag(etag)
    return any(_normalized_etag(candidate) == expected for candidate in candidates)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown hook: migra lo schema, crea le tabelle mancanti, poi cede il controllo.

    Non esistono migrazioni versionate (`AGENTS.md`: Alembic solo quando il DB non
    sarà più ricreabile dal seed). `Base.metadata.create_all` non modifica tabelle
    già esistenti, quindi un cambio di colonna passa da un mini-script idempotente
    in `app/maintenance/`: qui gira a OGNI avvio, così un DB di produzione già
    esistente è aggiornato prima della prima richiesta (il seed delle 09:00 non è
    più l'unico momento in cui l'ALTER viene eseguito).
    """
    # PRIMA di create_all: su un DB esistente create_all non altera le tabelle, e
    # senza questi due passi un DB legacy senza `cinemas.province` risponderebbe 500
    # a ogni endpoint che carica Cinema fino al seed successivo.
    ensure_cinema_province_column_on_engine(engine)
    ensure_indexes_on_engine(engine)
    Base.metadata.create_all(bind=engine)

    # Il limiter nasce con il processo e si azzera al riavvio (in memoria, accettato
    # dal brief). Ricrearlo qui a ogni lifespan isola i test: il fixture `client`
    # entra in `with TestClient(app)` una volta per test.
    settings = get_settings()
    app.state.rate_limiter = RateLimiter(
        settings.rate_limit_requests,
        settings.rate_limit_window_seconds,
    )
    # Budget separato per il proxy locandine: una pagina con 20 poster non consuma
    # le richieste delle API.
    app.state.poster_rate_limiter = RateLimiter(
        settings.poster_rate_limit_requests,
        settings.rate_limit_window_seconds,
    )
    # Reti dei proxy nostri (default: nessuna): il middleware legge il peer reale
    # così il rate limit non mette tutti gli utenti nello stesso secchio.
    app.state.trusted_proxies = settings.trusted_proxies_networks
    # Header esplicito del deployment (es. `fly-client-ip`), letto dal middleware
    # solo se il peer e' fidato; vuoto = scan di `X-Forwarded-For`.
    app.state.client_ip_header = settings.client_ip_header
    yield
    # (nessun teardown particolare per SQLite)


def create_app() -> FastAPI:
    """Application factory: costruisce e configura l'istanza FastAPI.

    Tenere la costruzione in una funzione (invece che a livello modulo) permette
    di creare app configurate diversamente nei test e rende esplicito l'ordine
    di composizione: middleware (ETag → GZip → rate limit → CORS) → router →
    route di monitoring.
    """
    settings = get_settings()

    app = FastAPI(
        title="CinePosto API",
        version="1.0.0",
        description="API REST per la programmazione dei cinema umbri.",
        lifespan=lifespan,
    )

    # ORDINE DEI MIDDLEWARE: con add_middleware l'ultimo aggiunto è il più esterno.
    # Dal più interno al più esterno: ETag → GZip → rate limit → CORS.
    # - ETag deve vedere il JSON NON compresso: l'hash non cambia con o senza gzip.
    # - Il rate limit sta fuori da GZip/ETag: un rifiuto non costa hashing/compressione.
    # - CORS fuori da tutto: gli header CORS arrivano anche su 304 e 429.
    @app.middleware("http")
    async def http_cache_middleware(request: Request, call_next):
        """ETag debole + Cache-Control sulle sole letture pubbliche JSON."""
        response = await call_next(request)
        if not _is_cacheable_read(request, response):
            return response

        # Consumiamo il body solo per le risposte che marchiamo: le altre
        # proseguono in streaming, senza copia.
        body = b"".join([chunk async for chunk in response.body_iterator])
        etag = _weak_etag(body)

        headers = dict(response.headers)
        headers["etag"] = etag
        headers["cache-control"] = (
            f"public, max-age={settings.http_cache_max_age_seconds}, "
            f"stale-while-revalidate={settings.http_cache_stale_while_revalidate_seconds}"
        )

        if _etag_matches(request.headers.get("if-none-match"), etag):
            # 304: corpo vuoto, ma ETag e Cache-Control restano (RFC 9110).
            headers.pop("content-length", None)
            return Response(status_code=304, headers=headers)

        return Response(content=body, status_code=200, headers=headers)

    # Compressione anche senza Caddy davanti (su Fly il web statico è servito da qui).
    # Sopra l'ETag: l'hash resta quello del JSON non compresso.
    app.add_middleware(GZipMiddleware, minimum_size=1024)

    # Rate limit per IP: sopra GZip/ETag, sotto CORS. Il limiter vive in
    # app.state (creato nel lifespan), così i test possono sostituirlo.
    app.add_middleware(BaseHTTPMiddleware, dispatch=rate_limit_middleware)

    # CORS: le origin sono in .env (JSON array); se assente, config.py mette i default dev (localhost).
    # Aggiunto per ultimo = middleware più esterno: gli header CORS girano anche su 304 e 429.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        # L'app non usa cookie/sessioni: nessuna credenziale cross-origin.
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        # Senza questo, il browser nasconde gli header alle pagine: X-Total-Count
        # serve alla paginazione, ETag al client che rivalida, Retry-After al 429.
        expose_headers=["ETag", "Retry-After", "X-Total-Count"],
    )

    # Router principali sotto /api/v1
    app.include_router(cinema.router, prefix="/api/v1")
    app.include_router(dataset.router, prefix="/api/v1")
    app.include_router(film.router, prefix="/api/v1")
    app.include_router(showings.router, prefix="/api/v1")
    app.include_router(images.router, prefix="/api/v1")
    app.include_router(admin.router, prefix="/api/v1")
    # Rotte pubbliche non-API (robots, sitemap, manifest, service worker). Stanno
    # qui, PRIMA del catch-all: una rotta registrata dopo non verrebbe mai raggiunta.
    app.include_router(seo.router)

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

        index_path = web_root / "index.html"
        # Cache dell'HTML SPA già iniettato. La chiave porta la versione della run
        # (così un nuovo seed la invalida), il path, l'identità dell'index.html
        # (mtime e dimensione: cambia solo con un deploy) e la configurazione che
        # finisce nel <head> (base e analisi). Il corpo è la SPA: cache-arlo per
        # path evita di rileggere e riscrivere il file a ogni crawler.
        html_cache: OrderedDict[tuple, tuple[bytes, str]] = OrderedDict()

        def _spa_html(path: str, db: Session) -> tuple[bytes, str]:
            """HTML della SPA con il <head> della pagina: (corpo, ETag debole)."""
            try:
                stat = index_path.stat()
            except OSError:
                # Export assente o incompleto: stessa risposta di una rotta
                # inesistente, invece di un 500 al primo crawler.
                raise HTTPException(status_code=404)
            settings = get_settings()
            head, version = seo_service.head_for_path(db, path, settings.public_base_url, settings.analytics_src)
            key = (
                path,
                version,
                str(index_path),
                stat.st_mtime_ns,
                stat.st_size,
                settings.public_base_url,
                settings.analytics_src,
            )
            cached = html_cache.get(key)
            if cached is not None:
                html_cache.move_to_end(key)
                return cached

            source = index_path.read_text(encoding="utf-8")
            body = seo_service.inject_head(source, head).encode("utf-8")
            entry = (body, _weak_etag(body))
            html_cache[key] = entry
            if len(html_cache) > _HTML_CACHE_MAX_ENTRIES:
                html_cache.popitem(last=False)
            return entry

        @app.get("/{full_path:path}", include_in_schema=False)
        def spa_fallback(full_path: str, request: Request, db: Session = Depends(get_db)):
            """Serve il file richiesto; per le rotte SPA inietta i meta in index.html.

            Solo l'HTML della SPA viene trasformato: gli asset (compresi quelli
            sotto `/_expo`, serviti dal mount) escono identici, con i loro header.
            """
            if full_path.startswith(("api/", "docs", "redoc", "openapi.json")):
                raise HTTPException(status_code=404)
            candidate = (web_root / full_path).resolve()
            if candidate.is_file() and web_root in candidate.parents:
                return FileResponse(candidate)

            body, etag = _spa_html(request.url.path, db)
            headers = {
                # Copia fresca breve: un seed o un deploy non devono aspettare la
                # cache di un intermediario; la rivalidazione è gratis con l'ETag.
                "cache-control": "public, max-age=60",
                "etag": etag,
            }
            if _etag_matches(request.headers.get("if-none-match"), etag):
                return Response(status_code=304, headers=headers)
            return Response(content=body, media_type="text/html", headers=headers)

    return app


app = create_app()

# Uso:
#   dev:   uvicorn app.main:app --reload --port 8000
#   prod:  uvicorn app.main:app --host 0.0.0.0 --port 8000  (dietro Caddy/Nginx)

# Immagine unica per Fly.io: backend FastAPI + scraper + export web in un solo container.
#
# Perche' una sola immagine: su Fly il piano Free include 5 $/mese di risorse e due
# macchine separate (Caddy + backend) costerebbero piu' del budget. Il web statico lo
# serve FastAPI (WEB_DIST), lo scraping gira come thread nello stesso processo.
FROM node:22-bookworm-slim AS web
WORKDIR /web
COPY app/package.json app/package-lock.json ./
RUN npm ci
COPY app/ ./
# Base relativa: il web chiama /api/v1 sullo stesso host.
ARG EXPO_PUBLIC_API_BASE=/api/v1
ENV EXPO_PUBLIC_API_BASE=$EXPO_PUBLIC_API_BASE
RUN npx expo export --platform web --output-dir dist

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=Europe/Rome

# tzdata: serve a datetime.now() per il job delle 09:00 Europe/Rome.
RUN apt-get update \
    && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY backend/requirements.txt ./requirements.txt
RUN pip install -r requirements.txt

COPY backend/ ./
COPY scraper/ /opt/scraper-src/
RUN pip install /opt/scraper-src

COPY --from=web /web/dist ./static
# Manifest, service worker e icone PWA vivono fuori dall'export Expo: vanno
# accanto agli asset, cosi' il spa_fallback e le rotte /manifest.json e /sw.js
# li trovano dentro WEB_DIST.
COPY deploy/web/ ./static/
COPY deploy/fly_entrypoint.py ./fly_entrypoint.py

ENV WEB_DIST=/app/static \
    SCRAPER_OUTPUT_DIR=/data/output \
    DATABASE_URL=sqlite:////data/cineposto.db \
    SCRAPER_TZ=Europe/Rome \
    ENV=production

EXPOSE 8000
CMD ["python", "/app/fly_entrypoint.py"]

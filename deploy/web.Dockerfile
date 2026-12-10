# Web statico di produzione: export Expo (Metro) + Caddy con il Caddyfile del repo.
#
# La build avviene qui e non sulla VM: Metro chiede 1,5-2 GB di RAM, una E2.1.Micro ne ha 1.
# In CI (workflow Publish images) questa immagine viene costruita e pubblicata su GHCR;
# sulla macchina di produzione si fa solo `docker compose pull`.
FROM node:22-bookworm-slim AS build
WORKDIR /app
COPY app/package.json app/package-lock.json ./
RUN npm ci
COPY app/ ./
# Base relativa: il web chiama /api/v1 sullo stesso dominio, quindi non dipende dal nome host.
ARG EXPO_PUBLIC_API_BASE=/api/v1
ENV EXPO_PUBLIC_API_BASE=$EXPO_PUBLIC_API_BASE
RUN npx expo export --platform web --output-dir dist

FROM caddy:2-alpine
COPY Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/dist /srv
# Manifest, service worker e icone PWA stanno fuori dall'export Expo: Caddy li
# serve da /srv, che e' la root del file_server.
COPY deploy/web/ /srv/

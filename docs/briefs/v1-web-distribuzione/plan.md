# Piano - Distribuzione web, SEO e misura

> Verificato su main (`d82b111`) il `2026-12-08`. Classe L, stile full.
> Contratto e decisioni: [plan-brief.md](plan-brief.md). Origine: richiesta utente del `2026-12-08`.

## How to resume

1. **Entry point**: `/exec docs/briefs/v1-web-distribuzione/plan.md auto`. Il passo 0 è chiuso;
   si parte dal passo 1.
2. **Stato**: `grep '| Stato: TODO' docs/briefs/v1-web-distribuzione/plan.md`.
3. **Gate**: `make lint`, `make test` (backend), `cd app; npm test`, `npx expo export --platform web`,
   `npx playwright test`, `npx expo-doctor`. La sitemap e i meta si provano con `make up` e `curl`.
4. **Trappole**: il `spa_fallback` di `backend/app/main.py` esiste solo se `WEB_DIST` è impostata;
   in locale senza export il test deve costruire l'app con `WEB_DIST` temporanea. Gli asset
   `deploy/web/` vanno copiati nell'immagine: controllare `deploy/fly.Dockerfile` e
   `deploy/web.Dockerfile`.
5. **Limiti**: nessun account analytics esterno è necessario per chiudere i passi; l'attivazione
   è una variabile. Il dominio è un passo `N/A` finché non ci sono donazioni.
6. **Primo blocco**: passo 1.

## Regole di blocco

Un bug reale ferma il ciclo. Un passo si chiude `DONE` solo con gate verde e nessun P0/P1 aperto;
un bug trovato durante il lavoro si corregge **prima** di passare al passo successivo, con un test
di regressione che senza il fix fallisce. Ogni componente nuovo o modificato ha il suo test
automatico: senza test il passo è rosso. Regole complete e tabella per area: `AGENTS.md`
§Regola di blocco e §Test obbligatorio per componente.

## Passi

- 0. Committare brief e piano | files: `docs/briefs/v1-web-distribuzione/plan-brief.md`, `docs/briefs/v1-web-distribuzione/plan.md` | done: `git log -1 --name-only` elenca i due file | Stato: DONE
- 1. Servizio SEO: dati per una pagina (titolo, descrizione, immagine, JSON-LD) da film, cinema e home | files: `backend/app/services/seo_service.py` (nuovo), `backend/tests/test_seo_service.py` | done: tre test, uno per tipo di pagina, verificano titolo e JSON-LD | Stato: DONE
- 2. Iniezione nel `spa_fallback`: blocco `<head>` sostituito con meta e JSON-LD, cache in memoria per path, html non toccato per le asset | files: `backend/app/main.py`, `backend/app/routers/seo.py` (nuovo), `backend/tests/test_seo_injection.py` | done: `GET /film/1` contiene `og:title` e il corpo della SPA resta intatto | Stato: DONE
- 3. `robots.txt` e `sitemap.xml` generati dal DB: solo cinema coperti, solo film di oggi, `lastmod` dalla run | files: `backend/app/routers/seo.py`, `backend/tests/test_seo_sitemap.py` | done: `GET /sitemap.xml` ha una URL per sale e film e nessun duplicato | Stato: DONE
- 4. Immagine di anteprima social 1200×630 derivata dal logo, committata in `deploy/web/og.png` | files: `deploy/web/og.png`, `deploy/web/og.svg` (sorgente) | done: il file esiste e le dimensioni dichiarate nei meta corrispondono | Stato: DONE
- 5. Manifest PWA: nome, colori, `start_url`, `display: standalone`, icone 192 e 512 | files: `deploy/web/manifest.json`, `deploy/web/icon-192.png`, `deploy/web/icon-512.png` | done: `GET /manifest.json` 200 e le due icone hanno le dimensioni dichiarate | Stato: DONE
- 6. Iniettare `<link rel="manifest">`, `theme-color`, i tag iOS e la registrazione del service worker nella testa della home | files: `backend/app/routers/seo.py`, `backend/tests/test_seo_injection.py` | done: `GET /` contiene `rel="manifest"`, `theme-color` e la registrazione del service worker | Stato: DONE
- 7. Service worker: shell offline, network-first per l'HTML, cache-first per `/_expo/*`, messaggio "sei offline" | files: `deploy/web/sw.js`, `app/e2e/offline.spec.js` | done: Playwright con `context.setOffline(true)` ricarica la home e vede il messaggio, non una pagina bianca | Stato: DONE
- 8. Analisi cookieless condizionale: `ANALYTICS_SRC` vuota = nessuno script; valorizzata = un tag async | files: `backend/app/config.py`, `backend/app/routers/seo.py`, `backend/tests/test_seo_analytics.py` | done: con variabile vuota il sorgente non contiene lo script; con un valore contiene esattamente un tag | Stato: DONE
- 9. Eventi misurati sul client: apertura film, click su acquisto, condivisione, cambio città | files: `app/src/utils/analytics.js` (nuovo), `app/src/screens/MovieDetailScreen.js`, `app/src/screens/FilmsTab.js` | done: nessun identificatore personale nel payload; test verifica i quattro eventi | Stato: DONE
- 10. Aggiornare la privacy policy con analisi e tile delle mappe, e la versione | files: `app/src/constants/legal.js`, `docs/legal/privacy-policy.md` | done: la policy nomina il fornitore di analisi e i tile, e la versione coincide nelle due copie | Stato: DONE (nota: l'analisi resta spenta e la policy non nomina alcun fornitore, per decisione utente del 2026-12-10; la nomina si farà all'attivazione)
- 11. Dominio personalizzato: passo condizionale, `N/A` finché non ci sono donazioni; nel piano resta il comando esatto | files: `docs/deploy.md` | done: `N/A` con nota "si attiva con la prima donazione"; i comandi `fly certs` sono nel documento | Stato: N/A
- 12. Aggiornare `docs/deploy.md`, `docs/app/overview.md` e `docs/index.md` con PWA, SEO e analisi | files: `docs/deploy.md`, `docs/app/overview.md`, `docs/index.md` | done: ogni nuova variabile d'ambiente è documentata con il suo effetto | Stato: TODO
- 13. Diario e gate finale | files: `docs/stato-e-diario.md` | done: tutti i gate verdi, diario aggiornato | Stato: TODO

## Criteri di giudizio

- **SEO**: una pagina è `fatto` quando un `curl` senza JS mostra titolo, descrizione e JSON-LD.
  Non basta che "Google esegua il JS".
- **PWA**: `fatto` quando il manifest valida e la home si ricarica offline mostrando un messaggio.
  Se il service worker non si può provare, il passo resta `TODO`.
- **Analisi**: `fatto` con la variabile vuota (nessuno script) **e** con un valore di prova
  (un solo script). Non si attiva un fornitore senza il consenso dell'utente su quale.
- **Dominio**: resta `N/A` finché la condizione economica non è vera; non si compra nulla.

## Lanes

- **lane-seo** — passi 1, 2, 3, 4, 6, 8.
  File: `backend/app/services/seo_service.py`, `backend/app/routers/seo.py`,
  `backend/app/main.py`, `backend/app/config.py`, `backend/tests/test_seo_*.py`,
  `deploy/web/og.png`, `deploy/web/og.svg`.
- **lane-pwa** — passi 5, 7.
  File: `deploy/web/manifest.json`, `deploy/web/icon-192.png`, `deploy/web/icon-512.png`,
  `deploy/web/sw.js`, `app/e2e/offline.spec.js`.
- **lane-misura** — passi 9, 10.
  File: `app/src/utils/analytics.js`, `app/src/screens/MovieDetailScreen.js`,
  `app/src/screens/FilmsTab.js`, `app/src/utils/__tests__/analytics.test.js`,
  `app/src/constants/legal.js`, `docs/legal/privacy-policy.md`.
- **lane-docs** — passi 11, 12.
  File: `docs/deploy.md`, `docs/app/overview.md`, `docs/index.md`.
- **shared** — `backend/app/main.py` e `backend/app/config.py` (lane-seo),
  `backend/app/routers/seo.py` (lane-seo; lane-pwa chiede le righe per manifest e service
  worker e le applica lane-seo). `app/src/screens/MovieDetailScreen.js` e `FilmsTab.js`
  (lane-misura). Nessuno tocca `app/e2e/smoke.spec.js` in questo ciclo.

## Prompt equivalente

```text
Esegui docs/briefs/v1-web-distribuzione/plan.md. Leggi il brief: le decisioni sono chiuse.
Non introdurre un prerender né Expo Router: i meta si iniettano a runtime nel spa_fallback.
Il service worker deve essere network-first sull'HTML e non deve mai servire una versione
vecchia dell'app.
L'analisi resta spenta finché ANALYTICS_SRC è vuota: non scegliere un fornitore al posto
dell'utente e non aggiungere cookie.
Il dominio è un passo N/A: non comprare nulla.
Gate: make lint, make test, cd app && npm test, expo export, playwright, expo-doctor.
Aggiorna docs/stato-e-diario.md e committa a blocchi atomici.
```

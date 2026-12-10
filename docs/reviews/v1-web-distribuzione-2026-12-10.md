# Review — Distribuzione web, SEO e misura

- **Verdetto**: `BLOCK`
- **Oggetto**: path `docs/briefs/v1-web-distribuzione/plan.md` (modalità path: il task nomina il piano; working tree pulito, diff fuori) e il codice che il piano dichiara chiuso: `backend/app/main.py`, `backend/app/routers/seo.py`, `backend/app/services/seo_service.py`, `deploy/web/`, `app/src/utils/analytics.js`, `app/src/constants/legal.js`.
- **Gate**: `verde` — `make lint` exit 0, `make test` 287/287, `make deploy-test` 13/13, `npm test -- --ci` 161/161 (21 suite), `npx expo export --platform web` OK, `npx playwright test` 39 passed + 1 skip, `npx expo-doctor@latest` 20/20, `make test-scraper` 728 raccolti / exit 0. Coda sotto.
- **Base**: `main` `101c836`, working tree pulito; nessun patch (path mode).

```text
$ make lint
All checks passed!
71 files already formatted
All checks passed!
110 files already formatted
All checks passed!
3 files already formatted

$ make test
287 passed, 1 warning in 8.06s

$ make deploy-test
13 passed in 0.51s

$ cd app && npm test -- --ci
Test Suites: 21 passed, 21 total
Tests:       161 passed, 161 total

$ npx expo export --platform web
Exported: dist

$ npx playwright test
1 skipped
39 passed (1.3m)

$ npx expo-doctor@latest
20/20 checks passed. No issues detected!

$ make test-scraper
728 tests collected in 2.73s; run exit 0
```

## Finding

- P0 | docs/stato-e-diario.md:23 | la riga «Deploy | online su Fly.io (`cineposto.fly.dev`), immagini con gli asset PWA» e il passo 13 di `plan.md:45` dichiarano chiuso il ciclo, ma il `2026-12-10` `https://cineposto.fly.dev` serve ancora l'immagine del `2026-12-05`: `GET /` è l'index Expo grezzo (1204 byte, nessun `og:*`, JSON-LD, manifest o service worker) e `GET /robots.txt`, `/sitemap.xml`, `/manifest.json`, `/sw.js` restituiscono lo stesso `index.html` con `content-type: text/html`, `content-length: 1204`, `last-modified: Sat, 05 Dec 2026 09:57:36 GMT` ed ETag `e7ef1cfa49c6f3d985350603c271ee28`; `/health` e `/api/v1/dataset` rispondono e il dataset è fresco (`latest_scraped_at` `2026-12-10T08:04Z`), quindi il backend è vivo ma il web pubblicato non contiene il ciclo (`docs/deploy.md:7-14` ferma l'ultimo deploy al `2026-12-05`) | fix: aggiungere al piano un passo di deploy (build `deploy/fly.Dockerfile` + `fly deploy`) e correggere la riga Deploy con data e immagine; ripetere i curl dopo il deploy | done: `curl -sS https://cineposto.fly.dev/robots.txt` è `text/plain`, `/` contiene `og:title` e JSON-LD, `/sitemap.xml` è `application/xml`, `/manifest.json` è `application/manifest+json`, `/sw.js` è `text/javascript` e il browser mostra la home con il service worker.
- P1 | app/App.js:136 | il `<title>` iniettato dal server (verificato senza JS) viene sovrascritto a runtime da React Navigation: con il nome di rotta «FilmsHome» (`App.js:60`) il browser e un crawler che esegue JS vedono `document.title` «FilmsHome», non «CinePosto - La programmazione dei cinema in Umbria» o il titolo del film; il criterio del piano copre solo il curl senza JS, quindi il caso con JS resta scoperto | fix: `<NavigationContainer documentTitle={{ enabled: false }}>` (o un formatter che restituisce il titolo della pagina) e un test Playwright che asserisce `document.title` | done: dopo il load di `/`, `/film/<id>` e `/cinema/<slug>` `document.title` contiene il titolo della pagina e non «FilmsHome»; il test diventa rosso se si riattiva il default.
- P2 | backend/app/services/seo_service.py:340 | `inject_head` sostituisce il `<title>` ma non l'attributo `lang`: l'export reale ha `<html lang="en">` (`app/dist/index.html:2`) e la home iniettata resta `lang="en"` mentre il contenuto è italiano; il fixture di `backend/tests/test_seo_injection.py:25` usa `lang="it"`, quindi il test non può accorgersene | fix: normalizzare `<html lang="en">` in `lang="it"` in `inject_head` (o nell'export) e usare il vero frammento dell'export nel test | done: `curl` di `/`, `/film/<id>` e `/cinema/<slug>` mostra `<html lang="it">` e il test con fixture `lang="en"` diventa rosso se la normalizzazione sparisce.
- P2 | backend/app/main.py:265 | il ramo «se il file esiste, servilo com'è» serve anche `/index.html`: `GET /index.html` restituisce 1204 byte dell'export grezzo, senza `<title>` di pagina, `og:*`, JSON-LD, manifest o registrazione SW, mentre `/` è 3213 byte iniettati; è un duplicato pubblico della home che `robots.txt` non esclude | fix: escludere `index.html` dal ramo `FileResponse` e farlo passare da `_spa_html` (o iniettare anche lì) | done: `GET /index.html` contiene `og:title` e un solo `<title>`, come `/`.
- P2 | backend/app/services/seo_service.py:271 | `og:type` è sempre `website`, anche sulle schede film dove il contenuto è un `Movie`: l'anteprima social e i consumatori Open Graph ricevono un tipo generico | fix: aggiungere un campo `og_type` a `SeoPage` (`website` per home/cinema, `video.movie` per film) e usarlo in `render_head` | done: `GET /film/<id>` ha `og:type` `video.movie`, `/` e `/cinema/<slug>` hanno `website`; il test lo asserisce.
- P2 | app/src/utils/analytics.js:46 | il sink è `globalThis.cinepostoAnalytics`, ma il tag `async` iniettato da `ANALYTICS_SRC` (`seo_service.py:303`) non lo definisce: i provider di W4 (GoatCounter, Cloudflare Web Analytics, `plan-brief.md:23`) espongono altre API o solo pageview, quindi con l'analisi accesa i quattro eventi vengono scartati; inoltre il tag è `async` e il primo `film_open` può partire prima del sink, e i test (`analytics.test.js:30`) installano un sink finto | fix: definire un piccolo bootstrap/adapter (o una coda) che il tag carica prima del bundle, e un test con il tag reale/async | done: con `ANALYTICS_SRC` valorizzato e il tag che arriva dopo il render, un `film_open` raggiunge il provider (o resta in coda) e il test non usa un sink preinstallato.
- P2 | docs/briefs/v1-web-distribuzione/plan-brief.md:58 | il criterio 7 dice «con un valore ... e la privacy policy lo nomina», il passo 10 di `plan.md:42` è `DONE` con la nota che la policy non nomina alcun fornitore, e `legal.js:105` dice che la nomina avverrà all'attivazione: tre testi che descrivono lo stesso requisito in modo incompatibile; la decisione utente del `2026-12-10` giustifica lo stato, non il `DONE` del criterio | fix: aggiornare brief (W4 e criterio 7) e piano (done del passo 10) alla decisione «spenta, fornitore nominato all'attivazione», oppure marcare il passo `TODO` finché il fornitore non è scelto | done: brief, piano e policy dicono la stessa cosa e nessun done resta falso.
- P2 | Caddyfile:39 | `try_files {path} /index.html` fa rispondere `200 text/html` a `/robots.txt` e `/sitemap.xml`, che non esistono in `/srv`: lo stack Caddy (`compose.prod.yaml:54-72` e `web.Dockerfile:21`) non serve le rotte generate e restituisce la SPA al loro posto, mentre `docs/deploy.md:116` dice solo che «non le serve»; un crawler riceve un robots/sitemap HTML con 200 | fix: `handle /robots.txt` e `/sitemap.xml` prima del fallback, con 404 esplicito (o proxy al backend se c'è) | done: `curl -k https://localhost:8443/robots.txt` e `/sitemap.xml` restituiscono 404 (o il contenuto generato), non `index.html`.
- P2 | docs/briefs/v1-web-distribuzione/plan.md:38 | il passo 6 elenca `backend/app/routers/seo.py` ma l'iniezione di manifest, `theme-color` e service worker vive in `seo_service.py:291-301` (e `main.py:232`); il passo 8 a `:40` elenca `routers/seo.py` ma il tag `ANALYTICS_SRC` è in `seo_service.py:302-303`: chi segue i `files` del piano modifica il file sbagliato | fix: aggiungere `seo_service.py` (e `main.py` per il passo 6) ai due elenchi | done: i `files` elencati per i passi 6 e 8 sono quelli che contengono davvero le righe.
- P2 | docs/briefs/v1-web-distribuzione/plan.md:3 | l'intestazione dichiara «Verificato su main (`6b1648a`)», ma `main` è `101c836`: il commit successivo ha cambiato `seo_service.py` (`og:image:width/height`) e il test, quindi la verifica non copre il codice attuale; anche `docs/deploy.md:3` e `docs/stato-e-diario.md:3` citano `6b1648a` | fix: rileggere e aggiornare le tre intestazioni a `101c836` (o al commit corrente) | done: `grep '6b1648a'` nelle tre intestazioni è vuoto e il commit citato è `git rev-parse --short HEAD`.
- P2 | backend/tests/test_seo_sitemap.py:116 | il test aggiunge un film di ieri e uno archiviato, ma nessun film con spettacolo domani: se `list_in_programming` ricevesse `date_to=today+7` il test resterebbe verde e la sitemap includerebbe film futuri, contro «solo film di oggi» (`plan.md:35`) | fix: aggiungere un film con showing domani e asserire che la sua URL non compare | done: cambiando `date_to` in `today+1` nel servizio, il test diventa rosso.
- P2 | backend/tests/test_seo_analytics.py:61 | con `ANALYTICS_SRC` vuota il test asserisce solo l'assenza di `<script async` e di `document.cookie`: un `<script src="https://tracker...">` non-async nell'export o nel render passerebbe, benché il criterio dica «nessuno script» (`plan-brief.md:57`) | fix: raccogliere tutti i `<script src>` del body e asserire che sono same-origin (e nessuno con `ANALYTICS_SRC` vuota) | done: un tag `<script src>` di terze parti nel fixture fa fallire il test.
- P2 | deploy/tests/test_web_assets.py:78 | il test dello `sw.js` verifica `request.mode === 'navigate'` e `/offline.html`, ma non che la navigazione usi `cache: 'no-cache'`; l'e2e `offline.spec.js:11` prova solo il caso offline, non un deploy nuovo: togliere `cache: 'no-cache'` da `sw.js:81` lascerebbe la suite verde (il caso «versione vecchia» del brief, `plan-brief.md:67`) | fix: asserire `cache: 'no-cache'` nel test del sorgente e/o un test Playwright che cambia l'HTML servito e ricarica con il SW attivo | done: rimuovendo `cache: 'no-cache'` almeno un test diventa rosso; il test di update vede il marker nuovo.

## Angoli senza finding

- SEO senza JS (server locale corrente): `/` 3213 byte con `<title>`, description, canonical, Open Graph, Twitter, JSON-LD `WebSite`, manifest, `theme-color`, tag iOS e registrazione SW; `/film/110` 3893 byte con `Movie` JSON-LD; `/cinema/cinema-astra-gubbio` 3518 byte con `MovieTheater` JSON-LD; `og:image:width/height` solo per l'immagine di ripiego; poster non-https ripiegato su `og.png`.
- Cache e 304: `Cache-Control: public, max-age=60` sull'HTML, ETag debole, `If-None-Match` esatto e `*` restituiscono 304 con ETag e Cache-Control; asset `/_expo/*` identici.
- Sitemap: 68 URL uniche (1 home, 30 cinema, 37 film di oggi), nessun duplicato, `lastmod` `2026-12-09`; `robots.txt` `text/plain`, manifest `application/manifest+json` con `no-cache` solo su `sw.js`; `og.png` 1200×630, icone 192×192 e 512×512 verificate dall'header PNG.
- SPA e service worker: Playwright sul server FastAPI con HTML iniettato carica contenuto e footer senza errori di pagina, `navigator.serviceWorker.controller` attivo; nessuno script di terze parti sulla home con `ANALYTICS_SRC` vuota. Dopo aver cambiato `index.html`, un reload con il SW attivo vede il marker nuovo (network-first, nessuna versione vecchia); il test offline desktop+mobile vede «Sei offline».
- Analisi: con `ANALYTICS_SRC` vuota nessun tag `async`; con un valore esattamente un tag `async`; il client copre i quattro eventi, l'allowlist `filmId`/`cinemaSlug`/`city`/`region`, il payload sporco, il sink assente/rotto e l'assenza di cookie/storage/fetch.
- Privacy: `PRIVACY_VERSION` 1.2 e data `2026-12-10` coincidono tra `legal.js` e `docs/legal/privacy-policy.md`; la policy nomina Fly.io, GitHub, OpenFreeMap, MapLibre, OpenStreetMap, unpkg.com, gli host delle locandine e i link a Google Maps; l'analisi è dichiarata spenta, senza fornitore, come da decisione utente.
- Sicurezza: path traversal bloccato in `spa_fallback` e nelle rotte `seo`; `ANALYTICS_SRC` solo `https://`; valori HTML escapati e JSON-LD con `</` neutralizzato; nessun segreto o `.env` nel perimetro.
- Gate: `make lint`, 287 backend, 13 deploy, 161 app, 728 scraper raccolti con exit 0, export web, 39 Playwright passed + 1 skip, `expo-doctor` 20/20.

Applica: `/ship applica i P0/P1 di docs/reviews/v1-web-distribuzione-2026-12-10.md`

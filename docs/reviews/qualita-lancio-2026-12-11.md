# Referto — Checklist di lancio (product.md §6)

> Verificato su main (a1b0d0a) (2026-12-11).
> Passo 13 di [`../briefs/v1-qualita-lancio/plan.md`](../briefs/v1-qualita-lancio/plan.md);
> checklist: [`../product.md`](../product.md) §6. Il piano indicava
> `docs/reviews/qualita-lancio-2026-12-08.md`: la verifica è stata eseguita il `2026-12-11`,
> quindi il file usa la data vera. Deviazione dichiarata qui.

## Esito in una riga

**5 punti `PUBBLICATO`, 3 punti `RIMANDATO`** (legale, qualità/LCP, misura). La v1.0 non è
pubblicabile oggi: codice e gate dell'app sono verdi, ma tre criteri di prodotto non sono
soddisfatti. I tre sono già tracciati: P1 LCP in `problemi-aperti.md`, P2 footer legale in
`problemi-aperti.md`, scelta del fornitore di misura U3 in `release-v1.md`.

## Gate eseguiti (`a1b0d0a`, `2026-12-11`)

```text
$ cd app; npx jest
Test Suites: 37 passed, 37 total
Tests:       250 passed, 250 total
Time:        11.301 s

$ cd app; npx expo export --platform web
Web Bundled 805ms index.js (641 modules)
Exported: dist

$ cd app; npx playwright test
Running 58 tests using 8 workers
2 skipped
56 passed (25.9s)

$ cd app; npx expo-doctor
20/20 checks passed. No issues detected!

$ make check-console
Messaggi di console ASCII: OK
```

Backend e scraper non sono stati toccati in questo ciclo: `make test` e `make test-scraper`
sono **`N/A`** (come dichiarato nel piano, §How to resume). I conteggi restano **287** e
**728**, letti con `pytest --collect-only` il `2026-12-11`.

## I punti del `product.md` §6

| # | Punto | Esito | Prova in breve |
|---|---|---|---|
| 1 | Legale | **RIMANDATO** | titolare e contatti dichiarati, ma il footer legale è montato solo nella Home e la rotta `Legal` esiste solo in `FilmsStack`: da Cerca e Località non si raggiungono (`app/src/screens/FilmsTab.js:420`, `app/App.js:106-123`, `docs/problemi-aperti.md:42-44`) |
| 2 | Copertura | **PUBBLICATO** | registro 849 sale su 20 regioni, 30 coperte, 8 escluse, 792 in attesa, 19 stagionali, nessuno stato vuoto; `--check` esce 0 |
| 3 | Freschezza | **PUBBLICATO** | `/api/v1/dataset` → `is_stale=false` (27,3 h su 36 h), sentinella ultima run verde; due sale a zero note e documentate |
| 4 | Scala | **PUBBLICATO** | città salvata riletta senza chiedere la posizione (`CityContext.test.js:54`; smoke `:165`); `GET /showings?city=Perugia` → 147.884 byte |
| 5 | Qualità | **RIMANDATO** | AA verde, stati espliciti e nessun `pageerror`; LCP **3,131 s** Lighthouse e **2,616 s** Playwright 4G, sopra il criterio di 2,5 s |
| 6 | Misura | **RIMANDATO** | misura predisposta ma spenta: `ANALYTICS_SRC` vuota, fornitore non scelto (U3), privacy 1.2 dichiara nessuna misura attiva |
| 7 | Distribuzione | **PUBBLICATO** | `robots.txt` `200 text/plain`, `sitemap.xml` con 63 URL, manifest con icone 192/512 e service worker, OG/Twitter sulla home |
| 8 | Documentazione | **PUBBLICATO** | `docs/index.md` è l'ingresso dello stato di oggi; diario aggiornato (passo 14); conteggi allineati a 250 + 287 + 728 + 13 = **1.278** |

## Dettaglio punto per punto

### 1. Legale — RIMANDATO

- Titolare del trattamento dichiarato come persona fisica: `app/src/constants/legal.js:25-26`
  (`Andrea Cestelli`, `Sansepolcro (AR)`), con la frase «persona fisica» a `:37`. Contatto
  pubblico valorizzato a `:30` (`cineposto@protonmail.com`).
- Privacy, termini e note legali esistono come schermate (`app/src/screens/LegalScreen.js:92`)
  e come copie d'archivio (`docs/legal/`).
- **Non sono raggiungibili da ogni schermata**: `AppFooter` è importato e montato solo in
  `app/src/screens/FilmsTab.js:28,420`; la rotta `Legal` esiste solo nello stack dei Film
  (`app/App.js:111`), non in `SearchStack` (`app/App.js:116-123`) né nella tab Località. Il
  test E2E del footer parte solo dalla Home (`app/e2e/smoke.spec.js:618`). È lo stesso P2
  aperto in `docs/problemi-aperti.md:42-44`.
- Anche sul web la SPA monta il footer solo nella Home: le pagine film e cinema non offrono il
  percorso legale.

### 2. Copertura — PUBBLICATO

- `scraper/data/cinemas_master.json`: **849 voci**, **20 regioni**, nessuno `status` vuoto;
  ripartizione `covered=30`, `excluded=8`, `pending=792`, `seasonal=19`; `meta.counts.total=849`.
- Catene nazionali presenti nel registro: `The Space Cinema=22`, `UCI=18` + `UCI Cinemas=2`,
  oltre alle catene minori (`Odeon`, `Notorius`, `Cineplexx`). La completezza delle catene è
  quella verificata dal ciclo `v1-registro-sale`, chiuso e tracciato in
  `docs/release-v1.md:128` (`849 sale verificate su 20 regioni`); nessun confronto esterno è
  stato rifatto in questa sessione.
- Validazione eseguita: `python -m scraper.tools.ingest_cinemas --check` (da `scraper/`) →
  `[check] registro coerente: scraper/data/cinemas_master.json`, exit 0. Il comando è
  documentato in `docs/scraper/copertura.md:57-59`.

### 3. Freschezza — PUBBLICATO

- `GET https://cineposto.fly.dev/api/v1/dataset` (letto il `2026-12-11` alle 12:24 Europe/Rome)
  → `is_stale=false`, `age_hours=27.3`, `stale_after_hours=36`,
  `latest_scraped_at=2026-12-10T08:04:53.562516+00:00`, `cinemas=26`, `sources=26`.
- Sentinella: `gh run list --workflow=prod-health.yml --limit 3` → ultima run
  `2026-12-11T02:47:14Z`, conclusione `success` (le due precedenti sono verdi).
- Sale mute: il dataset espone `showings=0` per **`cinema-teatro-astra-san-giustino`** e
  **`sant-angelo-cinematografo`**. Entrambe sono note e documentate:
  `docs/scraper/copertura.md:293-303` (Astra San Giustino occasionale, archivio 2025;
  Sant'Angelo con settimana vuota su CineGatti) e `docs/problemi-aperti.md:165-167` (Astra San
  Giustino). Ed Lewis, a zero nella run del `2026-12-05`, oggi ha 1 spettacolo.
- Nota di stato: la produzione serve 26 fonti, mentre l'output committato ne contiene 30. È
  coerente con la produzione ferma al `2026-12-10` descritta in «Produzione e deploy» qui sotto;
  l'allineamento arriva con il deploy e la run successivi.

### 4. Scala — PUBBLICATO

- La città già scelta viene riletta e mostrata subito, senza richiedere la posizione:
  `app/src/context/CityContext.js:156-162`; test dedicato
  `app/src/context/__tests__/CityContext.test.js:54` («rilegge la città salvata e non chiede la
  posizione»). Il primo paint non aspetta né catalogo né permesso:
  `app/src/context/CityContext.js:172-176`.
- Verifica end-to-end: `app/e2e/smoke.spec.js:165` «La città scelta resta al riavvio» passa su
  mobile e desktop.
- Risposta API per una città: `GET /api/v1/showings?city=Perugia` →
  `status=200`, `bytes=147884`, `X-Total-Count=169`, sotto il tetto di 500 KB
  (`docs/backend/api.md` §4.12).

### 5. Qualità — RIMANDATO (LCP)

Il punto è `RIMANDATO` perché il criterio **LCP < 2,5 s su 4G simulato** non è raggiunto.

- **Accessibilità AA**: `app/e2e/a11y.spec.js:91,96,104` verifica Home, dettaglio film e
  Località **dopo i dati** con axe (`violazioniGravi` → `[]`); la suite Playwright è verde su
  mobile e desktop. Target interattivi a 44 px su mobile e 24 px su desktop (`:114-145`) e focus
  da tastiera visibile (`:147-164`) verificati.
- **LCP**: Lighthouse mobile first-run **3,131 s** (peggiore di due run; era 6,30 s l'8
  dicembre); Playwright CDP 4G (1,6/0,75 Mbps, 150 ms) + CPU 4x first-run **2,616 s** (due run
  2,616 / 2,608 s; con il codice ripristinato dopo le due leve scartate la distribuzione
  osservata resta ~2,68-2,72 s). Fonte: `docs/briefs/v1-qualita-lancio/plan.md:42-72` e P1 in
  `docs/problemi-aperti.md:20-22`. Il collo di bottiglia è il bundle iniziale
  (986 KB raw / 270 KB gzip), non le immagini (massimo poster 97.223 byte).
- **Errori in console**: `app/e2e/smoke.spec.js:67` raccoglie i `pageerror` e li asserisce vuoti
  (`:162` e seguenti, 56 test verdi). La suite non intercetta `console.error`: limite
  dichiarato. Resta noto il warning `pointerEvents` di React Navigation, che è un warning e non
  un errore (`docs/problemi-aperti.md:102-110`).
- **Stati espliciti**: `Skeleton`, `EmptyState`, `ErrorState`, `OfflineNotice` hanno test
  dedicati (`app/src/components/__tests__/states.test.js:11-70`) e sono usati da tutte e
  quattro le schermate (`FilmsTab.js:257-398`, `LocationTab.js:171-280`,
  `MovieDetailScreen.js:209-529`, `SearchTab.js:154-203`).

### 6. Misura — RIMANDATO

- La misura cookieless è **implementata ma spenta**: `backend/app/config.py:128` inizializza
  `analytics_src = ""`; l'iniezione avviene solo se il valore è valorizzato
  (`backend/app/services/seo_service.py:302-303`); `docs/deploy.md:127` lo dichiara spento.
- Il fornitore non è ancora scelto: U3 è aperto in `docs/release-v1.md:143`. La privacy 1.2
  dichiara «Oggi CinePosto non attiva alcuna misura di analisi»
  (`app/src/constants/legal.js:105`, copia in `docs/legal/privacy-policy.md:73`).
- Di conseguenza oggi non c'è «un modo per sapere quante persone aprono la home e quale film
  guardano». Nessun banner di consenso è necessario (nessun cookie), ma il punto resta
  `RIMANDATO` finché la misura non viene accesa con il fornitore scelto.

### 7. Distribuzione — PUBBLICATO

Verifiche live su `https://cineposto.fly.dev` (curl del `2026-12-11`):

- `GET /robots.txt` → `200`, `content-type: text/plain; charset=utf-8`, 87 byte,
  `User-agent: *`, `Allow: /`, `Disallow: /api/`, `Sitemap: https://cineposto.fly.dev/sitemap.xml`.
- `GET /sitemap.xml` → `200 application/xml`, XML valido, **63 URL**, tutte con `lastmod`.
- `GET /manifest.json` → `200`, `application/manifest+json`, `name`/`short_name` «CinePosto»,
  `start_url: /`, `display: standalone`, icone 192×192 e 512×512.
- `GET /icon-192.png` → `200 image/png` 10.323 byte; `GET /icon-512.png` → `200 image/png`
  35.750 byte; `GET /og.png` → `200 image/png` 67.448 byte (1200×630).
- `GET /sw.js` → `200`, `text/javascript`, `cache-control: no-cache`, 4.047 byte.
- `GET /` → `og:title`, `og:description`, `og:image` (`/og.png` 1200×630), `twitter:card`,
  `manifest`, `theme-color` e registrazione del service worker.
- Limite dichiarato: il copy di manifest/OG dice ancora «Umbria»; è coerente con le 26 sale
  umbre, non con il perimetro nazionale. Non è un difetto tecnico del punto 7, ma va deciso
  col lancio nazionale.

### 8. Documentazione — PUBBLICATO

- `docs/index.md` è l'ingresso unico e racconta lo stato di oggi (PWA, SEO, misura spenta,
  registro, API, app).
- `docs/stato-e-diario.md` ha in coda la riga della sessione del `2026-12-11` (passo 14), con i
  numeri veri, il passo 9 aperto e il deploy rimandato.
- Conteggi reali al `2026-12-11`: app **250** (37 suite), backend **287**, scraper **728**,
  deploy **13**, totale **1.278**; Playwright **58** (56 eseguiti + 2 skip). Allineati in
  `README.md:23`, `AGENTS.md:32`, `docs/app/overview.md:3-6,481-494`,
  `docs/panoramica.md:5,144`, `docs/development.md:3-5,178,231-234` e
  `docs/development-windows.md:3-4,105`.
- Nota: il piano del ciclo, nei passi 10 e 11, cita **248** test Jest, misurati prima del
  commit `a1b0d0a` che ha aggiunto 2 test (`test(app): copre il timeout della posizione`). Il
  conteggio vero è **250**; il piano non è stato riscritto oltre le righe `Stato:` dei passi
  13 e 14, per rispettare il perimetro del brief.

## Produzione e deploy

**Il sito in produzione non serve questo HEAD.** `GET https://cineposto.fly.dev/` carica
`_expo/static/js/web/index-9779afe92c10021b6a176054bc9b5304.js`, mentre l'export locale di
`a1b0d0a` produce `index-d055218eb6f81870c32112dfb6c92cac.js`; manifest e service worker hanno
`last-modified: Thu, 10 Dec 2026 14:36:15 GMT`. È la build del `2026-12-10` (`6b5d029`, immagine
`deployment-01M9H0K6712KEMJC1NTHGAQGG6`) descritta in `docs/stato-e-diario.md:927-934`.

Misura su rete vera, cache vuota, del `2026-12-11`: primo testo a **3,0 s** e LCP **3,16 s** in
produzione, contro **0,4 s** dello stesso HEAD in locale. Causa: in `6b5d029` `CityContext`
chiama `setReady(true)` solo dopo il permesso di posizione; il HEAD attuale imposta `ready` prima
di catalogo e posizione (`app/src/context/CityContext.js:156-176`), quindi l'invito città è
subito leggibile. **Il deploy di `a1b0d0a` è rimandato a dopo la review (decisione dell'utente):
è un'azione aperta, non un fatto.** La produzione serve inoltre 26 fonti contro le 30
dell'output attuale: anche questo si allinea con deploy e run successivi.

## Azioni aperte prima del lancio

1. **Deploy** della `main` corrente dopo la review, con verifica di bundle servito, 30 fonti e
   primo paint (oggi la produzione è la build del `2026-12-10`).
2. **Passo 9 / P1 LCP**: soddisfare `< 2,5 s` o rinegoziare il criterio in modo esplicito; il
   numero attuale è 3,131 s Lighthouse e 2,616 s Playwright 4G.
3. **Punto 1 legale**: footer e rotta `Legal` in tutti gli stack/schermate (Cerca e Località
   comprese), con test che parta da ognuna.
4. **Punto 6 misura**: scegliere il fornitore (U3), attivare `ANALYTICS_SRC` e nominarlo in
   privacy policy; fino ad allora il criterio resta `RIMANDATO`.
5. **Freschezza**: ricontrollare la run del giorno prima del deploy; al momento della verifica
   il dataset è a 27,3 h (soglia 36 h) e la sentinella è verde.

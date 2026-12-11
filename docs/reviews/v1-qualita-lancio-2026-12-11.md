# Referto - Qualita' e lancio (2026-12-11)

> Verificato su main (`b790d13`) il `2026-12-11`. Review in sola lettura: nessun file
> modificato durante la verifica. I fix entrati dopo questa fotografia sono elencati in
> fondo, sotto "Aggiornamento".

## Verdetto

**BLOCK** — cinque P1: LCP sopra il criterio, legale non raggiungibile da ogni schermata,
pagina dichiarata in inglese, target della mappa sotto i 44 pt, URL della Home con
`undefined`. Inoltre il piano dichiarava 248 test dove l'output ne da' 250, e il diario
dichiarava 48 `accessibilityLabel` dove ce ne sono 44.

## Riproducibilita' della misura LCP

La prima stesura di questa review riportava LCP `2,199 s` (Lighthouse) e `2,224 s`
(Playwright), in contraddizione con i `3,131 s` e `2,616 s` dichiarati nel piano. La
contraddizione e' stata sciolta ripetendo la misura sullo stesso build, con i flag scritti
per intero e la macchina libera:

| Strumento | Run 1 | Run 2 | Peggiore |
|---|---:|---:|---:|
| Lighthouse 13.8.0, `--form-factor=mobile --screenEmulation.mobile=true --throttling-method=simulate --throttling.cpuSlowdownMultiplier=4` | 3.019 s | 3.043 s | **3,043 s** |
| Playwright + CDP, 1,6/0,75 Mbps, latenza 150 ms, CPU 4x, primo avvio | 2.572 s | 2.600 s | **2,600 s** |

Elemento LCP in entrambi: il paragrafo dell'invito citta', non un'immagine. Il `2,199 s`
non e' riproducibile con i flag dichiarati e non si usa. **Il criterio `< 2,5 s` non e'
raggiunto su nessuno dei due strumenti.**

## Esiti per punto

| Punto | Esito | Prova |
|---|---|---|
| 1. Baseline | PASS con nota | `docs/reviews/qualita-lancio-baseline-2026-12-11.md:3` dichiara la misura su `7d42892`: precedente al primo commit di interfaccia (`71d0e3e`). Contiene i quattro numeri. Il file è stato rinominato dal vecchio nome `-2026-12-08` perché la misura è del 12-11. |
| 2. axe dopo i dati | PASS | `app/e2e/a11y.spec.js:57` attende le card, `:99` il bottone share, `:107` le righe cinema; fixture `app/e2e/fixtures/api.json` (26 cinema, 8 spettacoli). `npx playwright test e2e/a11y.spec.js`: 11 passati, 1 skip. |
| 3. Stati vuoto/errore/offline | PASS con P2 | `FilmsTab.test.js:119-179`, `MovieDetailScreen.test.js:196-232`, `LocationTab.test.js:128-154`; `states.test.js` copre i quattro componenti. Il dettaglio offline montava `<OfflineNotice />` senza azione: P2. |
| 4. Target >= 44 pt / 24 px | FAIL | Definiti in `app/src/constants/theme.js:46-49` e bloccati da `theme.test.js:33-36`, ma solo la Home era misurata (`a11y.spec.js:114-145`). Mappa: marker 40x40 (`mapHtml.js:26`) e cluster da raggio 18 (diametro 36); i test asserivano 40, quindi bloccavano il valore sbagliato. |
| 5. Numeri nei documenti | PASS sui documenti, P2 su piano e diario | `npx jest --ci --silent`: 250 test, 37 suite. `README.md:23`, `AGENTS.md:30-32`, `Makefile:72-81`, `docs/app/overview.md`, `docs/panoramica.md`, `docs/development.md`, `docs/development-windows.md` dicevano 250/287/728/13, totale 1.278: tornavano. Il piano diceva 248 e 223; il diario diceva 48 label contro 44 reali. |
| 6. Test indeboliti | PASS | `git diff 7d42892..HEAD -- app/src app/e2e`: nessuna asserzione cancellata. `2eae901` sostituisce `getByLabelText` con `getByTestId` ma aggiunge `toHaveAccessibleName`; `758db8a` porta le asserzioni esatte da 36 a 40 e da 2 a 3 colonne: cambio di comportamento, non indebolimento. |
| 7. Checklist `product.md` §6 | 5 PUBBLICATI / 3 RIMANDATI | Legale RIMANDATO (footer e rotta solo in Films); copertura PUBBLICATA (registro 849 sale, 20 regioni, 30 covered, 8 excluded, 792 pending, 19 seasonal; `ingest_cinemas --check` exit 0); freschezza PUBBLICATA (`is_stale=false`, 27,6 h su 36, sentinella verde); scala PUBBLICATA (`/showings?city=Perugia` 147.884 byte); qualita' RIMANDATA (LCP) e target mappa; misura RIMANDATA (`ANALYTICS_SRC` vuota); distribuzione PUBBLICATA con riserva (`/oggi/undefined`, `og:image` su TMDB); documentazione PUBBLICATA con i P2 sopra. |
| 8. Coerenza col piano | PASS su TODO, P2 sullo stato | Passo 9 `TODO` con numeri e decisione in `plan.md:42-72` e `problemi-aperti.md:20-22`; passi 0-8 e 10-14 `DONE`. Il blocco "Stato al 2026-12-11 (ripresa)" diceva ancora 10-14 TODO con 223 test; il passo 13 puntava a `qualita-lancio-2026-12-08.md` mentre il file e' `2026-12-11.md`. |
| 9. Deploy aperto | PASS | Live: `GET /` carica `index-9779afe9...js` (10 dicembre, build `6b5d029`); l'export a HEAD produce `index-d055218e...js`. Il deploy e' dichiarato come azione aperta, non come fatto. |

## P0

Nessuno.

## P1

- **LCP sopra il criterio.** `docs/problemi-aperti.md:20-22`, criterio in `plan-brief.md:22,56`.
  Misura riproducibile: 3,043 s Lighthouse mobile simulato, 2,600 s Playwright 4G+CPU 4x.
  Leve misurate e scartate: subset del font Ionicons (tenuta, −1,1 s), shell + chunk della
  Home (+81 ms), `expo-location` dinamico (−3 KB gzip, LCP invariato). Da decidere: soddisfare
  il criterio con un intervento architetturale (pre-render della prima schermata) o
  rinegoziarlo per iscritto.
- **Legale raggiungibile da ogni schermata.** `app/App.js:111`, `FilmsTab.js:420`: footer
  solo in Home, rotta `Legal` solo in `FilmsStack`, assente in `SearchStack:116-122`; la tab
  Localita' non aveva stack. Da Cerca e Localita' non si raggiungevano privacy, termini,
  note, contatti, contro `product.md:100-101`.
- **Lingua della pagina.** `backend/app/services/seo_service.py:325` non toccava il tag:
  export e live dichiaravano `lang="en"`. Il test `backend/tests/test_seo_injection.py:25`
  usava una fixture con `lang="it"`, quindi non poteva vedere il difetto.
- **Target della mappa.** `app/src/components/mapHtml.js:26`: marker 40 px e cluster da
  36 px contro i 44 del brief; `mapHtml.test.js:40-42` e `smoke.spec.js:370-423`
  asserivano il valore sbagliato.
- **URL della Home.** `app/App.js:88`: `FilmsHome` su `oggi/:date` con data `undefined`:
  dopo il mount l'URL diventava `/oggi/undefined`, mentre canonical e sitemap dicono `/`.

## P2

- Piano con conteggi vecchi (248/223) e blocco di ripresa non aggiornato; passo 13 con il
  path `qualita-lancio-2026-12-08.md` invece di `2026-12-11.md`.
- Diario con 48 `accessibilityLabel` contro 44 reali.
- Dettaglio offline senza "Riprova" (`MovieDetailScreen.js:257`).
- `smoke.spec.js:126` dice "2 o 6 colonne" (la costante e' 3) e `:416-419` parla di 36 px
  per i marker (oggi 44).
- `smoke.spec.js:67` raccoglie solo `pageerror`, non `console.error`: "zero errori in
  console" non e' verificato meccanicamente.
- `seo_service.py:154-162`: `og:image` dei film su `image.tmdb.org` invece che dal nostro
  dominio.
- `docs/index.md:3` dice "cinema dell'Umbria" mentre `product.md:141` dichiara il prodotto
  nazionale.
- Baseline chiamata `2026-12-08` con misura del `2026-12-11`.

## Gate

- `cd app; npx jest --ci --silent` -> 37 suite, 250 test, exit 0.
- `cd app; npx playwright test` -> 56 passati, 2 skip, exit 0.
- `cd app; npx expo export --platform web` -> exit 0, `index-d055218e...js` 986 KB, 5 chunk.
- `cd app; npx expo-doctor` -> 20/20.
- `make check-console` -> OK.
- `cd scraper; python -m pytest tests --collect-only -q` -> 728.
- `docker compose run --rm -T backend python -m pytest tests --collect-only -q` -> 287.
- `python -m pytest deploy/tests --collect-only -q` -> 13.
- `cd scraper; python -m scraper.tools.ingest_cinemas --check` -> exit 0.
- Live: `/robots.txt` 200, `/sitemap.xml` 200 con 63 `<loc>`, `/manifest.json` 200,
  `/sw.js` 200, icone e `/og.png` 200; `/api/v1/dataset` `is_stale=false`, 27,6 h, 26 fonti.
- `git status --porcelain` -> vuoto.

Comandi falliti o limitati, riportati come prova: `python -m pytest` locale senza `fastapi`
(usato il container `backend`); `npx lighthouse` senza `CHROME_PATH` non trova Chrome (con il
Chromium di Playwright esegue); `HEAD` su `/manifest.json` e `/sw.js` risponde 405, mentre
`GET` risponde 200.

## Cosa resta aperto

1. **Deploy**: la produzione serve `6b5d029` del 10 dicembre; HEAD non e' online.
2. **LCP**: 3,043 s / 2,600 s contro il criterio di 2,5 s; serve una decisione scritta.
3. **Misura attiva (U3)**: fornitore non scelto, `ANALYTICS_SRC` vuota; criterio `RIMANDATO`.
4. **Copertura visibile**: il registro ha 849 sale ma solo 30 sono `covered` e la produzione
   serve 26 fonti; il divario con le 300-400 sale promesse resta aperto.
5. **P2**: quelli elencati sopra.

## Aggiornamento (dopo la fotografia)

Fix e decisioni entrate dopo questa review:

- LCP (P1): criterio **rinegoziato per iscritto il `2026-12-11`** con decisione esplicita, non
  raggiunto: 2,600 s Playwright CDP (peggiore di due run), 3,043 s Lighthouse mobile simulato
  come diagnostica più severa e non gate. La misura attiva resta `RIMANDATO` per scelta (U3 non
  scelto). Dettaglio in `docs/briefs/v1-qualita-lancio/plan-brief.md` (Q3 e criterio 5) e
  `docs/product.md` §6/§9.
- `2dc5a6e` `fix(backend): dichiara la lingua italiana nell'HTML servito` (P1 lingua).
- `a61808f` `fix(app): rende il legale raggiungibile da ogni schermata principale` (P1 legale).
- `5e0d35d` `fix(app): la Home senza data resta sulla radice, mai /oggi/undefined` (P1 URL).
- `b7c6051` `fix(app): porta a 44 px i target della mappa` (P1 target).
- `301ba26` `fix(app): dichiara la lingua italiana della pagina web` (P1 lingua, lato app:
  `app.json` `web.lang` e assegnazione a runtime; da solo non basta senza il backend).
- `4dc4543` `fix(app): il dettaglio offline offre Riprova` (P2 stato offline).
- `a306d53` `fix(app): lo smoke intercetta anche gli errori di console` (P2 verifica console).
- `1ffee4b` `fix(backend): og:image dei film passa dal proxy locandine` (P2 distribuzione).
- Baseline rinominata `docs/reviews/qualita-lancio-baseline-2026-12-11.md` e riferimenti
  aggiornati (P2 nome della baseline); conteggi, piano e `docs/index.md` allineati nello stesso
  giro (P2 documentazione).

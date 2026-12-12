# CinePosto — Stato attuale e diario

> Verificato su `main` (`69de8b1`, 2026-12-12): 296 test backend, 735 scraper, 260 app (37 suite),
> 16 deploy (1.307 totali); Playwright 68 (66 eseguiti + 2 skip previsti), `expo-doctor` 20/20.

**Come si usa questo file.** La sezione «Stato attuale» è una fotografia di oggi e si **riscrive**
quando cambia. La sezione «Diario» è **append-only**: si aggiunge in coda, non si riscrive mai il
passato e non si cancellano le righe precedenti.

## Stato attuale

**Cosa funziona end-to-end**: lo scraping delle sale coperte, il backend FastAPI, l'app Expo su
web, iOS e Android dalla stessa codebase e il **web installabile come PWA**. Il web è una SPA con
head iniettato dal backend (SEO), `robots.txt` e `sitemap.xml` generati dal DB, manifest e service
worker con pagina «Sei offline»; la misura è predisposta e spenta. La CI testa backend, scraper,
app (Jest e Playwright), export web e deploy a ogni push.

| Area | Stato | Dove |
|---|---|---|
| Scraper | 30 sale coperte dal registro, 735 test | `scraper/copertura.md` |
| Backend | 12 endpoint REST + 4 rotte web (SEO/PWA), 296 test | `backend/api.md` |
| App | web + iOS + Android, 260 test Jest, 68 Playwright (66+2), PWA e offline | `app/overview.md` |
| Deploy | online su Fly.io (`cineposto.fly.dev`), la produzione serve la release v19 (immagine `deployment-01M9JTFVZTAAPP6GYR7N4XX46V`) del 2026-12-11, con il fix del registro, SEO e PWA, job con retry e sentinella; run manuale del 2026-12-11 con 60 film e `is_stale=false`; i fix del 12 dicembre non sono ancora in produzione | `deploy.md` |
| Misura | spenta: `ANALYTICS_SRC` vuota, sink inerte, nessun cookie; privacy 1.2 | `app/overview.md` |

**In corso / prossimo passo**: i sei sprint della v1.0 sono `DONE` e il web è online in **soft
launch** su `cineposto.fly.dev`. La produzione serve la release v19 (immagine
`deployment-01M9JTFVZTAAPP6GYR7N4XX46V` del `2026-12-11`, con il fix del registro); i fix del
`2026-12-12` (copy nazionale, glyph dei cluster, Località senza città, patch Expo) sono su `main`
con CI verde (`69de8b1`) ma non ancora deployati. Il prossimo passo è la copertura: **30 sale
coperte su 4 regioni** contro le ~300-400 della decisione P11, sotto la quale il web resta in soft
launch. Poi `v1-ricavi` (U4) e `v1-store` (U5 + 150 euro); la misura U3 resta `RIMANDATO` e il
dominio resta `cineposto.fly.dev` finché non ci sono donazioni. I P2 dei cicli chiusi restano in
`problemi-aperti.md`.

**Fuori scope per scelta**: account utente, acquisto biglietti in-app, notifiche push.

## Diario

Una riga per sessione, in coda. Formato: `- **<data>** — cosa è stato fatto, decisioni, note.`

- **2026-09-21** — creata la struttura di memoria della documentazione: questo diario, il registro
  `problemi-aperti.md`, l'indice `docs/index.md` rinnovato e l'intestazione di verifica su tutti i
  documenti vivi. Nessun cambiamento al codice.
- **2026-09-21** — bonifica dei documenti (Fase 3): allineati al codice il numero di sale (8), i test
  (141 scraper + 31 backend) e gli endpoint (11); corrette le famiglie di connettori in
  `panoramica.md` e `scraper/architecture.md`, le percentuali storiche in `api.md` e
  `scraper/architecture.md`, i comandi canonici in `AGENTS.md`; rimosso `integrazione-e-fix.md`
  (il contenuto vivo era già in `app/overview.md`; la pre-aggregazione del seed è ora in
  `schema-mapping.md` §3).
  Nessun cambiamento al codice. Restano da riscrivere `backend/architecture.md` e
  `schema-mapping.md` §7 (rinviati a una Fase 3-bis).
- **2026-09-21** — chiusi i residui della bonifica documentale (Fase 3-bis): riscritti gli endpoint
  reali e lo stato in `backend/architecture.md`, ripulite la checklist e l'esempio di
  `schema-mapping.md` (path `/film/42` e `showings` piatti, `language`/`screen` presenti nel JSON),
  ridotti a vetrina `backend/README.md` e `scraper/README.md`; corretti l'esempio JSON dell'API e il
  numero di test nel `Makefile`. Aperti in `problemi-aperti.md` il healthcheck a 3 fonti su 8 e il
  commento Alembic fuorviante nel lifespan.
  Nessun cambiamento al codice.
- **2026-09-22** — repository allineato e pubblicato: `origin/main` portato a `0e81e3c` (23 commit,
  cioè `b90e5c0` più la formattazione `ruff format` dei test dei connettori schema.org: la CI
  sarebbe altrimenti nata rossa sul job scraper). Controlli locali tutti verdi (31 test backend,
  141 scraper, coverage 75%, export web + `expo-doctor` 21/21, config di produzione valida). CI
  verde su entrambi i job:
  https://github.com/Jysek/CinePosto/actions/runs/35786979140. Il trunk di lavoro è `main`.
- **2026-09-22** — chiuso il buco tra `make lint` e la CI: il target ora esegue anche
  `ruff format --check` (backend e scraper), cioè la stessa cosa del job Docker della CI; era la
  causa per cui il 22 settembre il lint locale risultava verde e la CI sarebbe nata rossa. Allineati
  `AGENTS.md` (§Definition of done) e `docs/development.md`, `development-windows.md`,
  `scraper/architecture.md`. Cancellato il branch locale residuo `chore/app-sdk-57` (già contenuto
  in `main`).
- **2026-09-23** — risolto il mojibake della console Windows (`make scrape` stampava
  `JSON aggiornati in scraper/output/ â€” ora: make seed`): i messaggi di `make` e degli script sono
  ora ASCII (era un problema di codifica console, non di battitura), con il nuovo target
  `make check-console` che impedisce regressioni e gira anche in CI; nota di troubleshooting in
  `development-windows.md` §9.
- **2026-09-23** — console dell'app pulita dai warning del nostro codice: il titolo dell'hero usa la
  shorthand `textShadow` al posto delle prop `textShadowColor/Offset/Radius` (deprecate in RN 0.86),
  lo splash usa `Platform.OS !== 'web'` per `useNativeDriver` (su web faceva ripiegare l'animazione
  sul thread JS con un warning) e la View di `FilmsTab` usa `style.pointerEvents` invece della prop
  deprecata. Verificato con Playwright sul dev server (i tre warning nostri non compaiono più) e a
  occhio su web: ombra e animazione invariate (screenshot prima/dopo identici, anche sull'export di
  produzione). Resta un warning equivalente dalla tab bar di React Navigation (voce in
  `problemi-aperti.md`); il messaggio su React DevTools è informativo e resta.
- **2026-09-23** — corretti i commenti che descrivevano codice inesistente: il docstring del
  `lifespan` non cita più Alembic (non configurato, e `create_all` non migra lo schema esistente) e
  dice il limite reale; sweep dei commenti "in prod / MVP / TODO" su backend e scraper con verdetti
  riportati in chat. Voce chiusa in `problemi-aperti.md`.
- **2026-09-23** — healthcheck esteso da 3 a 8 fonti: aggiunti i controlli per Zenith, Nuovo
  Cinema Castello, Concordia, Metropolis e la risoluzione del venue di The Space Terni; estratta
  `has_failures()` e creato `scraper/tests/test_healthcheck.py` (prima il file non aveva test, ed è
  la ragione per cui i 5 connettori nuovi non erano stati monitorati). Rimossa la voce da
  `problemi-aperti.md`. In più, a run reale erano emersi due falsi positivi (Concordia risponde
  in ~11s ma il check aveva timeout 10s; Castello con SSL transitorio): allineati timeout
  (`REQUEST_TIMEOUT`) e retry per errori di rete (`REQUEST_RETRY`/`RETRY_BACKOFF`, solo su
  eccezioni, mai su status HTTP) alle condizioni degli stessi connettori. Giro reale: 8/8 OK,
  exit 0.
- **2026-09-24** — ricontrollo del contenuto dei documenti vivi (16 file dichiaravano
  `Verificato su 0c56a7e` senza essere stati riletti): corretti i path inesistenti in
  `backend/api.md` (`app/api/client.js` → `app/src/api/api.js`, `app/api/schemas.js` inesistente)
  e l'esempio di PostModernissimo in `api.md`/`schema-mapping.md` (indirizzo e coordinate non
  allineati a `config.py`); allineati anche la tabella "Quando caricare cosa" e i default CORS di
  `api.md`, la tabella del client e i loghi in `app/overview.md`, i nomi delle fixture nel README
  dei connettori, i percorsi del deploy in `scraper/architecture.md`. Numeri aggiornati a 149 test
  scraper e 180 totali (panoramica, development-windows, README, AGENTS.md). Eseguito davvero
  `make prod-test` (Caddy + TLS self-signed, 8443 OK); emerso che `make prod-down` fallisce senza
  le variabili d'ambiente: nuova voce in `problemi-aperti.md` (proposto fix nel Makefile, non
  toccato in questa fase). Intestazioni aggiornate ai commit di correzione; per
  `development-windows.md` §5 e per le schede connettori resta dichiarata esplicitamente la parte
  non rieseguita (markup dei siti non ri-verificato, nessuno scraping live).
- **2026-09-24** — fix di `make prod-down` (proposto e approvato nella sessione del ricontrollo):
  `compose.prod.yaml` pretende `ADMIN_TOKEN`/`CORS_ORIGINS` con `:?` gia' all'interpretazione del
  file, quindi anche un `down` falliva; estratte le variabili fittizie in `PROD_DUMMY_ENV` e
  usate in `prod-test` e `prod-down` (stessi valori di prima per `prod-test`). Verificato:
  `make prod-test` → 8443 OK, `make prod-down` → exit 0. Voce cancellata da
  `problemi-aperti.md`; nota obsoleta rimossa da `deploy.md`.
- **2026-09-23** — fusi i doppioni di film già nel DB: la chiave naturale del backend ora unisce
  `&`/`e` e adotta l'anno nullo, e un nuovo script di manutenzione
  (`python -m app.maintenance.dedup_films`, dry-run di default) ricalcola le chiavi e fonde i gruppi
  certi (nel DB: le due righe di `AMORI & INCANTESIMI 2` / `Amori e incantesimi 2` → una sola, con
  gli orari della run più recente 16:00: 4 showings ri-assegnati, 4 scartati, 1 riga rimossa) con
  report di ciò che scarta e dei candidati da approvare a mano con `--merge`. Verificato su API
  (`/film/oggi` e `/film/search` → una voce sola) e home dell'app (una scheda). Restano aperti i
  duplicati da varianti di titolo fra fonti diverse (coppie 29/68 `CARS` e 42/53 `Talking Tom
  Heroes`) e i residui delle run passate.
- **2026-09-23** — lo scraper non pubblica più due volte lo stesso film: nuova fusione per
  `wikidata_id` **dopo** l'arricchimento (prima non era possibile: la dedup girava prima di
  Wikidata e due varianti arricchite avrebbero violato `UNIQUE(wikidata_id)` facendo fallire il
  seed), più una tabella di alias curata (`scraper/scraper/title_aliases.py`, prima voce: le due
  forme del titolo di *Cars* fra The Space/UCI e Metropolis); il titolo del master è scelto in
  modo deterministico (preferisce la forma non urlata). Corretto anche `normalize_title`: non
  taglia più le cifre finali e `fuzzy_match` non fonde un sequel numerato col primo film (effetto
  sui JSON di oggi: 1 film cambia `id`, `Amori e incantesimi` → `Amori e incantesimi 2`, più i suoi
  4 `film_id` in `showings.json` e la voce di stato di `movies.json`: 3 file, 7 righe). Fusa la
  coppia CARS nel DB con `dedup_films --merge 29:68 --apply` (2 showings ri-assegnati, `year=2006`
  adottato, 1 riga rimossa): `GET /api/v1/film/oggi` → 23 film con una sola scheda CARS. Test 149 →
  162. Nuove voci in `problemi-aperti.md`: sequel con numeri romani (ancora fondono) e arricchimento
  Wikidata che non aggancia i titoli urlati (radice degli alias). I JSON restano quelli del
  2026-09-20: la run di rigenerazione va fatta solo su autorizzazione esplicita.
- **2026-09-25** — rigenerati i JSON con la run di scraping autorizzata del 25/09 (40 film, 449
  showings, 0 errori di scraping, `validate_output.py` senza errori critici) e committati come
  fixture. Dalla run e dai controlli sull'app sono emersi 6 difetti/richieste, pianificati come
  `fase-15`…`fase-20` in `pianificazione/`: (1) Cars compare in 3 schede, (2) coppie doppie anche per
  Heart of the Beast/Oceania/Ultimo/The Invite per i residui del DB (82 film nel DB contro 40 nei
  JSON), (3) "Leggi di più/Mostra meno" inutile nella trama, (4) il popup della mappa non apre Google
  Maps, (5) al posto delle coordinate serve la place URL del cinema su Maps, (6) 4 descrizioni tronche
  a 103 caratteri (Naza, Una storia, Ritorno a Buenos Aires, I figli della scimmia — tutte da
  PostModernissimo). Decisioni prese: i residui del DB si **archiviano** con `removed_at`, mai si
  cancellano; al posto della sola tabella alias serve un match più robusto; le 8 place URL si
  raccolgono a mano (review dell'utente). Nota: `fase-12` è superata dalla `fase-16`.
- **2026-09-25** — fase-15: una sola scheda per *Cars*. Il giudizio «sono lo stesso film?» è unico,
  `match_cross_source` (`title_aliases.py`), con tre prove in **OR** — alias curato, `fuzzy_match`
  sulle forme grezze, `fuzzy_match` sulle forme canoniche — e non più in sequenza: prima l'alias
  sostituiva il titolo prima del confronto e spegneva il contenimento fra «Cars - Motori Ruggenti»
  e «CARS - MOTORI RUGGENTI - 20MO ANNIVERSARIO», così la riedizione del 20° anniversario restava
  in più schede. `_deduplicate_films` raggruppa inoltre per chiusura transitiva (se A~B e B~C, anche
  A e C sono lo stesso film): senza questa il numero di schede dipendeva dall'ordine dei connettori,
  perché la forma breve e «Cars – 20esimo anniversario» non si somigliano — è la forma lunga a fare
  da ponte. Nessuna voce nuova nell'alias (la terza forma la unisce il contenimento). I JSON non
  sono stati rigenerati (run live solo su richiesta): l'effetto si vedrà alla prossima run
  autorizzata; i residui del DB restano di competenza `fase-16`. I sequel con numeri romani
  («Rocky II») fondono ancora: test `xfail` che rimanda alla voce di `problemi-aperti.md`, non
  risolti qui. Test scraper 162 → 173 casi (168 funzioni).
- **2026-09-25** — CI riparata: `expo-doctor` falliva per il drift upstream del patch di `expo`
  (lockfile 57.0.24 contro `~57.0.25` richiesto dal SDK) e il job App era rosso su qualsiasi push,
  senza legame con le modifiche in corso. Aggiornato solo `package-lock.json` (`npm update expo`,
  spec `^57` invariato): `expo-doctor` 21/21 ed export web verdi. Commit `chore(app)` separato
  dalla fase-15, perché le dipendenze non si mescolano a una feature.
- **2026-09-25** — fase-16: i residui del DB si **archiviano**, mai si cancellano. Colonne
  `removed_at` su `films`/`showings`, arrivate con una migrazione `ALTER TABLE` **idempotente**
  (`app/maintenance/migrate_removed_at.py`): niente Alembic perché il DB contiene storico e non si
  ricrea dal seed. Dopo l'upsert il seed **riconcilia**: le righe non più nei JSON dell'ultima
  importazione si archiviano (film: assenza della chiave naturale `(title_normalized, year)`;
  showings: solo dentro la finestra `date_from`/`date_to` e per i cinema di `cinemas.json`), quelle
  che ricompaiono si riattivano. Guardia anti-fonte-rotta per cinema (`seed_archive_min_ratio` =
  0.5): sotto soglia l'archiviazione si salta e finisce in `skipped_cinemas`. Tutte le letture
  pubbliche filtrano `removed_at IS NULL` — compresi gli showings dei film archiviati — e `removed_at`
  non è esposto dall'API. Report `archived_*`/`reactivated_*`/`skipped_cinemas` nel return del seed
  e in `make seed`. Prima run sul DB di sviluppo: **42 film archiviati, 59 showings archiviati,
  0 riattivati, nessun cinema saltato**; seconda run: tutto a 0 (idempotente). Dall'API sono sparite
  le coppie doppie della tabella di fase-16 (Talking Tom comprese); restano le due «Cars» che
  vivono **nei JSON** (fase-15: la fusione si vedrà alla prossima run autorizzata). Test backend
  48 → 60 (archiviazione, guardia, idempotenza, filtri pubblici, migrazione).
- **2026-09-25** — registrato il rischio di duplicazione/crash del seed per `wikidata_id`, emerso
  chiudendo la fase-16: `upsert_from_scraper` risolve l'identità solo per chiave naturale
  (`film_repo.py:101`), quindi un film tornato con un titolo nuovo ma lo stesso `wikidata_id` di
  una riga già nel DB (anche archiviata) fa esplodere `make seed` con `IntegrityError: UNIQUE
  constraint failed: films.wikidata_id`; stesso esito se il `wikidata_id` arriva in update su una
  riga che non lo possiede (aggiornare la chiave di una riga trovata per wikidata aprirebbe invece
  la porta ai doppioni: scenario N/N+1/N+2 di Cars). Riprodotto in-memory, nessun dato reale toccato
  (0 conflitti sui dati del 25/09). Nessun codice cambiato in questa sessione: scritta
  `pianificazione/fase-21` — guardia di identità a due segnali (chiave naturale, poi `wikidata_id`),
  riuso della riga trovata per wikidata **senza cambiarle la chiave**, mai INSERT in conflitto
  (il conflitto si segnala, non si risolve da soli), invariante di fine seed con `identity_conflicts`
  e `duplicate_titles` nel report, già nel formato `dedup_films --merge A:B`. Voce con la prova in
  `problemi-aperti.md`.
- **2026-09-25** — **fase-21 eseguita**: guardia di identità del seed, un film = una riga.
  `upsert_from_scraper` risolve l'identità con due segnali (chiave naturale, poi `wikidata_id`): il
  film tornato con un titolo nuovo **riusa** la sua riga (mai INSERT, mai cambio di chiave né di
  titolo — la stabilità della chiave è la difesa contro i doppioni), il conflitto fra i due segnali
  non scrive `wikidata_id` da nessuna parte e si segnala. Report del seed con `identity_conflicts` e
  `duplicate_titles` nel formato `dedup_films --merge A:B` + invariante certificata a fine seed
  (0 coppie con lo stesso `wikidata_id`). Prima run sul DB reale: **0 conflitti, 0 coppie con anno
  NULL**, contatori di archiviazione a 0 (nessun dato toccato). Casi A/B/C riprodotti nei test:
  test backend 60 → 68. Voce del rischio `wikidata_id` cancellata da `problemi-aperti.md`.
- **2026-09-26** — **fase-20 eseguita**: le descrizioni tronche del PostModernissimo arrivano
  intere. Il campo `content` del payload RSC non era mai estratto (`_parse_rsc_payload` leggeva
  solo `details`/`shows`), quindi scattava sempre la meta description del CMS, tagliata a ~100
  caratteri a metà parola; ora `_extract_content` legge la sinossi intera dal payload e
  `fetch_film_detail` cerca **prima il paragrafo e poi la meta** (dal più completo al più debole).
  Aggiunta la regola di **non-degrado** (`pick_fuller_description`) nel delta e nella fusione
  cross-fonte, e `_pick_fuller_synopsis` nell'`upsert_from_scraper` del backend: una sinossi
  intera non si sovrascrive con una tronca. Un dettaglio che fallisce ora finisce in
  `ScrapeResult.errors` (fase `detail`) senza rompere la run. Nessuna run live e nessuna fetch
  diagnostica in questa sessione: i test usano fixture RSC/HTML registrate. Test scraper
  173 → 181 (180 pass + 1 xfail), backend 68 → 70. Guarigione dei dati: nei JSON ci sono **7**
  descrizioni da 103 caratteri (il caso citato era `Naza`; il dataset nel frattempo è cresciuto),
  il DB si sistema alla prossima run autorizzata + `make seed`. Restano **10 film senza
  descrizione** (`MATRIX 4K`, `Maigret, l'amore e la morte`, `Dov'è la Fiesta?`,
  `A Fox Under a Pink Moon`, `PerSo Short Award`, `Como tú me ves`, `Un solco nella terra`,
  `Indietro così!`, `Torneranno i lupi`, `Una cosa vicina`): problema diverso, annotato per una
  fase futura. Scheda nuova: `docs/scraper/connettori/postmodernissimo.md`.
- `fix(app)` **2026-09-26** — Fase 17: «Leggi di più» nella Trama del dettaglio film ora funziona.
  Il bottone compariva per qualunque sinossi oltre 120 caratteri anche quando il testo stava
  intero in 3 righe (a viewport largo 694 caratteri stanno in 3 righe: il bottone non faceva
  nulla di visibile — riprodotto su web a 1920px). Soglia in caratteri sostituita dalla misura
  dell'overflow reale: testo invisibile senza clamp misura con `onLayout` l'altezza naturale,
  confrontata con `lineHeight × SYNOPSIS_COLLAPSED_LINES` (+ tolleranza sub-pixel). Il clamp
  resta su `numberOfLines` (verificato efficace su web). Verificato su web (1920/1024/390px)
  con Playwright: no bottone se sta in 3 righe, bottone + espandi/ricompatta se sfora, nessun
  bottone per sinossi brevi; `expo-doctor` 21/21, export web verde. Verifica nativa non
  eseguibile: nessun device/emulatore disponibile (niente adb, non macOS).

- **2026-10-03** — **fase-19 eseguita**: al posto del pin di coordinate, Google Maps apre la
  **scheda del luogo salvato** (nome, foto, recensioni, orari). Nuovo campo lungo tutta la catena:
  `CINEMA_LOCATIONS` (`config.py`) → `cinemas.json` (8 place URL raccolte a mano il 2026-09-25,
  senza parametri di sessione; `generated_at` del 25/09 non toccato — evoluzione di contratto e non
  rigenerazione) → seed backend con migrazione idempotente `cinemas.maps_place_url`
  (`app/maintenance/migrate_maps_place_url.py`) → `CinemaOut` → helper
  `cinemaMapsUrl()`/`openCinemaInMaps()` in `app/src/utils/mapsUrl.js` usato da `LocationTab.openInMaps`
  (il popup della mappa erediterà l'helper con la `fase-18`, non ancora eseguita). Il campo è
  **nullable by design**: senza URL l'app cade indietro alla ricerca a coordinate (verificato a mano:
  tap su Zenith senza campo → `maps/search/?api=1&query=lat,lon`). `validate_output.py`: warning se
  mancante (campo opzionale), errore se malformata. Niente Places API di Google — 8 cinema stabili
  curati a mano bastano. Test scraper 181 → 185 (`test_maps_place_url.py`: serializer 8/8, validatore
  senza warning sul file committato, warning mancante, errore malformata), backend 70 → 77
  (`test_cinema_maps_place_url.py`: migrazione, seed persiste/null/aggiorna, API valorizzato/null).
  Verifica end-to-end con Playwright su export web: tap su Cinema Teatro Concordia (URL fornita
  dall'utente) → «Cinema Concordia - Google Maps» con panoteca e recensioni; tap su The Space Terni
  (confermato dall'utente) → scheda del luogo. Allineato `expo` 57.0.25 → 57.0.26 per la CI
  (`expo-doctor` 21/21). Tra le sessioni: una run di scraping locale (30/09) aveva toccato i JSON di
  output **senza** essere committata — le modifiche sono in `git stash` (rigenererebbero
  `generated_at` 30/09); questa fase non le ripristina, il campo viene da `config.py`.
- **2026-10-03** — **fase-18 eseguita**: il popup della mappa (il rettangolo bianco) è diventato
  interamente cliccabile e apre Google Maps. L'intero contenuto del popup è un `<a>` costruito con
  `createElement`/`setAttribute` (i testi restano in `textContent`, niente HTML concatenato) con
  `aria-label`, `target="_blank"` e `rel="noopener"`. Comportamento doppio: dentro la WebView
  nativa il click devolve l'apertura al contenitore RN via `postMessage` (tipo `openMaps`, URL
  validata HTTPS) e `CinemaMap.js` la esegue con `Linking.openURL` (errore loggato, mai crash);
  dentro l'iframe web non c'è bridge e il browser segue l'`href` in una nuova scheda, verificato
  con Playwright su export web (`make check-app-web`): tap sul marker → popup, tap sul rettangolo
  → `google.com/maps`, riga dell'elenco continua a funzionare; `expo-doctor` 21/21. La URL ha una
  sola fonte: `cinemaMapsUrl` in `utils/mapsUrl.js` (l'helper già nato con la fase-19, che qui
  si consuma così com'è), riesportato da `constants/cinemas.js` per il solo `mapHtml.js`.
- **2026-10-03** — **fase-7 eseguita**: avviso "programmazione non aggiornata" end-to-end. Nuovo
  endpoint pubblico `GET /api/v1/dataset` (conteggi + `latest_scraped_at` in ISO UTC + `is_stale`
  con soglia di 36 h in `Settings.dataset_stale_after_hours`), nuove query in
  `showing_repo`/`cinema_repo` + `dataset_service` nel rispetto del layering (nessuna query nel
  router, nessun SQL nel service) e banner `StaleDataBanner` nella home (non bloccante, degrada in
  silenzio con `console.warn` se l'endpoint non risponde). Il fuso è gestito al confine del
  dominio (i datetime naive di SQLite si assumono UTC, fuori esce solo ISO con offset). Endpoint
  REST da 11 a 12; voce chiusa in `problemi-aperti.md` e in roadmap, al suo posto aperta la voce
  sulla **fonte** di `latest_scraped_at` (`max(Showing.scraped_at)` = istante di insert, non della
  run: serve `generated_at` persistito dal seed). Verificato su web con Playwright su export web:
  dati vecchi → banner visibile, dati freschi → banner assente. 84 test backend.
- **2026-10-03** — coda della sessione fase-7: committati come fixture i JSON della run di scraping
  live del 03/10 (13:17, arrivata fuori dalla sessione; `validate_output.py` senza errori critici) —
  con essa diventa obsoleto lo `stash@{0}` della run del 30/09. Allineati i conteggi dei test
  dichiarati alla realtà misurata: **84 backend, 185 scraper (269 totali)** in `Makefile`,
  `AGENTS.md` e `README.md`.
- **2026-11-19** — **ciclo `dataset_meta`**: la freschezza di `GET /api/v1/dataset` viene dall'istante
  della run, non dall'insert. Nuova tabella `dataset_meta` (una riga: `generated_at` + `seeded_at`) con
  modello e repository; il seed legge il `generated_at` di `showings.json` **prima** di ogni scrittura
  (normalizzato in UTC naive; `ValueError` se manca, è senza offset o non è parsabile) e lo persiste
  nella stessa transazione degli showings, quindi un rollback lascia la data della run precedente;
  `dataset_service` la rilegge e `admin/dataset-info` usa la stessa fonte. Fallback dichiarato su
  `max(Showing.scraped_at)` solo per un DB seedato prima della tabella, con warning nei log: dopo un
  deploy va lanciato `make seed` (oppure si aspetta la run notturna delle 03:00). Il nome del campo API
  resta `latest_scraped_at`: cambia la fonte, non il contratto. Tappi ai buchi: test di contratto lato
  scraper (`generated_at` nei quattro output), conversione UTC sotto test, riga unica idempotente,
  zero scritture quando il file non dichiara la run. Docs: `schema-mapping.md` §3.1, `architecture.md`,
  `api.md` §4.10 (via il «limite noto»), voce cancellata da `problemi-aperti.md`. Review a tre angoli
  (correttezza, sicurezza/dati, coerenza col brief): due P1 accolti e corretti (`seeded_at` che si
  aggiorna a ogni seed, test del rollback che forza un errore dopo la scrittura della meta), P2 su
  admin/reimport/test di discriminazione chiusi; zero P0. Test: **95 backend**,
  **185 scraper + 1 xfail**.
- **2026-11-20** — CI rossa sull'ultimo commit per sola deriva di versioni, non di codice:
  `npx expo install` ha allineato `expo` a `~57.0.33`, `expo-asset` a `~57.0.21` e
  `expo-splash-screen` a `~57.0.11` (`app/package.json` e lockfile). Verifiche: `npx expo-doctor`
  21/21, `make check-app-web` con export web servito su :3000 (HTTP 200 su index e bundle, 8 cinema
  dall'API). Allineati i conteggi dei test dichiarati alla realtà misurata — 95 backend, 186 scraper
  (di cui 1 `xfail`, il sequel con numeri romani), 281 totali — in `Makefile`, `AGENTS.md`,
  `README.md`, `panoramica.md` e nella tabella «Stato attuale». Nessun cambiamento di codice.
- **2026-11-20** — PostModernissimo: la route `/extra/` non esiste più e il connettore la inseguiva.
  Il payload RSC porta le proiezioni delle rassegne anche sotto `…/extra/<slug>` (404 da almeno dieci
  giorni: gli stessi errori erano nel log del 10/11), in un record che annida la pagina buona
  `…/films/<slug>`; il filtro esistente scartava solo `/eventi/`. Due conseguenze: due errori
  `detail` a ogni run e due proiezioni con `buy_url` su una pagina 404. Ora
  `_resolve_film_permalink` risolve il permalink `/extra/` sul primo `/films/` successivo con lo
  stesso slug, **prima** della chiave di deduplica: le due voci dello stesso film si fondono
  («Prince of Broadway» 23 e 24/11 in una scheda), `source_url` punta sempre a una pagina 200 e
  nessuna richiesta parte verso `/extra/`. Senza pagina film gli orari si tengono e `source_url`
  resta assente. Riparati anche i quattro JSON dell'ultima run (link su `/films/`, via i due 404 da
  `movies.json`, `errors.json` in `.gitignore`). Test: **189 scraper + 1 xfail (190)**, **95
  backend**, 285 totali; `make lint` e `make test-scraper` verdi. Review a tre angoli
  (correttezza, sicurezza/dati, coerenza col brief): tre verdetti `ok`, un P2 accolto — la chiave
  di deduplica e' lo slug, non il permalink, cosi' due voci dello stesso film non si sdoppiano
  quando una delle due non ha pagina film. Restano due P2 noti, non toccati: la finestra di
  `_extract_shows` dipende dall'ordine dei campi nel payload, e l'accumulo degli show non guarda
  `opzioni`.
- **2026-11-20** — Review (sola lettura) del lavoro sulla route `/extra/`: referto in
  [`reviews/postmodernissimo-extra-route-20261120.md`](reviews/postmodernissimo-extra-route-20261120.md).
  Gate verde (`189 passed, 1 xfailed`, ruff pulito su scraper e backend), verdetto `PASS con nits`:
  un P1 — se la voce `/extra/` precede quella `/films/` dello stesso film e la risoluzione non trova
  la pagina film, il ramo di fusione non aggiorna il permalink e il link buono si perde — e sei P2
  su finestra di ricerca, test e allineamento del brief. Nessun codice scritto: le fix passano da
  `/ship` col referto come brief.
- **2026-11-21** — Applicato il P1 di
  [`reviews/postmodernissimo-extra-route-20261120.md`](reviews/postmodernissimo-extra-route-20261120.md):
  nel ramo di fusione per slug il permalink si completa dalla voce `/films/` successiva quando la
  risoluzione `/extra/` torna `None` (prima le date uscivano senza link pur avendo la pagina film),
  con test RED/GREEN che fallisce senza il fix. In piu': cast sui valori attributo bs4 e coalescenza
  sull'url nel test (allineamento ai tipi di pyright), `except: pass` su `close_browser()` in
  `scraper/main.py` sostituito da un warning, conteggi dei test allineati a 191 scraper (di cui 1
  `xfail`) e 286 totali in `AGENTS.md`, `README.md`, `panoramica.md` e
  `development-windows.md`, intestazioni di verifica aggiornate su `architecture.md` e sulla scheda
  connettore, nota di stato nel referto. Gate verdi: `make lint`, `make test-scraper` (190 pass + 1
  xfail), `make check-console`. I sei P2 del referto non sono toccati.
- **2026-11-21** — Applicati i cinque P2 di
  [`reviews/postmodernissimo-extra-route-20261120.md`](reviews/postmodernissimo-extra-route-20261120.md)
  (`570cbc4`): la risoluzione del permalink `/films/` di una voce nata sotto `/extra/` non usa piu'
  una finestra fissa di 3000 caratteri ma il confine del record (`_record_end` con brace-matching,
  tetto `_RECORD_SCAN_LIMIT`), cosi' una sinossi lunga prima dell'oggetto `movie` annidato non fa
  uscire la ricerca; test per l'ordine inverso dei due record con la descrizione piu' completa
  conservata, caso senza pagina film con slug inventato, commento del test "irrisolto" allineato al
  vero motivo. Il test della sinossi lunga, scritto sulla fixture ovvia, passava anche col codice
  vecchio (la fusione del P1 copriva il caso): riscritto con l'oggetto annidato che non combacia col
  regex dei record, rosso prima e verde dopo. Allineati i due P2 del brief storico (costanti di
  modulo, quattro fixture rigenerati) e i conteggi a 193 scraper (192 pass + 1 `xfail`) e 288 totali.
  Gate verdi: `make lint`, `make test-scraper`, `make check-console`. Push non eseguito: `main`
  locale era gia' avanti di 12 commit su `origin/main`.
- **2026-11-21** — Review a contesto fresco del ciclo P2 (tre angoli: correttezza, dati/sicurezza,
  coerenza col contratto): nessun P0/P1. Un finding riguardava il ciclo: una `}` dentro una sinossi
  chiude il brace-matching del confine di record e faceva perdere il link che la vecchia finestra
  fissa trovava. Chiuso in `4c18aa7` con ripiego sulla finestra piatta (comportamento mai peggiore
  di prima) e test rosso senza il ripiego. Le altre note — assenza di un guard esplicito `/extra/`
  nei lettori di dettaglio e confronto dello slug che si rompe con query o fragment — sono latenti
  e sono finite in `problemi-aperti.md` con la prova. Conteggi a 194 scraper (193 pass + 1 `xfail`) e
  289 totali. Gate verdi: `make lint`, `make test-scraper`, `make check-console`.
- **2026-11-23** — Upgrade dell'app a **Expo SDK 58.0.26** (React Native 0.88.1, React 19.3.0,
  `react-native-web` 0.21.4, WebView 14.0.1). Unica modifica al codice: la barra di stato delle tre
  schermate perde `backgroundColor` e `translucent`, rimossi da React Native 0.88 (`247a42d`). Le
  icone restano alla 13.x, `expo-doctor` non le segnala. L'app è in JavaScript puro, quindi la
  rottura "Strict TypeScript API" di React Native 0.87 non la riguarda. Verifiche: `npx expo install
  --check` senza segnalazioni, `expo-doctor` tutti i check verdi, `expo export --platform web`
  verde, giro Playwright sull'export web (home con i film di oggi, filtro con 8 cinema e lista che
  cambia alla selezione, località con 8 righe e 8 marker senza pin rotti, dettaglio con trama e
  orari leggibili). Tre avvertenze di console arrivano da MapLibre dentro l'iframe della mappa, non
  dall'app: la stessa stringa è nel CDN di `maplibre-gl` 5.24.0. Prima dell'upgrade è stato
  committato il palinsesto del giorno (`7a72a99`). La WebView nativa non è stata provata su un
  telefono: in questo ambiente non c'è un device. Review a tre angoli (correttezza, sicurezza e
  dati, coerenza col brief): nessun P0/P1, un P2 accettato — `react-native-web` riportato a
  `~0.21.4` in `package.json`, che `expo install --fix` aveva scritto come `^0.21.4`, così il
  range non può derivare a 0.22 fuori dalla matrice dell'SDK. Push del branch sul remoto a fine
  ciclo.
- **2026-11-29** — **Deploy in produzione su Fly.io**. Oracle non era percorribile: la home region
  `eu-turin-1` offre solo `VM.Standard.A1.Flex` (verificato con `oci compute shape list`), quindi
  `VM.Standard.E2.1.Micro` non esiste e la home region non si cambia; Azure for Students non
  accettava l'ateneo. App `cineposto`, regione `fra`, macchina 512 MB sempre accesa con volume
  `/data`: un'immagine unica (`deploy/fly.Dockerfile`) serve API e web con uvicorn e lancia
  scrape+seed alle 03:00 Europe/Rome in un thread (`deploy/fly_entrypoint.py`). Verifiche:
  `/health` 200, home SPA servita da FastAPI, 8 cinema, 32 film e 139 spettacoli dopo il primo
  scrape, `dataset` non stale, CORS corretto, 404 sulle API sconosciute. Lo stesso giorno sono
  arrivate le immagini web/GHCR per il self-host (`0cfe2c9`) e il deploy Fly (`b41bdef`). The
  Space risponde 403 da Fly e il fallback CloakBrowser non ha licenza: voce in
  `problemi-aperti.md`, le sue due sale restano a 0 film. La macchina locale non aveva l'engine
  Docker attivo, quindi lint e test girano in CI. La prima CI è risultata rossa per due cause:
  import non ordinati in `main.py` (`5f6beda`) e deriva di `expo-doctor` — `expo` 58.1.0 e
  `expo-splash-screen` 58.0.15 (`a1987a8`), doctor 20/20 ed export web verdi.
- **2026-11-29** — P0-A aggregazione API: la Home smette di fare una richiesta per cinema (3 GET: dataset, cinema, showings della data), la Cerca scende a 2 GET e il dettaglio film a 1 (GET /film/{id} ora annida il cinema in `showings[]`). `GET /showings` accetta un range `date_from`/`date_to` (default oggi → +7, `date` vince, range invertito 422) con i default in un nuovo `showing_service` condiviso con `/cinema/{slug}/showings`. Nel filtro della Home una sala senza orari resta elencata con `(nessun orario)`, in grigio, e selezionabile. Verificato sull'export web con Playwright (3/2/1 richieste, 4 sale mute su 8 nella data) e con 6 test backend nuovi (4 di contratto, 2 sulla rotta di un cinema compreso l'ordine 404→422). Le review di correttezza e di contratto hanno chiuso zero P0; i P1 trovati sono stati corretti con una guardia sui caricamenti fuori ordine (Home e Cerca) e con i due test mancanti. Lint pulito, 101 test backend e 194 scraper. Docs: `api.md` §4.3/§4.6/§4.7/§4.8/§8, `app/overview.md`, `backend/architecture.md`, `development.md`, conteggi allineati.
- **2026-11-29** — P0-B operatività del run notturno. Lo scraper esce **1** quando la run non lascia nessun film attivo: `run_scraper` restituisce il conteggio, `run_exit_code` lo traduce e `__main__` passa il codice a `sys.exit` (il blocco diventa `main(argv)`, verificabile senza rete). Il job di produzione (`deploy/fly_entrypoint.py`) non ingoia più il return code del sottoprocesso: ritenta lo scrape **una volta** dopo 10 minuti e fa partire il seed **solo** se lo scrape è riuscito, così un fallimento lascia il DB vecchio invece di rendere «fresco» un palinsesto che non lo è. `GET /api/v1/dataset` aggiunge `sources[]`: una voce per ogni sala, **mute comprese**, da una sola query aggregata che parte da `cinemas` con LEFT JOIN su `showings`; `sources[].showings` conta gli attivi, il totale `showings` resta storico (archiviate incluse). Sentinella `.github/workflows/prod-health.yml` (04:30 UTC, dopo la run): legge il dataset pubblico e fallisce su `is_stale` o zero spettacoli, stampando i conteggi per sala; tollera un deploy senza `sources`. `make health-sources` fa la stessa lettura a mano, per i 60 giorni di inattività che spengono gli schedule di GitHub. Test: 6 nuovi sullo scraper (200 raccolti, 199 pass + 1 `xfail`), 4 sul dataset backend (105), 5 sull'entrypoint in `deploy/tests` (fuori dalla CI, il gate li lancia dal venv nativo). Verifiche: lint, test backend e scraper, `make check-console` verdi; sentinella provata a mano su produzione (risposta senza `sources` → ripiego sui totali, exit 0) e con `sources` sintetiche su sale mute e su dataset stale (exit 1). Docs: `deploy.md` (retry, sentinella, diagnostica), `api.md` §4.10, `development.md`, `development-windows.md`, `AGENTS.md`.
- **2026-11-29** — P0-B, fix della review di correttezza. Il job notturno non è mai partito:
  `os.execvp` sostituiva l'immagine del processo e uccideva il thread `scrape-scheduler` prima
  del primo `sleep`. Ora `uvicorn.run` gira nella thread principale e il thread del job resta
  vivo, con test dedicato e guardia statica contro `execvp`. Lo scraper esce **1** anche quando
  nessun connettore produce film freschi (cache e delta pieni non bastano a marcare fresco un
  dataset vecchio: nuovo `ScrapeSummary(active_films, fresh_sources)`), e la sentinella fallisce
  anche se tutte le sale sono a 0. I test dell'entrypoint entrano nei gate: `make deploy-test`,
  `deploy/` in `make lint` e un passo in CI. Test: 105 backend, 204 scraper (203 pass + 1
  `xfail`), 7 entrypoint. Docs: `deploy.md` (sale tutte a 0, ora legale, seed/DB), `development.md`,
  `development-windows.md`, `AGENTS.md`, contratto e piano P0-B.
- **2026-11-29** — P0-C, The Space diagnosticato e coperto. La richiesta di una notte dalla macchina
  Fly tornava `403` con `Cf-Mitigated: challenge` e la stessa richiesta dal PC di sviluppo `200`:
  non è l'API né il connettore, è Cloudflare che mette una managed challenge agli IP datacenter.
  Scartate le vie a pagamento (licenza CloakBrowser, proxy residenziale) e verificate le alternative
  gratuite: nessun host secondario (tutti sulla stessa zona), `myvue.com` raggiungibile ma solo con
  i 91 venue UK, feed RSS di myMovies fuori servizio, frontend che chiama gli orari sullo stesso
  origin. La strada trovata è **CineMap**: pubblica le stesse sessioni come
  `schema.org/ScreeningEvent` in JSON-LD, robots `Allow: /`, risponde 200 da Fly. Nuovo
  `connectors/cinemap.py` usato come **ripiego** dentro `TheSpaceConnector` (API → CineMap →
  browser): una pagina «oggi» più i blocchi lun–dom necessari (al massimo tre, scegliendo ogni volta
  la prima data scoperta), `startDate` UTC convertito in Europe/Rome (verificato contro ComingSoon:
  `16:45Z` = `17:45`), `inLanguage` → `language`, `source_url` = scheda film stabile (non l'URL
  della singola sessione, che il modello non sa distinguere in una riga con più orari). Si perde la
  sala (`screenName`) e poster/sinossi per i film programmati solo qui. Test: 244 scraper (243 pass
  + 1 `xfail`), di cui 40 nuovi su parsing, fuso, finestra, dedup, URL fidati e catena di ripiego.
  Docs: `scraper/architecture.md`, `connettori/the-space-terni.md` §3.4, `copertura.md`,
  `problemi-aperti.md`, `deploy.md`, `scraper/README.md`, `NOTICE` (nuova voce «Aggregatore
  CineMap» tra i dati di terzi), conteggi in `AGENTS.md`, `README.md`, `panoramica.md`,
  `development*.md`. Da valutare in futuro, non toccato qui: la guardia sui numeri romani di
  `normalizer.py` (test `xfail` in `tests/test_title_aliases.py`, voce in `problemi-aperti.md`).
- **2026-11-30** — Metadati dalle sale. Le copertine e le trame arrivano dal sito della sala, non
  da Wikidata: per The Space il ripiego CineMap legge ora la pagina film (JSON-LD `Movie`) e porta
  poster TMDb, trama, generi, regia, durata e anno, con una richiesta per slug e cache condivisa fra
  Terni e Corciano; Zenith, Castello e Concordia sostituiscono le trame deboli con il primo
  `article p` della pagina film (poi `og:description`); PostModernissimo scarta i `content` che
  sono prezzi o righe corte e ricade sul dettaglio; UCI pulisce le descrizioni (paragrafi, via
  «CONTENUTO ALTERNATIVO» e la coda sui 25 minuti), toglie «C.A.» dal titolo e legge durata/regia
  dalla pagina film. In `metadata.py` il poster della sala è promosso a `poster` prima
  dell'arricchimento, Wikidata non fornisce più `description` e il P18 vale solo se il nome file è
  da locandina. Il backend riduce la sinossi a testo semplice al seed, confronta sul testo semplice,
  aggiorna il titolo visibile quando la chiave naturale non cambia e non sovrascrive con
  `None`/stringa vuota. `scraper/.wikidata_cache.json` è escluso dal contesto Docker. Test: 114
  backend, 296 scraper (295 pass + 1 `xfail`). Gate verdi (`make lint`, `make test`,
  `make test-scraper`). Docs: `scraper/architecture.md`, schede connettori, `backend/schema-mapping.md`,
  `problemi-aperti.md`, `stato-e-diario.md`.
- **2026-11-30** — Produzione: deploy della `main` e run manuale. Scrape 39 film, 8 fonti fresche,
  seed 245 spettacoli. Le schede film CineMap rispondono `403` a raffica dalla macchina Fly (dalla
  rete residenziale `200`): aggiunti 0,6 s tra le schede e un retry dopo 3 s sul `403`. Il seed
  bonifica anche i residui già nel DB: una sinossi-prezzo o un one-liner Wikidata viene ignorato nel
  confronto e azzerato se non arriva una trama nuova; un P18 Commons non-locandina viene azzerato se
  non arriva un poster nuovo. Resta che il PostMod espone per «Look Back» solo una meta description
  troncata: la trama intera non esiste sulla pagina della sala.

- **2026-11-30** — Audit della programmazione: confrontate le 8 sale (siti ufficiali) con la
  produzione `cineposto.fly.dev` sulle 7 date dell'app, e la passata UI su tutte le date e le sale.
  416 voci sul sito contro 417 in app: sette sale identiche al sito; il PostModernissimo serviva un
  *Look Back* 21:30 del 30/11 che il sito non pubblica. Causa: la voce `/extra/` di una Matinèe non ha
  un proprio array `shows` e `_extract_shows` prendeva quello del film successivo (*Starlet*) —
  corretto con il confine di record e test di regressione. La UI coincide con l'API in 56/56 coppie
  sala/data, 0 errori in console. Tre delta di titolo P2 (Shrek perde «25MO ANNIVERSARIO», Scrooge e
  Il re dei re con la forma di un'altra sala) restano in `problemi-aperti.md`: servono una decisione
  di progetto, non un'altra regola di somiglianza. Referto:
  `docs/reviews/verifica-programmazione-2026-11-30.md`. Test 114 backend, 297 scraper (296 pass + 1
  `xfail`); `make lint`, `make test`, `make test-scraper`, `make check-console` verdi.

- **2026-11-30** — Copertura completa delle sale dell'Umbria: da 8 a **25**. Ricognizione live
  (CineMap 23 schede, ANEC, una GET per sito, Overpass irraggiungibile da due mirror) e chiusura
  delle 7 voci incerte: San Giustino e Montone entrano nel perimetro, Pavone chiuso, Eden,
  Carovana, Cascia, Assisi restano 🟠 documentati. Nuovi connettori: Esperia, Nido dell'Aquila,
  Méliès/Sant'Angelo (cinegatti parametrizzato), Caporali su microdata schema.org; Clarici ×2
  sull'API ufficiale `movies.json`; Astra Gubbio, Sala Frau, Monicelli, Multisala Corso, Astra
  San Giustino, Ed Lewis su HTML; Pegasus, Don Bosco, Lucioli, Carpine su CineMap indiretto
  dichiarato. `config.py` porta 25 voci in `CINEMA_LOCATIONS`; `healthcheck.py` 24 endpoint
  (UA del progetto per le fonti nuove); `report.py` deriva l'ordine da `CINEMA_LOCATIONS`. Gate V
  unica run live: 25 cinema, 50 film, 355 spettacoli, 0 errori, `validate_output.py` senza errori
  critici; sei sale senza film nella settimana documentate come «nessuna programmazione
  osservata». Seed su DB temporaneo: 25 cinema; export web ok. Test: 414 scraper (`+1 xfail`),
  114 backend. Restano «in questo piano»: deploy e seed in produzione, e la riga reale di
  Programmazione di San Giustino quando il cinema la pubblica (oggi la view è vuota).

- **2026-12-01** — Copertura chiusa al **100%**: tutti i 92 comuni umbri hanno una verifica
  scritta (fonte, esito, data) e il registro passa da 25 a **26 sale** con il **Cinema al Ridotto**
  di Assisi (sedici:noni, JSON-LD `ScreeningEvent` su `16noniassisi.it`). Ricognizione a cinque
  fonti: CineMap (26 schede umbre, 23 permanenti), ANEC (26 sale, 15 permanenti), elenco MiC delle
  sale storiche (9 righe `11-UMBRIA`, una mal classificata a Formia), decreti del Piano
  potenziamento 2024/2025 (0 beneficiari umbri), Overpass ancora fuori uso (502 e due timeout).
  Corretti due errori del registro: la lista dei comuni senza sala ne enumerava 73, non 75
  (mancavano Spello e Passignano), e comprendeva Montone e Assisi, che una sala ce l'hanno; i
  comuni senza sala permanente sono 73, quelli con una sala 19. Le quattro voci non implementabili
  sono chiuse con prova: Assisi si sposta al Ridotto (il Palazzo del Monte Frumentario non è una
  sala), Cascia è un cantiere avviato ad aprile 2026, Norcia è il Cinema Impero chiuso dal
  terremoto (non «Carovana»), Eden non ha fonte: `cinemaeden.it` è un omonimo a Giarre (CT) e
  `cinemaeden.net` non risolve. L'estrattore condiviso ora recupera la sinossi anche dal nodo
  evento. Gate V unica run: 26 cinema, 53 film, 506 spettacoli, 0 errori, 19 fonti fresche;
  `validate_output.py` senza errori critici (3 avvisi poster), `healthcheck.py` 26 endpoint a 200.
  Seed su DB temporaneo 26 cinema e su quello di sviluppo, export web pulito, filtro con 26 sale.
  Test: 451 scraper (450 pass + 1 `xfail`), 114 backend, 7 entrypoint; `make lint`,
  `make check-console` verdi. Rimandati a un piano dedicato: qualità della fonte di San Giustino
  e di Ed Lewis, e indirizzo della Sala Frau (sito e scheda non coincidono).

- **2026-12-01** — Copertura a 26 sale portata in **produzione**. Deploy di `dbec7fc` su Fly
  (`fly deploy --ha=false`, immagine `deployment-01M8R5NPWZ1NWEH1QGWTKGJ1JV`), poi run manuale sul
  volume `/data` come da `deploy.md`: `python -m scraper.main --once` → 53 film attivi, 19 fonti
  fresche, 1 errore (timeout di `astrazioni.net`), e `python -m app.seed_from_json` → 26 cinema,
  53 film, 451 spettacoli (1 film archiviato, 2 spettacoli archiviati), nessun conflitto di
  identità. Verifiche: `/health` ok, `/api/v1/cinema` 26 sale, `/api/v1/dataset` 26 fonti e 583
  spettacoli, web 200. Sette sale a 0 spettacoli (Astra Gubbio, Sala Frau, Astra San Giustino, Don
  Bosco, Carpine, Ed Lewis, Sant'Angelo): sono le stesse della run locale di oggi, non una
  regressione. Nessuna modifica al codice; `AGENTS.md` e i comandi non cambiano.

- **2026-12-01** — Doppio check dell'inventario sale, indipendente dal registro: CineMap (`200`,
  9.885 URL, 26 schede umbre: 23 permanenti + 3 arene), ANEC (`200`, 26 schede: 15 permanenti +
  11 arene), MiC giugno 2026 (`200`, 19 pagine, 21 righe `11-UMBRIA`: 19 permanenti + 2 arene) e
  OSM via mirror `maps.mail.ru` (`200`, 47 elementi, 25 in Umbria: 24 cinema = 21 del registro +
  Pavone, Cascia, Eden, più 1 arena `open_air` = Roccacinema). Nessuna sala nuova: 5 sale del
  registro assenti da OSM (Esperia, Nido dell'Aquila, Don Bosco, Carpine, Ridotto), zero
  candidati. Il MiC passa dal 6° aggiornamento del 3/11/2025 a giugno 2026. Run live **seconda
  della giornata come eccezione esplicita autorizzata**, eseguita una sola volta alle 10:30
  locali: 26 cinema, 53 film attivi, 515 righe di showings, 460 record nel DB, 0 errori, 19 fonti
  fresche; `errors.json` assente, `validate_output.py` pulito con 3 avvisi poster (LA BAMBOLA,
  Sedici Ignoti, Vda: i Figli della Scimmia), `make health-sources` senza fonti mute nuove (le
  stesse sette sale). Seed 26/53/460, export web pulito, filtro con 26 sale (+ «Tutti i cinema»)
  e sala muta con stato esplicito «Nessun film trovato»; 114 test backend verdi, `npx expo-doctor`
  20/20.

- **2026-12-01** — **Fonti corrette per tre sale che CineMap copriva per una premessa
  sbagliata.** Verifica a partire da una segnalazione dell'utente sul Carpine: la ricognizione
  del 2026-11-30 aveva classificato Pegasus, Lucioli e Carpine come «sito ufficiale
  illeggibile o assente» e le aveva affidate a CineMap. Le premesse non reggevano. Pegasus: il
  sito è `cinemasalapegasus.it`, non `cinemasalapegasus.wordpress.com` (il `Disallow: /` era
  dell'host sbagliato). Lucioli: il dominio è `cinemapoliteamaterni.it`, quello dichiarato era
  un refuso. Carpine: è sulla piattaforma CineGatti come Méliès e Sant'Angelo, con pagina
  `/sale/nuovo-cinema-carpine/`. Nuovi connettori: Pegasus HTML (blocchi Visual Composer, righe
  `GIO. 26 NOVEMBRE - 18:00`, trame dalle schede film), Lucioli due passaggi (indice
  `index.php` + una scheda per film, date esplicite `DD/MM/YYYY`), Carpine adattatore sottile
  su `CineGattiConnector`. `config.py` corretto nelle `website`, `healthcheck.py` pinga le fonti
  nuove, CineMap resta solo per Don Bosco: verificato che il suo sito (`educareallavitabuona.it`)
  non pubblica orari e che i due omonimi `cineteatro-donbosco.it` (Marsala) e
  `cineteatrodonbosco.net` (Carugate) non sono la sala di Gualdo Tadino. Fixture registrate
  (home Pegasus, indice e due schede Lucioli, pagina sala Carpine), test riscritti. Run live di
  controllo, una sola volta: Pegasus 4 film, Lucioli 10 film, Carpine 0 (la pagina ufficiale
  segna «IN ALLESTIMENTO» per l'1-7 dicembre), 0 errori. Test: 465 scraper (464 pass + 1
  `xfail`), 114 backend, 7 entrypoint; `ruff` pulito. Deploy non eseguito: la produzione serve
  ancora il codice precedente. Docs: schede connettori, `copertura.md`, `connettori/README.md`,
  conteggi in `AGENTS.md`, `README.md`, `panoramica.md`, `development*.md`, intestazioni.

- **2026-12-01** — applicati i due P1 del referto
  `docs/reviews/fonti-ufficiali-pegasus-lucioli-carpine-20261201.md` sul connettore Lucioli: le
  schede dell'indice il cui host non è quello del cinema vengono scartate con `_host_matches` prima
  della GET (una pagina indice compromessa non fa più partire richieste verso host arbitrari con lo
  User-Agent del progetto), e una scheda senza `.movie_title` non fa più sparire il film (fallback
  al titolo letto dall'indice). Due test nuovi, verificati mutanti: senza le fix falliscono. Test
  scraper: 466 pass + 1 `xfail` (467), `ruff check` e `ruff format --check` puliti. Aggiornata la
  scheda `docs/scraper/connettori/politeama-lucioli.md`. Restano gli 11 P2 del referto.

- **2026-12-02** — chiusi gli 11 P2 del referto `fonti-ufficiali-pegasus-lucioli-carpine-20261201.md`:
  `_safe_url` condivisa in `connectors/base.py`, nome e slug di Pegasus/Lucioli/Carpine in
  `config.py`, apostrofo tipografico normalizzato e righe di continuazione ancorate a un orario
  (niente «Ingresso 6.00 €» letto come spettacolo), docstring CineMap ridotta a Don Bosco, test
  estesi ai metadati delle schede, dump `_prod_*.json` escluso da git. Test scraper 469 (468 pass
  + 1 `xfail`), `ruff` pulito; conteggi allineati in `AGENTS.md`, README e `docs/`.

- **2026-12-02** — deploy in produzione del ciclo P2 (`59e5705`, immagine
  `deployment-01M8VX56Y1YNRDQ06PJGMFT5W3`) e run manuale sul volume, seconda e ultima eccezione
  autorizzata della giornata: scrape 26 cinema, 55 film attivi, 22 fonti fresche, 1 errore
  (timeout di `astrazioni.net`); seed 26 cinema, 55 film, 760 righe di showings (2 film e 5
  showings archiviati), nessun conflitto di identità. Verifiche: `/health` ok, `/api/v1/dataset`
  994 spettacoli con `is_stale=false`, web e `/api/v1/cinema` 200. Pegasus, Lucioli e Carpine
  servono finalmente il sito ufficiale (`buy_url` e `website` su `cinemasalapegasus.it`,
  `cinemapoliteamaterni.it`, `cinegatti.it/sale/nuovo-cinema-carpine/`). Le sale mute scendono a
  quattro: Astra di San Giustino (timeout), Don Bosco, Ed Lewis, Sant'Angelo.

- **2026-12-02** — CI rossa sul solo `expo-doctor`: `expo-doctor@latest` pretendeva `expo ~58.1.1`
  mentre il progetto era fermo alla 58.1.0. Patch allineata (`package.json` + lockfile), 20/20
  controlli e export web verdi. Nessuna modifica di comportamento dell'app.
- **2026-12-02** — verifica siti delle sale vs app (docs/reviews/verifica-siti-vs-app-2026-12-02.md): 26 sale × 7 date, 1369 tuple lette dai siti contro 1402 in produzione. 22 sale con conteggi identici; i delta sono la giornata odierna parziale, il drift serale di The Space dopo le 17:42 e titoli cosmetici. Un caso Esperia (HOME/Hexe il 3-4/12) resta da verificare. Locandine: 52/53 valide; corretto il poster mancante di «LA BAMBOLA» (Monicelli) e fuso il doppione «LA NOTTE FRAGOLE»/«La notte delle fragole». UI: 182/182 celle, 53/53 dettagli, 3/3 ricerche, 0 errori console. Scraper +2 test (471, 1 xfail).

- **2026-12-02** — run live serale, seed e deploy `v10` dell'immagine
  `deployment-01M8W5QT42MNB7BJ64E80JWE7C`: scrape 26 cinema, 54 film attivi, 22 fonti fresche, 0
  errori; seed locale 26 cinema, 54 film, 754 righe di showings; JSON di output committati come
  fixture (`a74b403`). Il volume `/data` è stato rinfrescato caricando quegli stessi JSON (upload in
  `/data/incoming` e `cp` sopra l'output, procedura ora in `deploy.md`) più
  `python -m app.seed_from_json`: 26 cinema, 54 film, 754 showings (3 film e 59 showings archiviati,
  5 showings riattivati), nessuna seconda visita ai siti nella stessa giornata. Verifiche:
  `/health` ok, `/api/v1/dataset` 1.042 spettacoli con
  `is_stale=false` e 26 fonti, web e `/api/v1/cinema` 200. Sale mute: quattro (Astra di San
  Giustino, Don Bosco, Ed Lewis, Sant'Angelo). Conteggi dei test allineati a 471 scraper in
  `AGENTS.md`, `README.md` e `docs/`.

- **2026-12-03** - verifica 360 fonti vs app (docs/reviews/verifica-360-fonti-app-2026-12-03.md): D=2026-12-03, 26 sale x 8 date, due run complete A e B (1415 tuple sito, 1406 in app, drift 0), UI 182/182 celle, 45 poster HTTP e visivi. Finding: 4 P0 (Melies, 4 orari del 10/12), 9 P1 (Esperia HOME/HEXE confermato su due run, Detective Conan assente per UCI, indirizzo Pegasus), 134 P2 di titolo in 15 forme. Doppioni zero, schede sala 19/26 senza divergenze. Nessun file di codice toccato: gate dichiarati N/A.

- **2026-12-03** - fix dei finding della verifica 360, fase codice e deploy (piano `docs/briefs/fix-verifica-360-fonti-app/plan.md`, passi 1-16): cinque lane parallele su file disgiunti. Scraper: `Showing.display_title` con forma della sala stampata alla fusione (mai sopra il grezzo UCI «C.A.»), serializzazione solo se diversa dal canonico con «più frequente, pari merito la prima», round-trip in cache; Esperia dà precedenza al nome dell'evento sul `Movie` antenato; CineGatti risolve i titoli troncati dalla pagina film (una richiesta per film troncato, fallimento non fatale); 7 schede sala allineate alle pagine ufficiali (nomi Clarici/Astra/Corso, indirizzi e coordinate Frau/Pegasus/Ridotto) con `cinemas.json` rigenerato senza rete. Backend: colonne `display_title`/`display_title_normalized` con migrazione idempotente, seed con aggregazione, ricerca anche nelle forme di sala, campo `display_title` in API (`null` se coincide). App: griglia Home con la forma della sala quando il filtro cinema è attivo (ordinamento sul titolo mostrato), sottotitolo per gruppo nel dettaglio, SearchTab invariata. Fixture del giorno committate per Melies, film XLIV ed Esperia; la fixture live Esperia non riproduce l'annidamento sbagliato (HOME è già nel proprio `Movie`), quindi il rosso è provato dal test sintetico con evento HOME dentro `Movie` Hexe. Gate: lint, 133 backend, 506 scraper (1 `xfail`), 7 entrypoint, console ASCII, export web; CI verde prima e dopo il push, `main = origin/main`. Deploy dell'immagine `deployment-01M8YTFJ0BBKFF5VD14QTG3R01`: migrazione `display_title` applicata con `fly machine exec` (l'SSH tunnel non rispondeva), `/dataset` invariato (1.074 showings, run delle 02:04Z), `/health`, `/showings` e `/film/{id}` 200; tra deploy e migrazione `/showings` ha risposto 500 per la colonna mancante, rientrato appena applicata l'ALTER. Nota: le costanti `*_NAME` dei connettori delle 4 sale rinominate restano i vecchi nomi, ma il backend usa `cinema_slug` e le schede leggono `cinemas.json`. Passi 17-43 (run live, verifica 360 post-fix, referto) rimandati al `2026-12-04` ~09:30 Europe/Rome.

- **2026-12-04** — accettazione del fix della verifica 360 (piano `docs/briefs/fix-verifica-360-fonti-app/plan.md`, passi 17-43). Run live autorizzata alle 10:14 Europe/Rome via `fly machine exec` (l'SSH tunnel non rispondeva): 48 film attivi, 23 fonti fresche, 1 errore (Astra San Giustino, ConnectTimeout), seed 26 cinema / 48 film / 645 showings; `/dataset` 1.105 spettacoli, `is_stale=false`. Gate P0/P1 **verde**: Melies 12-10 con i 4 orari (film 80), Detective Conan 12-07 15:10 e 20:00 con `display_title` «…C.A.», Esperia HOME 21:00 su 12-04 come `display_title`. Causa delle mancanze del 2026-12-03: **latenza**, non parsing → run giornaliera spostata alle **09:00 Europe/Rome** (entrypoint, timer systemd, sentinella a 09:30 UTC, documenti vivi e commenti). Deploy del fix alle 09:29Z (`/health` ok, `/dataset` invariato, log puliti) e contratto API verificato (Kiki: «Kiki - Consegne a domicilio» al Corciano, «Kiki - Consegne a domicilio C.A.» all'UCI, film 40 invariato). Verifica 360 post-fix: 208 celle (26×8), tuple sito 1.279 / app 1.276, drift tra A e B **0**, intervallo preflight 13,2 min; **22 dei 28 finding chiusi** (6 `chiuso-prova`, 16 `chiuso-titolo`), 2 `N/A-data-passata` (Esperia 03/12), 4 `non-valutabile` (solo le forme del The Space: da Fly l'API ufficiale è 403 e CineMap pubblica il titolo canonico), **0 regressioni**. UI: 182/182 celle, 82 celle con la forma della sala, 0 errori di console; dettagli 47/48 film (79 fuori dalla finestra di 7 date), 33 forme di sala nei gruppi, 0 mancanti; poster 48/48; doppioni 0; schede sala 26/26 senza divergenze. Un **finding nuovo** (non nel referto): il Melies annuncia in prosa anche il venerdì 11, che i microdata non coprono → voce in `problemi-aperti.md`. Gate: lint, 133 backend, 506 scraper (1 `xfail`), 8 entrypoint, console ASCII; CI verde. Referto: `docs/reviews/verifica-360-fonti-app-post-fix-2026-12-04.md`.

- **2026-12-04** - fix della dedup che fondeva HOME dentro HEXE (finding Esperia 3-4/12). Causa:
  `fuzzy_match("HOME", "Hexe")` era `True` (chiavi `home`/`hexe`, distanza di Levenshtein 2 su 4
  caratteri, soglia `max(2, 4//4)=2`), quindi `_deduplicate_films` attribuiva gli spettacoli di HOME
  al film HEXE; `display_title` mascherava solo l'etichetta. Fix in `normalizer.py`: la distanza non
  si applica sotto i 5 caratteri (`_MIN_TYPO_TITLE_LEN`), dove due sostituzioni sono due titoli
  diversi, non un refuso; uguaglianza e contenimento restano validi. Test nuovi in
  `test_normalizer.py` e `test_title_aliases.py` (HOME e Hexe restano due schede). Dati di
  produzione non toccati: servono una run live e il seed per separare le due schede.

- **2026-12-04** - aggiornamento dei dati di produzione dopo il fix HOME/HEXE. Deploy
  dell'immagine `deployment-01M91010HNX2JTH1XC1PVYGC64` (CI e Publish verdi su `6c3a33c`), poi run
  live manuale autorizzata via `fly machine exec` (l'SSH tunnel non rispondeva) dalle 18:07 alle
  18:12 Europe/Rome: 49 film attivi, 23 fonti fresche, 1 errore (Astra San Giustino, ConnectTimeout).
  Seed: 26 cinema, 49 film, 643 showings (3 showings archiviati), 0 conflitti di identità;
  `/dataset` 1.106 spettacoli con `is_stale=false`. Verifica API: HOME è il film 82 (2020, 19 min)
  con lo spettacolo delle 21:00 del 04/12 al Cinema Esperia; Hexe è il film 8 (2026, 103 min) dal
  05/12 con `display_title` «Hexe». La dedup non li fonde più.

- **2026-12-05** — usabilità mobile, icone dei cinema e rete di test frontend: hero ridotto
  al 38% (tetto 420 px) e header compatto (logo 132×40), filtro cinema sostituito dal
  bottom sheet `CinemaFilterSheet` (85%, ricerca su nome + città senza accenti, riga fissa
  «Tutti i cinema», 26 sale scorrevoli, righe da 48 px), `CinemaBadge` condiviso (28 px
  nel dettaglio, 36 nel filtro, 40 in Località), marker della mappa a 36 px con iniziali
  da 12 e popup più compatto (padding 10, offset 20). Nuova rete automatica: 32 test Jest
  (RNTL) e smoke Playwright su mobile 390×844 + desktop 1280×800 con fixture API, entrambi
  in CI dopo l'export. Gate locali: `npm test` 32 verdi, `expo export` ed `expo-doctor`
  verdi, `npx playwright test` 11 verdi + 1 skip previsto (la piega si controlla solo su
  mobile), marker misurati a 36 px (nessun `N/A`), `make check-console` verde. Docker non
  coinvolto: nessun file Python o seed, quindi `make test`/`make lint`/`make check-app-web`
  `N/A` per questo ciclo. Limite dichiarato: nessun telefono fisico, Playwright copre solo
  il web.

- **2026-12-05** — loghi delle sale nella mappa e nei badge: censite le 18 sale scoperte,
  15 coperte e 3 no — Astra San Giustino scartato perché il marchio è bianco su trasparente,
  invisibile sulla tela bianca; Monicelli e Don Bosco senza marchio ufficiale. 12 PNG RGB
  256×256 (≤80 KB) in `app/assets/loghi/`, condivisi da 15 slug (Cinegatti per tre sale,
  Clarici per due), per un totale di 26 sale = 23 con logo + 3 a iniziali; i due SVG
  (Sala Pegasus, Politeama Lucioli) sono stati rasterizzati una volta in locale. Tabella di
  provenienza (slug, file, URL ufficiale, data, esito) in `docs/app/overview.md`; registro
  `CINEMA_PRESENTATION`/`CINEMA_LOGOS` in `app/src/constants/cinemas.js`, l'API non ha un
  campo logo. Marker invariato a 36 px con `object-fit: cover` sui quadrati con margine,
  nessun hotlink a runtime. Test app da 32 a 50 (Jest + RNTL); smoke Playwright aggiornato
  a 26 marker, 23 `<img>` e 3 `.cinema-initials`. Gate tutti verdi: `make check-console`,
  50 test Jest, export web, 11 smoke + 1 skip previsto, `expo-doctor`. Nessuna modifica a
  scraper, backend e `NOTICE`; nessuna run di scraping live.

- **2026-12-05** — review del ciclo loghi e fix dei finding. Referto in
  `docs/reviews/loghi-cinema-mappa-20261205.md`: `PASS con nits` (0 P0, 2 P1, 8 P2), gate
  verde su tutto il job `app`. Applicati i dieci finding: sezione «Stato attuale» allineata
  ai 50 test (poi 51, sotto), budget dello smoke mappa con `test.setTimeout(45 s)` perché
  sonda (15 s) e render (20 s) si sommano e il test sarebbe morto per timeout invece di
  annotare «MapLibre non partito», iframe verificato prima della sonda (un `CinemaMap`
  smontato ora diventa rosso, non un'annotazione falsa), asserzioni del test mappa legate al
  valore serializzato invece che a stringhe fisse del template, associazione slug ->
  costante logo nei test (Cinegatti x3, Clarici x2), colore di ripiego verificato sulla
  palette, intestazioni di verifica di `overview` e diario portate al `2026-12-05`, catena
  dei «Precedente:» tolta da `docs/app/overview.md` (la storia resta qui), numeri 15 sale /
  23 loghi / 3 iniziali allineati in piano e brief. Il nuovo test del circuito porta i test
  app da 50 a 51. Gate: `make check-console`, 51 test Jest, export web, 11 smoke + 1 skip,
  `expo-doctor`.

- **2026-12-05** — chiuso il ciclo «sprint a fiducia dati» (piano
  `docs/briefs/sprint-a-fiducia-dati/plan.md`): dedup anti-sequel estesa a numeri romani e a
  `part`/`parte`/`capitolo`/`episodio`/`chapter`/`episode` più numero (xfail rimosso); Wikidata
  normalizza i suffissi di riedizione per la query con cache v2 (hit conservati, miss ricercati una
  volta); Melies legge la prosa D+7; Astra San Giustino usa il parser sul markup reale (`h3` +
  `views-field-nothing` + `dc:date`) e la programmazione corrente vuota resta `occasionale`; Ed
  Lewis pagina `load-url?page=N` fino a 5 pagine/30 eventi; Sant'Angelo resta settimana vuota
  legittima. Canarino a due livelli (offline sulle fixture 26/26 struttura, 24/26 conteggio; live
  `make canary`). Run live del 2026-12-05: 48 film attivi, 0 rimossi, 0 errori, 23 fonti fresche su
  26, 705 showings locali su 8 date (`2026-12-05`..`2026-12-12`), `validate_output.py` verde
  (48/48 con showing, 48/48 poster, 48/48 descrizione); le tre sale a zero sono le stesse della
  baseline di produzione (Astra San Giustino, Sant'Angelo, Ed Lewis). The Space: `403` +
  `Cf-Mitigated: challenge` dalla produzione, CineMap ripiego accettato. Test scraper 555.

- **2026-12-05** - primo canarino live (`make canary`, 25 URL, una GET ciascuno): 22 sale sane.
  Due correzioni emerse dalla prova: il marcatore di Cinema Metropolis era `<main id="primary">`,
  sparito dalla home (ora le card sono `itemtype=".../Movie"`, che il connettore gia' legge), quindi
  il marcatore diventa `schema.org/Movie`; Sant'Angelo risultava «mute da 15 giorni» con cadenza
  `settimanale`, ma tutte le history registrate hanno zero spettacoli e la pagina e' vuota per
  settimana legittima (decisione 7), quindi passa a `occasionale` (5 occasionali, 21 settimanali).
  Dopo le correzioni il canarino esce 0: nessuna struttura rotta, nessuna sala settimanale muta.

- **2026-12-05** - deploy in produzione del ciclo: immagine
  `deployment-01M93XKCW99PT76QRSC2DWTM4H` (`dede1f2`), macchina sana. Volume aggiornato con i
  quattro JSON della run locale validata (niente secondo scraping sui siti), seed: 26 cinema, 48
  film, 556 showings, 4 film e 60 showings archiviati, 0 conflitti. `/dataset` 1.145 spettacoli,
  `latest_scraped_at=2026-12-05T17:27:34Z`, `is_stale=false`; a zero Astra San Giustino, Ed Lewis
  e Sant'Angelo. `/health` 200.

- **2026-12-08** — nuova partenza del progetto: da aggregatore dell'Umbria a prodotto nazionale
  pubblicabile. Scritti `docs/product.md` (promessa, perimetro, sostenibilità a costo zero,
  definizione di "fatto" con 8 gate) e `docs/release-v1.md` (6 sprint da 2 settimane, dipendenze,
  ordine, azioni che spettano all'utente). Nove cicli nuovi in `docs/briefs/v1-*` (legale,
  registro sale, scraper nazionale, backend nazionale, app nazionale, distribuzione web,
  qualità/lancio, ricavi, store) con brief, piano a passi e `Stato:`; i 17 cicli precedenti sono
  spostati in `docs/briefs/_archivio/` senza cancellarli. `docs/briefs/PROMPTS.md` contiene i
  prompt pronti per `/exec` e per la review di ogni ciclo. Decisioni dell'utente: nazionale,
  affiliazione + donazioni senza pubblicità, web prima degli store, budget zero, titolare persona
  fisica, analisi cookieless, proxy delle locandine, preferiti cinema + condivisione + calendario,
  geolocalizzazione solo sul dispositivo. Nessun file di codice toccato: gate `N/A`, il lavoro è
  documentale.

- **2026-12-08** — ciclo `v1-legal-prodotto`: scritte privacy policy, termini d'uso e note legali
  come dati in `app/src/constants/legal.js` (10 sezioni privacy, 6 termini, 4 note; versione 1.0,
  in vigore dall'8 dicembre 2026, titolare Andrea Cestelli) e la copia d'archivio in `docs/legal/`
  con la stessa versione, tenuta allineata da un test. Creata `LegalScreen` (documento scelto da
  `route.params.section`) e `AppFooter`, agganciato allo stack Films: dalla home si raggiungono le
  tre pagine in due tap, su web e mobile. 13 test Jest nuovi (64 totali, 1 todo), smoke Playwright
  "legale" verde a 390×844 e 1280×800 (14 test, 13 eseguiti + 1 skip), export web verde,
  `expo-doctor` 20/20. Checklist GDPR del brief verificata punto per punto in `legal.js`: titolare
  e contatto, categorie di dati (log tecnici, preferiti locali, posizione trattata sul
  dispositivo), basi giuridiche (interesse legittimo, consenso, richiesta dell'utente), destinatari
  reali di oggi (Fly.io, GitHub, OpenFreeMap/MapLibre/OpenStreetMap, link esterni), trasferimenti
  extra UE, conservazione (log 30 giorni), diritti e reclamo al Garante, nessuna profilazione,
  minori, versione e data. **Passo 4 aperto**: `EMAIL_CONTATTO` è ancora `da-definire` e il test
  che pretende la `@` resta un todo, in attesa dell'indirizzo reale dall'utente; il ciclo non si
  dichiara chiuso finché non arriva.

- **2026-12-08** — ciclo `v1-legal-prodotto`, città del titolare: l'utente ha indicato
  Sansepolcro (AR). `legal.js` espone `TITOLARE_CITTA = 'Sansepolcro (AR)'`, usata nella prima
  sezione della privacy policy ("Andrea Cestelli (Sansepolcro, AR)"), nelle note legali e nel
  footer di `LegalScreen`; copia d'archivio in `docs/legal/` aggiornata. Un test Jest nuovo
  verifica che la sezione titolare dichiari nome e città. **Passo 4 ancora aperto**: manca
  l'indirizzo email, `EMAIL_CONTATTO` resta `da-definire` e il test con la `@` resta un todo.

- **2026-12-08** — ciclo `v1-legal-prodotto`, passo 4 chiuso: l'utente ha creato una casella
  ProtonMail dedicata. `EMAIL_CONTATTO` vale ora `cineposto@protonmail.com` in `legal.js` (cinque
  interpolazioni: privacy, diritti, minori, note legali, rimozione sale) e nelle copie d'archivio
  `docs/legal/privacy-policy.md` e `docs/legal/note-legali.md`; aggiornati il README di
  `docs/legal/` e `docs/app/overview.md`, dove il contatto non è più un segnaposto. Il `test.todo`
  del passo 4 è diventato un test reale (indirizzo conforme, non `da-definire`), più un test che
  pretende lo stesso indirizzo nelle copie d'archivio. Gate app verde: 66 test Jest passati,
  export web, Playwright 13/13 con 1 skip, `expo-doctor` 20/20. Resta da confermare da parte
  dell'utente che non esistano account o Partita IVA da citare: i testi oggi dichiarano "progetto
  personale e non commerciale", "nessun account utente" e "nessuna vendita di dati".

- **2026-12-08** — ciclo `v1-legal-prodotto`: conferma finale dell'utente. CinePosto è un progetto
  personale e non commerciale, quindi non ci sono ricavi né una Partita IVA da citare nei testi.
  L'assenza di account è verificata anche nel codice: `backend/` non ha modelli utente né endpoint
  di registrazione, login o autenticazione. Le affermazioni della privacy policy ("progetto
  personale e non commerciale", "nessun account utente", "nessuna vendita di dati") restano
  valide; il ciclo si chiude con il contatto pubblico `cineposto@protonmail.com`.

- **2026-12-08** — ciclo `v1-legal-prodotto`, esecuzione richiesta a ciclo già chiuso: nessun passo
  con `Stato: TODO` nel piano, quindi nessun file di codice toccato. Gate app rieseguito per
  conferma: 66 test Jest verdi, export web verde, Playwright 13 passati e 1 skip (mobile e
  desktop), `expo-doctor` 20/20. Il contatto reale `cineposto@protonmail.com` resta quello fornito
  dall'utente; nessun indirizzo inventato.

- **2026-12-08** — regole di blocco e test obbligatorio. `AGENTS.md` ha tre sezioni nuove:
  §Regola di blocco (P0/P1/P2, un bug reale ferma task e sprint, chiusura solo con test di
  regressione rosso prima e verde dopo, nessun declassamento per far passare lo sprint),
  §Test obbligatorio per componente (tabella componente → test → gate per scraper, backend, app e
  job notturno, più il debito noto: schermate senza test tranne `LegalScreen`, tre componenti su
  nove, `api.js`, service coperti solo dai router) e §Qualità strutturale (scalabile,
  manutenibile, affidabile, con criteri verificabili). `docs/product.md` §5.1 fissa le tre
  proprietà come vincolo di prodotto; `docs/release-v1.md` ha §Regole di blocco e §Qualità
  strutturale, e la definizione di "sprint finito" ora richiede zero P0/P1 e i test dei componenti.
  La stessa regola è ripetuta in testa ai nove `plan.md`, e `PROMPTS.md` ha §Regole comuni a ogni
  prompt. Il ciclo `v1-qualita-lancio` passo 10 chiude il debito di test. Nessuna riga di codice
  toccata: gate `N/A`.

- **2026-12-08** — ciclo `v1-legal-prodotto`, chiusura dei P0/P1 del referto. Il referto
  `docs/reviews/v1-legal-prodotto-2026-12-08.md` (verdetto `BLOCK`) aveva un P0 e cinque P1:
  privacy che descriveva geolocalizzazione e preferiti inesistenti, retention «30 giorni» senza
  meccanismo (Fly.io ne conserva 7), fornitori esterni non elencati (`unpkg.com`, host delle
  locandine), footer senza test e test di allineamento debole. Corretti con test di regressione
  rosso prima del fix: `legal.js` e le tre copie non citano più posizione/preferiti, dichiarano la
  retention reale e nominano CDN e host delle locandine; `legal.test.js` deriva la data dall'ISO e
  legge tutte e tre le copie; nuovo `AppFooter.test.js` (tre link e contatto). I nove P2 del
  referto sono in `problemi-aperti.md`, non corretti. Gate app verde: 71 test Jest, export web,
  Playwright 13 passati + 1 skip, `expo-doctor` 20/20. `release-v1.md` dice il ciclo chiuso.

- **2026-12-08** — registrati in `problemi-aperti.md` i cinque P2 emersi dalle review finali del
  ciclo legale (test delle copie che non legge il corpo, frasi vietate controllate solo in
  `legal.js`, conteggi test stantii in `app/overview.md` e `AGENTS.md`, intestazioni di verifica
  ferme al commit precedente) e annotati i due P2 chiusi di passata dal fix. Nessun file di codice
  toccato: gate `N/A`.

- **2026-12-08** ? ciclo `v1-registro-sale`, registro nazionale delle sale. Nuovo
  `scraper/data/cinemas_master.json` con 1.141 sale su 20 regioni: 26 coperte, 1.078 in
  attesa, 8 escluse, 29 stagionali. Fonti: MiC DGCA (elenco sale storiche attive, giugno
  2026: 980 righe, 977 uniche) e OpenStreetMap via Overpass (20 regioni, 1.373 record, una
  regione alla volta con cache in `scraper/data/raw/`); tabella di supporto comuni ISTAT/ANCI
  solo per comune/provincia/CAP. Nuovi `scraper/scraper/tools/registry_data.py`,
  `registry_sources.py`, `registry_merge.py` e il CLI `ingest_cinemas.py` (build, `--check`,
  dedup); `scraper/tests/test_registry.py` con 43 test. Nessuno scraping dei siti dei cinema.
  Gate: `ruff check`/`ruff format --check` e `pytest tests/` (598 test) verdi, equivalenti
  locali di `make lint`/`make test-scraper` perch? Docker non ? disponibile nella sessione;
  backend N/A. Aggiornati `copertura.md`, `architecture.md` e `index.md`.

- **2026-12-09** — chiusi i P0/P1 del referto `v1-registro-sale-2026-12-08-2`: match MiC↔OSM
  solo nello stesso comune, rimosso `_nearest_mic`, Pavone `excluded` con nota datata,
  `raw_elements` 1.465 grezzi/1.373 record, `name_score` per token, `_filter_by_region` senza
  fallback, `--check` con città/regione e cross-city. Registro rigenerato: 849 sale verificate
  su 20 regioni (26 coperte, 796 in attesa, 8 escluse, 19 stagionali); 337 righe MiC con OSM
  senza `addr:city`, 55 con città diversa e 2 righe MiC fuori regione (Borgosesia e Rovigo)
  restano fuori come impone il referto. `MIN_REGISTRY_SIZE` a 800 su decisione del 2026-12-09;
  1.000+ rinviato a un ciclo con geocoding. Gate: ruff, 612 test, coverage 87,90%, `--check`
  verde; Docker spento, equivalenti locali (CI resta il gate ufficiale). P2 del referto
  tracciati, non corretti. Review `reviewer` PASS e `reviewer-contract` NO BLOCK: zero P0/P1.

- **2026-12-09** — allineate le dipendenze Expo SDK 58 richieste da `expo-doctor` dopo il
  primo push: `expo` 58.1.2, `expo-status-bar` 58.0.6, `react-native` 0.88.2,
  `react-native-screens` 4.31.0. Il job `App (Expo web)` era rosso sul solo controllo
  versioni; test Jest (71), export web e `expo-doctor` 20/20 verdi da `npm ci` pulito.
  Commit `chore(app)` dedicato; CI ufficiale da verificare sul push.

- **2026-12-09** — ciclo `v1-scraper-nazionale` (passi 1-14). Nuovo
  `scraper/scraper/registry.py`: legge `cinemas_master.json`, espone `covered_cinemas()` e
  `connectors_for(region|chain)`, e tiene l'unica tabella slug → factory; `main.py` non ha più
  la lista dei 26 connettori. `CINEMA_LOCATIONS` deriva dal registro con
  `MANUAL_CINEMA_LOCATIONS` come fallback (26 valori identici). CLI `--list`, `--only-region`,
  `--only-chain`, `--budget-seconds`; ogni sala scrive un checkpoint in `output/.run/` e una run
  interrotta riprende dalle mancanti (`run_state.py`); una run fermata dal budget esce 0 senza
  toccare i quattro JSON finali. Rate limit condiviso di 1 req/s per host (`HostRateLimiter`),
  The Space e UCI parametrizzati per sala. Censimento una tantum di 50 home a 1 req/s con UA del
  progetto: 0 `403`, 4 `404` registrati, 5 piattaforme candidate; due connettori Creaweb/Webtic
  nuovi (Regno del Cinema e Notorious) con fixture e test. Registro a **30 coperte** (26 manuali
  + 4 di piattaforma: Moretto, Oz, Cagliari, Rovigo), canarino offline a 30 voci (28 con
  conteggio), `--check` verde. `make canary` non eseguito (live, non autorizzato) e nessuna run
  completa `make scrape`. Gate: ruff check/format, 689 test scraper, `ingest_cinemas --check`;
  equivalenti locali di `make lint`/`make test-scraper` perché Docker non è disponibile nella
  sessione. Aggiornati `docs/scraper/architecture.md`, `copertura.md`, `piattaforme.md`, le
  schede dei due connettori, `docs/index.md`, i conteggi di `AGENTS.md`/README/development e
  `docs/problemi-aperti.md` (tre P2 nuovi).

- **2026-12-09** — ciclo `fix-scraper-nazionale-20261209`: applicati i quattro finding P0/P1
  della review `v1-scraper-nazionale` (`docs/reviews/v1-scraper-nazionale-20261209.md`). Le run
  filtrate (`--only-region`/`--only-chain`) non scrivono più i quattro JSON finali: finiscono in
  `output/.run/partial/`, lo stato resta `complete=false` con `reason: "partial"` ed escono 1;
  una selezione vuota esce 1 prima di creare qualsiasi file. Il retry dei connettori falliti non
  supera più il budget residuo (niente attesa fissa di 300s con `--budget-seconds`). Il venue
  lookup di The Space passa da `retry_request` (rate limit per host). Aggiunti i test offline di
  `fetch_sample` (200/403/errore di rete, User-Agent, pacing) e i test P0/budget a orologio finto.
  I P2 della review restano aperti. Gate: pytest scraper, ruff check/format, `make
  check-console` verdi; Docker non disponibile, fallback locale documentato in `AGENTS.md`.
  Aggiornato `docs/scraper/architecture.md`.

- **2026-12-10** — ciclo `v1-backend-nazionale` (passi 1-12), branch `feat/backend-nazionale`. Il
  contratto dei cinema acquisisce `province`: da `cinemas.json` a `cinemas.province` e a
  `CinemaOut`; run del `2026-12-10` committata con 30 sale, 59 film attivi e 1040 spettacoli nella
  finestra 10-17 dicembre; migrazioni idempotenti `migrate_cinema_province.py` e
  `migrate_indexes.py`. Filtri `region`/`province`/`q` su `/cinema` e
  `city`/`region`/`cinema_slug` su `/showings`, limiti (500 showings, 200 cinema) con
  `X-Total-Count`, indici su regione/città/provincia e `showings(date, cinema_slug)`. ETag
  debole più `Cache-Control` 60/300 e `304`; rate limit 120/min/IP con `429` e `Retry-After`
  (esenti `/health`, `/api/v1/img/*` e `OPTIONS`); proxy `GET /api/v1/img/poster` con allowlist
  dal DB più `POSTER_ALLOWED_HOSTS`, nessun redirect, blocco degli IP non pubblici, timeout
  totale 5 s, tetto 5 MB, cache sha256 immutabile. Misura: Perugia 197 righe/174 KB, Brescia
  191/141 KB, Cagliari 106/84 KB, Rovigo 97/76 KB, dump globale default 500/1040 righe per
  412 KB; Roma e Milano hanno 0 sale coperte (tutte `pending`), P2 in `problemi-aperti.md` e
  tetto B3 da rimisurare. Gate: `make lint` e `make test` (226) verdi; `make test-scraper`
  (728) eseguito una sola volta al passo 1; `make deploy-test` N/A (`deploy/` non toccato);
  nessun `.db` né cache committato. Aggiornati `docs/backend/api.md` (esempi veri),
  `docs/backend/architecture.md`, `docs/backend/schema-mapping.md`, `docs/development.md`,
  `docs/scraper/architecture.md` e i conteggi in AGENTS/README/panoramica.

- **2026-12-10** — ciclo `fix-p0p1-backend-nazionale`: chiusi i 2 P0 e i 5 P1 del review
  `v1-backend-nazionale`. Le migrazioni idempotenti (`cinemas.province`, indici) girano nel
  lifespan prima di `create_all`, così un DB di produzione già esistente è aggiornato al primo
  avvio e non solo al seed. La chiave del rate limit è il peer diretto, oppure — solo se il
  peer è in `TRUSTED_PROXIES` (default vuoto) — l'ultimo hop non fidato di `X-Forwarded-For`
  dietro Caddy (`172.16.0.0/12`) o `Fly-Client-IP` (`CLIENT_IP_HEADER`) su Fly, dove il proxy
  raggiunge la VM su IPv4 privato e l'ultimo `X-Forwarded-For` è l'IP pubblico dell'app. Le
  locandine hanno un budget proprio di 60/min per IP, separato dalle 120 delle API. Il
  proxy locandine calcola il nome di cache sull'URL senza `#fragment`, tiene la cache sotto 64 MB
  con eviction per mtime e include la risoluzione DNS nel timeout complessivo. L'app pagina da
  sola gli spettacoli oltre la prima pagina. Conteggi: 254 test backend, 75 test app, 728 scraper.
  Aggiornati `docs/backend/architecture.md`, `docs/backend/api.md`, `docs/development.md` e
  `docs/deploy.md`.

- **2026-12-10** — ciclo `v1-app-nazionale` (passi 1-12), branch `feat/app-nazionale` creato
  sopra `feat/backend-nazionale` perché il brief dichiara quella dipendenza. Modalità `single`:
  manca la condizione «nessuna lane dipende dal codice di un'altra» (lane-mappa usa
  `CityContext`, lane-azioni i preferiti in `api.js`, lane-test copre tutto) e `api.js`/`LocationTab.js`
  restano contesi; i blocchi sono stati eseguiti in sequenza con gate a ogni confine. Aggiunti
  `expo-location`, `expo-file-system`, `expo-sharing` (solo con `npx expo install`, permesso
  motivato in `app.json`). `CityContext` tiene città/regione in `@cineposto_city`, legge il
  catalogo cinema una volta (`getCinemas` ora pagina con `X-Total-Count`, prima si fermava a 200
  sale), risolve la città più vicina sul dispositivo e non richiede la posizione più di una volta
  (`@cineposto_location_asked`); il tentativo di posizione ha un timeout di 10 s, così un prompt
  ignorato non blocca l'avvio. Senza città la home mostra un invito esplicito e non chiede
  spettacoli; con la città le richieste portano solo `city` o `region`. `CityPickerSheet` elenca
  le città per regione con ricerca senza accenti e «Tutta la regione». Preferiti **cinema** in
  `@cineposto_favorite_cinemas` con stella e filtro su mappa ed elenco. Condivisione con link
  assoluto `https://cineposto.fly.dev/film/{id}` (foglio di sistema, Web Share, altrimenti
  appunti) e `.ics` reale (escape RFC 5545, righe piegate, evento a cavallo di mezzanotte).
  Deep link `/film/:id`, `/cinema/:slug`, `/oggi/:date`, `/legal/:section`; un film inesistente
  mostra «Film non trovato». Mappa centrata sullo scope (zoom 11 città, 8 regione) e clustering
  nativo MapLibre sopra le 60 sale. Cambiare città azzera il filtro cinema della Home (con un
  test Playwright visto rosso prima del fix: la chip mostrava lo slug della sala di prima e la
  griglia restava vuota). Numeri: 147 test app (erano 75) e 38 smoke Playwright (37
  eseguiti + 1 skip previsto). Gate: `npm test`, `expo export --platform web`, `playwright test`
  ed `expo-doctor` (20/20) verdi; nessun `dist`, `test-results`, `.expo` o `node_modules`
  committato. Aggiornato `docs/app/overview.md`. Limiti dichiarati: il foglio di condivisione
  nativo del `.ics` non è provato su un telefono fisico (verificato per contenuto e con download
  reale in Playwright); la Cerca resta sul catalogo nazionale e il dettaglio che apre è filtrato
  dal contesto; sopra 60 sale la mappa usa punti aggregati e non i loghi.

- **2026-12-10** — ciclo `fix-app-nazionale-20261210`: chiusi i tre finding P0/P1 della review
  `v1-app-nazionale-2026-12-10.md`. Privacy 1.1 (in vigore dal 10 dicembre 2026): dichiara la
  posizione letta sul dispositivo e mai inviata, città e preferiti in memoria locale, e il solo
  nome di città/regione inviato all'API; il test legale asserisce le voci in `legal.js` e nella
  copia d'archivio, e le copie `docs/legal/` sono allineate (note 1.1, termini 1.0). `CityContext`
  non sovrascrive più una scelta manuale fatta mentre la posizione è in corso: un contatore delle
  scelte manuali viene confrontato prima di salvare, e `locate()` esplicita continua a funzionare.
  Il dettaglio film mostra «Orari a <città>» sotto «Orari per data», anche su una data senza
  spettacoli. Numeri: 149 test app (19 suite) e 38 smoke Playwright (37 eseguiti + 1 skip
  previsto). Gate: `npm test`, `expo export --platform web`, `expo-doctor` (20/20) e
  `playwright test` verdi. Aggiornati `docs/app/overview.md`, `docs/legal/` e questo diario. I P2
  della review restano fuori ciclo.

- **2026-12-10** — review del ciclo `fix-app-nazionale-20261210`: chiuso il P0 emerso sul testo
  della posizione. La privacy non dice più «solo se scegli "Usa la mia posizione"»: dichiara che
  al primo avvio senza città l'app chiede l'accesso alla posizione da sola, oltre al pulsante
  esplicito. Aggiornati `legal.js`, la copia `docs/legal/privacy-policy.md` e il piano; il test
  legale vieta la vecchia formula ed è verde.

- **2026-12-10** — ciclo `v1-web-distribuzione` (blocchi 1-3 e chiusura documentale): il web ora è
  trovabile, condivisibile, installabile e misurato (spento). I meta si iniettano a runtime nel
  `spa_fallback` per `/`, `/film/{id}` e `/cinema/{slug}`: titolo, description, canonical, Open
  Graph, Twitter, JSON-LD, manifest, `theme-color`, tag iOS e registrazione del service worker.
  Finding reale durante il lavoro: l'export Expo porta già un `<title>CinePosto</title>` e senza
  rimuoverlo i crawler avrebbero letto quello generico invece del titolo della pagina; il
  `<title>` viene sostituito, non duplicato. `robots.txt` e `sitemap.xml` sono generati dal DB
  (home, sale del DB e film con spettacolo oggi, `lastmod` dalla run, niente duplicati). PWA:
  manifest, icone 192 e 512, `og.png` 1200×630, `offline.html` e service worker network-first per
  l'HTML (mai HTML in cache, `cache: no-cache`, fallback «Sei offline») e cache-first per
  `/_expo/*` (hash nel nome), con `CACHE_VERSION` da cambiare quando cambia la strategia. Gli
  asset vivono in `deploy/web` e vengono copiati nelle due immagini (Fly in `/app/static`, Caddy
  in `/srv`); `scripts/serve-web.mjs` li sovrappone all'export per Playwright e
  `make check-app-web`. Misura: quattro eventi (`film_open`, `buy_click`, `share`, `city_change`)
  con allowlist `filmId`/`cinemaSlug`/`city`/`region`, sink `globalThis.cinepostoAnalytics` inerte
  senza fornitore, nessun cookie, storage o fetch; `ANALYTICS_SRC` vuota = spenta. Privacy e note
  legali 1.2 dichiarano che oggi non c'è alcuna misura attiva, nessun cookie e nessun fornitore
  nominato (per decisione utente; il criterio del passo 10 resta annotato nel piano); la schermata
  legale mostra `PRIVACY_VERSION` anche per le note. Dominio N/A: non si compra nulla. I test
  degli asset PWA sono in `deploy/tests` perché il container backend non vede `deploy/`. Numeri:
  287 test backend, 13 deploy (8 entrypoint + 5 asset web), 161 app (21 suite), 40 Playwright (39
  eseguiti + 1 skip previsto), 728 scraper, `expo-doctor` 20/20; gate verdi. Limiti dichiarati: il
  testo dei film non è nel DOM iniziale (Google esegue il JS; la copertura piena richiederebbe
  SSR); l'iniezione SEO vive solo dove FastAPI serve il web (deploy Fly), non nello stack Caddy;
  l'analisi si attiva solo dopo la scelta del fornitore.
- **2026-12-10** — applicati i P0/P1 del review web. Deploy dell'immagine
  `deployment-01M9H0K6712KEMJC1NTHGAQGG6` (commit `6b5d029`) con meta SEO, PWA e il titolo della
  pagina non più sovrascritto da React Navigation; live: `/` con `og:title` e JSON-LD,
  `/robots.txt` `text/plain`, `/sitemap.xml` `application/xml`, `/manifest.json`
  `application/manifest+json`, `/sw.js` `text/javascript` e `no-cache`, service worker attivo,
  titolo corretto su `/` e `/film/44`. Nuovi test Playwright: 6 (tre rotte per due project). Dieci
  degli undici P2 del review restano aperti; l'unico chiuso è quello delle intestazioni di
  verifica, ora a `6b5d029`. `docs/app/overview.md` cita ancora 40 test Playwright.

- **2026-12-11** — ciclo `v1-qualita-lancio`, sessione interrotta su richiesta dell'utente
  dopo i passi 0-8 e la parte iniziale del 9. Baseline misurata e committata prima di toccare
  l'interfaccia (`docs/reviews/qualita-lancio-baseline-2026-12-11.md`): Lighthouse mobile
  LCP 6,30 s, performance 0,56; axe 19 nodi serious su Home/dettaglio/Località; 22
  `accessibilityLabel`; bundle 2.137 KB (1.024 KB JS). Direzione visiva `true-black flat`
  scritta in `docs/app/design.md`, con rapporti di contrasto calcolati e test che li
  bloccano (`colors.test.js`, `theme.test.js`). Home rifatta (hero senza sfondo sfocato,
  date bianche/invertite, griglia a 3 colonne, quattro stati), dettaglio con le tre azioni
  sopra la piega, mappa con stile OpenFreeMap `dark`, shell con focus visibile e `inert`
  sulle schermate inattive. Accessibilità: axe zero violazioni serious sulle tre schermate
  dopo il render dei dati, 48 `accessibilityLabel` (erano 22), target 44/24 verificati da
  Playwright. Prestazioni: code splitting delle schermate non iniziali, gzip anche su font
  nel server di prova, loghi WebP (da 61/52 KB a 20/13 KB), niente splash sul web,
  `CityContext` che non attende la posizione per il primo paint. Misure del giorno:
  Lighthouse mobile first-run LCP 4,16 s; Playwright 4G+CPU 4x first-run 2,47 s e Home con
  dati 2,62 s (da 10,39 s). Il criterio `< 2,5 s` su Lighthouse resta aperto (passo 9 TODO).
  Numeri: **223 test app** (31 suite), **56 Playwright passati + 2 skip previsti**,
  `expo-doctor` 20/20, `make check-console` OK, export web verde. Backend e scraper non
  toccati: `make test` e `make test-scraper` `N/A`; conteggi letti con
  `pytest --collect-only` (287 e 728). Restano TODO i passi 9-14: chiusura LCP, test di
  `SearchTab` e dei componenti ancora scoperti, allineamento dei numeri in README/docs,
  `problemi-aperti.md`, checklist di lancio e gate finale. Il piano contiene §Stato al
  2026-12-11 con il dettaglio della ripresa.

- **2026-12-11** — ciclo `v1-qualita-lancio`, passi 13-14 chiusi. Checklist di lancio del
  `product.md` §6 eseguita punto per punto e scritta in
  `docs/reviews/qualita-lancio-2026-12-11.md` (il piano indicava `...-2026-12-08.md`: deviazione
  di data dichiarata nel referto): **5 PUBBLICATI** (copertura, freschezza, scala, distribuzione,
  documentazione) e **3 RIMANDATI** (legale: footer e rotta `Legal` solo dalla Home; qualità: LCP
  3,131 s Lighthouse e 2,616 s Playwright 4G contro il criterio di 2,5 s; misura: `ANALYTICS_SRC`
  vuota e fornitore U3 non scelto). Numeri veri: **250 test app** (37 suite), **58 Playwright**
  (56 eseguiti + 2 skip), **287 backend**, **728 scraper**, **13 deploy**, **1.278** totali. Gate
  verdi: `npx jest`, `expo export --platform web`, `npx playwright test`, `expo-doctor` 20/20,
  `make check-console`; backend e scraper non toccati, `make test` e `make test-scraper` `N/A`.
  Resta aperto il passo 9 (LCP: due run 2,616 / 2,608 s; dopo le due leve scartate ~2,68-2,72 s).
  Scoperta: la produzione `cineposto.fly.dev` serve la build del `2026-12-10` (`6b5d029`, bundle
  `index-9779afe9…`): primo testo 3,0 s e LCP 3,16 s su rete vera contro 0,4 s dello stesso HEAD
  in locale, per il `CityContext` che aspetta il permesso di posizione. Il deploy di `a1b0d0a` è
  **rimandato dopo la review** (decisione dell'utente); la produzione serve 26 fonti contro le 30
  dell'output attuale, allineamento atteso con deploy e run successivi. Conteggi stantii ripuliti
  in `AGENTS.md`, `docs/panoramica.md`, `docs/development.md`, `docs/development-windows.md` e
  nell'intestazione di `docs/app/overview.md`. Passi 13 e 14 del piano `DONE`.

- **2026-12-11** — chiusura del ciclo `v1-qualita-lancio` dopo la review di chiusura
  (`docs/reviews/v1-qualita-lancio-2026-12-11.md`): verdetto **BLOCK** con cinque P1, tutti chiusi
  — legale raggiungibile da ogni schermata (`a61808f`), lingua `lang="it"` (`2dc5a6e` backend e
  `301ba26` app), target mappa a 44 px (`b7c6051`), Home senza `/oggi/undefined` (`5e0d35d`), LCP
  rinegoziato per iscritto (sotto). P2 chiusi nello stesso giro: Riprova nel dettaglio offline
  (`4dc4543`), errori di console intercettati dallo smoke (`a306d53`), `og:image` dei film dal
  proxy locandine (`1ffee4b`), conteggi, nome della baseline e `docs/index.md` allineati.
  **Q3 rinegoziato, non raggiunto**: la misura che vale è quella reale 4G applicata, **2,600 s**
  Playwright CDP (peggiore di due run: 2,572 e 2,600); **3,043 s** Lighthouse 13.8 mobile simulato
  (`--form-factor=mobile --screenEmulation.mobile=true --throttling-method=simulate
  --throttling.cpuSlowdownMultiplier=4`, peggiore di 3,019 e 3,043) dichiarato **diagnostica più
  severa, non gate**; primo paint reale senza throttling **0,40 s**; pavimento del bundle iniziale
  **2,736 s** bloccando ogni sottorisorsa (986 KB raw / 270 KB gzip). Leve misurate e scartate:
  subset del font Ionicons (tenuta, −1,1 s), shell+chunk della Home (+81 ms), `expo-location`
  dinamico (−3 KB gzip, LCP invariato). **Misura attiva `RIMANDATO` per scelta**: `ANALYTICS_SRC`
  vuota, fornitore U3 non scelto, privacy 1.2 dichiara nessuna misura; si lancia senza misura, con
  il motivo scritto in `product.md` §6. Numeri finali: app **258** (37 suite), backend **293**,
  scraper **728**, deploy **13**, totale **1.292**; Playwright **66 passati + 2 skip**. Documenti
  allineati (`README.md`, `AGENTS.md`, `panoramica.md`, `development*.md`, `app/overview.md`,
  `docs/index.md`, help del `Makefile`), baseline rinominata
  `qualita-lancio-baseline-2026-12-11.md`, `problemi-aperti.md` ripulito (via la voce P1 LCP: la
  decisione vive nel brief e in `product.md`). **Deploy di HEAD pendente** dopo la review finale:
  la produzione serve ancora `6b5d029` del 10 dicembre. Backend toccato dai fix (`2dc5a6e`,
  `1ffee4b`) con gate `make test` **293**; scraper non toccato (`N/A`, **728** di collect).
  `make check-console` OK.

- **2026-12-11** — chiusura dei documenti del ciclo `v1-qualita-lancio` dopo la seconda review: il
  referto `docs/reviews/v1-qualita-lancio-2026-12-11-2.md` dà **PASS**, zero P0 e zero P1; i cinque
  P1 del `BLOCK` sono chiusi con test di regressione e i conteggi tornano con l'output dei comandi,
  non con una ricostruzione statica. I quattro P2 della revisione sono chiusi: `da5177c` dichiara in
  `release-v1.md` che il criterio LCP precedente di 2,5 s non è stato raggiunto, aggiorna
  l'intestazione del `plan-brief.md` e riscrive il §Debito noto di `AGENTS.md` (debito dei test
  chiuso, **258** test in **37** file); `a9d24a0` fa pretendere allo smoke la radice `/` esatta, così
  non confonde il fix scelto con l'alternativa scartata. Restano valide le decisioni già scritte
  nella riga sopra: Q3 rinegoziato coi numeri misurati e misura attiva `RIMANDATO` per scelta. Gate
  eseguiti davvero sul codice finale (`a9d24a0`): Jest **258** in **37** suite, Playwright **66
  passati + 2 skip**, export web, `expo-doctor` 20/20, `make check-console`, backend `make test`
  **293**, `make test-scraper` **728**, `make deploy-test` **13**, `make lint`; totale **1.292**.
  **Push, CI e deploy ancora da fare**: la produzione serve `6b5d029` del 10 dicembre. Documenti
  chiusi: il passo 13 del piano cita ora anche i due referti di review; `problemi-aperti.md` non
  aveva voci residue da cancellare (la voce LCP era già uscita in `71f568d`) e `docs/index.md` non
  elenca i referti singoli, quindi resta com'è.

- **2026-12-11** — deploy in produzione e chiusura del P0 del job notturno. Primo deploy
  dell'immagine `deployment-01M9JP4R5M1X34DBJWG3CEQ4DE` alle `2026-12-11T13:56Z` (macchina
  `80ee113b137e28` in stato buono), poi redeploy di `69043bd` dopo il fix del registro. Verifica in
  produzione: `<html lang="it">`, bundle nuovo, `og:image` dei film su
  `cineposto.fly.dev/api/v1/img/poster`, `robots.txt`/`sitemap.xml`/`manifest` con i content-type
  giusti, primo paint/LCP **0,53-0,74 s** su rete vera (era 3,16 s) e URL della Home `/` senza
  `undefined`. **P0 trovato e chiuso**: la run delle 09:00 non scriveva nulla dal 10 dicembre;
  `deploy/fly.Dockerfile` installava `scraper/` in `site-packages` e `registry.py` cercava
  `data/cinemas_master.json` accanto al sorgente (`site-packages/data/...`, inesistente), con
  «Nessuna sala selezionata dai filtri: run non avviata». Fix `ad1add8`: risoluzione robusta in
  `registry.py` (override `CINEPOSTO_REGISTRY_PATH`, sorgente, pacchetto) e
  `pip install -e /opt/scraper-src` nel Dockerfile; 7 test nuovi in
  `scraper/tests/test_registry_path.py`, prova con lo stage Python reale (`COVERED 0` prima,
  `COVERED 30` dopo). Rete di sicurezza `69043bd`: `deploy/tests/test_fly_dockerfile.py` asserisce
  l'install editable (rosso con `pip install` semplice, verificato). Run manuale autorizzata
  dall'utente dopo il redeploy: scrape `python -m scraper.main --once` → 60 film attivi, 28 fonti
  fresche, 1 errore; seed `python -m app.seed_from_json` → 30 cinema, 60 film, 938 showings. API:
  `latest_scraped_at=2026-12-11T15:18:34Z`, `age_hours=0`, `is_stale=false`, 30 cinema, 30 fonti,
  2159 showings. Numeri finali: app **258**, backend **293**, scraper **735** (728 + 7), deploy
  **14** (13 + 1), totale **1.300**. Lancio in soft launch: Q3 rinegoziato, misura U3 `RIMANDATO`
  per scelta, copertura visibile 30 sale.

- **2026-12-11** — board della release allineata ai piani chiusi nel commit `1ec3226`: in
  `release-v1.md` i tre piani nazionali (`v1-scraper-nazionale`, `v1-backend-nazionale`,
  `v1-app-nazionale`) passano a `DONE` con i referti e i cicli di fix che li hanno chiusi, e
  l'intestazione cita il commit `b4e022a`. Il push doc-only su `origin` chiude il ritardo rispetto
  a `b4e022a`, che era l'ultimo commit remoto. Nessun codice toccato e gate non rieseguiti (solo
  documenti); **CI da verificare** dopo il push.

- **2026-12-12** — ciclo `copy-nazionale-20261212`: il copy pubblico dichiara il perimetro
  nazionale. Applicato in `backend/app/services/seo_service.py` nei quattro punti (description di
  default, titolo della home, description di ripiego e titolo della scheda film),
  `deploy/web/manifest.json`, `deploy/web/og.svg` (titolo, riga grande e tagline maiuscola) e
  `README.md:3`; `og.png` rigenerato dall'SVG con il Chromium di Playwright, **1200×630**.
  `AGENTS.md:8` resta invariato: richiede una conferma esplicita dell'utente, non arrivata; il P2
  del testo legale «termini» resta un ciclo separato. La voce P2 è cancellata da
  `docs/problemi-aperti.md` insieme alla sua intestazione. **P1 trovato dal gate e chiuso**: la CI
  del push doc-only era rossa perché il layer `cinema-cluster-count`
  (`app/src/components/mapHtml.js`) non dichiarava `text-font`; MapLibre chiedeva `Open Sans
  Regular` (404 su OpenFreeMap) e il numero nei cluster non si disegnava. Test di regressione in
  `app/src/components/__tests__/mapHtml.test.js` (rosso prima, verde dopo), fix `bc0163d` con
  `Noto Sans Regular`. Commit del ciclo: `1431bb2` piano, `560f188` diario board, `df8fa3b` P1
  registrato, `bc0163d` fix P1, `87f47a3` stato passo 1, `2da7021` test copy, `05767a8` fix backend, `5f7c45d` fix deploy,
  `fd2f0ad` README e stato, `25044a2` og.png. Gate misurati: `make lint` exit 0, `make test`
  **296** backend, `make deploy-test` **16**, app Jest **259** (37 suite; in serie perché il
  runner Windows va in timeout con i worker paralleli), Playwright **66 passati + 2 skip**,
  `expo-doctor` **20/20**, `rg -n "Umbria" backend/app/services/seo_service.py deploy/web` vuoto;
  totali **1.306** (735 scraper + 296 backend + 259 app + 16 deploy). CI verde sul push `bc0163d`
  (run `48897747597`).

- **2026-12-12** — review del ciclo `copy-nazionale-20261212`, due angoli a contesto fresco
  (correttezza/sicurezza e contratto): **nessun P0/P1**, verdetto `PASS`. Evidenza TDD completa: i
  **4 test backend** e i **2 deploy** del copy sono stati visti rossi sul codice attuale prima dei
  fix `05767a8` e `5f7c45d`, poi verdi; il test del P1 glyph era rosso prima di `bc0163d`. Restano
  tre P2 di documentazione: i conteggi in README, AGENTS, Makefile e `docs/` sono ancora
  293/258/14/1.300 contro i 296/259/16/1.306 misurati; sono registrati in `problemi-aperti.md` e
  rinviati (AGENTS richiede conferma esplicita, il resto è una passata unica). Referto in
  `docs/reviews/copy-nazionale-20261212.md`.

- **2026-12-12** — chiusi i P2 rimasti dalla seconda review del copy. `LocationTab.js` senza
  città scelta non titola più «Cinema in Umbria» ma «Cinema in Italia» (test rosso prima, verde
  dopo; app a **260**); intestazione di `problemi-aperti.md` aggiornata a `dbd267f` / `2026-12-12`;
  passata unica sui conteggi dopo conferma esplicita per `AGENTS.md`: **296** backend, 735
  scraper, **260** app, **16** deploy, **1.307** totali in README, AGENTS, Makefile,
  `development.md`, `development-windows.md`, `panoramica.md`, `stato-e-diario.md` e
  `app/overview.md`; la voce P2 dei conteggi è cancellata. `AGENTS.md:8` resta invariato: serve
  una decisione sul perimetro nazionale, non sui conteggi. Gate: `make lint` verde, `make test`
  **296**, `make deploy-test` **16**, app Jest **260** in 37 suite; push e CI al termine della
  sessione.

- **2026-12-12** — la CI del push `8e22260` è nata rossa su `expo-doctor`: il registro Expo ha
  spostato le patch attese a `expo ~58.1.3` e `expo-file-system ~58.0.18` (19/20 check passati).
  Allineate con `npx expo install` più `npm install` (nessun'altra dipendenza toccata);
  `expo-doctor` **20/20**, Jest **260**, export web verdi. Commit `babc2a6`; nuovo push.

- **2026-12-12** — ciclo `ship-stato-20261212`: allineati i file della ship a HEAD `69de8b1`.
  `release-v1.md` aggiorna i conteggi (296 backend, 735 scraper, 260 app, 16 deploy, 1.307),
  chiude U1/U2 (email e titolare nella privacy 1.2), dichiara U3 `RIMANDATO`, la produzione alla
  release v19 del `2026-12-11` e i fix del 12 dicembre non deployati, e aggiunge "Cosa resta"
  (copertura 30 su 4 regioni verso ~300-400, ricavi, store, dominio, P2). `product.md` §10 passa
  ad "Aperto dopo il lancio"; `stato-e-diario.md` riscrive lo stato di oggi. Nessun codice
  toccato; fatti verificati su `legal.js`, CI (`69de8b1`) e `cinemas_master.json`.

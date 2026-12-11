# CinePosto — Problemi aperti

> Verificato su `main` (`1ffee4b`) il `2026-12-11`: le voci risolte sono state cancellate; restano
> aperti i limiti delle fonti e i P2 dei cicli.

**Come si usa questo file.** Qui finisce tutto ciò che **oggi non funziona** o non è ancora
coperto, con la prova che lo dimostra. Quando un problema si risolve, **la voce si cancella**:
niente "risolto il…", niente voci barrate. La storia sta solo in `stato-e-diario.md`. Questo file
non è una roadmap: le cose da fare che non sono difetti stanno in `README.md` (roadmap) e in
`scraper/copertura.md` (sale non coperte).

## Formato di una voce

### <titolo breve>
**Dove**: `<file>:<riga>` · **Prova**: `<comando>` → `<esito>` · **Data**: `<data>`
Una o due righe: cosa dovrebbe succedere e cosa succede invece.

## Voci aperte

### P1 — I conteggi dei cluster non hanno i glyph della mappa
**Dove**: `app/src/components/mapHtml.js:347-357` · **Prova**: `npx playwright test e2e/smoke.spec.js --project=desktop -g clustering` → 404 su `https://tiles.openfreemap.org/fonts/Open%20Sans%20Regular,Arial%20Unicode%20MS%20Regular/0-255.pbf`; la CI del push `560f188` (run `48895440151`) è rossa sullo stesso smoke, anche al retry · **Data**: `2026-12-12`
Il layer `cinema-cluster-count` non dichiara `text-font`: MapLibre usa il default «Open Sans Regular», che OpenFreeMap non ospita, e il numero dentro i cluster non viene disegnato. Fix: dichiarare `Noto Sans Regular`, il font dello stile `dark`.

### P2 del referto legale del 2026-12-08

Finding P2 del referto `docs/reviews/v1-legal-prodotto-2026-12-08.md`, non corretti nel ciclo
che ha chiuso P0 e P1. Ognuno ha la sua prova; il referto ha il dettaglio completo.

Due P2 del referto sono stati chiusi di passata dal fix stesso, senza voce: il test tautologico
«PRIVACY_VERSION» (riscritto dal passo 12) e il criterio dello screenshot nel passo 7 del piano
(riscritto sul comportamento reale). Il settimo (footer legale solo dalla Home) è chiuso da
`a61808f`, che monta il footer in tutte le schermate e la rotta `Legal` in tutti gli stack. Restano
aperti i sei sotto.

- **User agent dichiarato nei log** — `app/src/constants/legal.js:46`,
  `docs/legal/privacy-policy.md:15`: il backend non registra lo user agent. Fix: toglierlo dal
  testo o aggiungere il campo al log applicativo.
- **Città del titolare con parentesi annidate** — `app/src/constants/legal.js:26` (resa a
  `app/src/screens/LegalScreen.js:165`): l'app mostra «Sansepolcro (AR))», la copia
  «Sansepolcro, AR». Fix: `TITOLARE_CITTA = 'Sansepolcro, AR'`.
- **Crediti senza gli autori del `LICENSE`** — `app/src/constants/legal.js:206`: nomina solo
  Andrea Cestelli, `LICENSE:3-4` ne nomina quattro (Team RepCode). Fix: riportare la riga di
  copyright del `LICENSE`.
- **`formatLegalDate` accetta giorni inesistenti** — `app/src/screens/LegalScreen.js:68-83`:
  `formatLegalDate('2026-02-31')` restituisce «31 febbraio 2026». Fix: validare il giorno contro
  i giorni del mese, con test.
- **Validazione email duplicata e divergente** — `app/src/screens/LegalScreen.js:88-90` e
  `app/src/components/AppFooter.js:11-12`: due regole diverse, e il ramo «indirizzo non
  disponibile» è codice morto con `EMAIL_CONTATTO` valorizzato. Fix: un'unica `isValidEmail`.
- **Perimetro «Umbria» nei termini** — `app/src/constants/legal.js:132`,
  `docs/legal/termini.md:7`: «cinema dell'Umbria», mentre `docs/product.md:141` dichiara il
  prodotto nazionale. Fix: riscrivere la sezione sul perimetro nazionale o dire che la copertura
  parte dall'Umbria.

### P2 della review di chiusura del referto legale (2026-12-08)

Finding P2 emersi dalle due review finali dei commit di correzione (correttezza/sicurezza e
coerenza col contratto). Non bloccano; il dettaglio è nei referti di sessione.

- **Il test di allineamento non legge il corpo dei documenti** —
  `app/src/constants/__tests__/legal.test.js:105` controlla solo le prime cinque righe di ogni
  copia; `docs/legal/privacy-policy.md:83` ripete data e versione nel corpo e può divergere senza
  far fallire nulla. Fix: asserire il paragrafo «in vigore dal … versione …» delle copie.
- **Le copie `termini.md` e `note-legali.md` non hanno test di contenuto** —
  `app/src/constants/__tests__/legal.test.js:105`: l'allineamento controlla solo le prime cinque
  righe; le asserzioni su posizione, retention e destinatari girano su `legal.js` e, per la
  privacy, su `privacy-policy.md` (`:119`, `:153`). Una frase falsa reintrodotta solo in
  `termini.md` o `note-legali.md` resta verde. Fix: applicare le stesse asserzioni alle due copie.
- **Intestazioni di verifica ferme nei brief** — `docs/briefs/v1-legal-prodotto/plan-brief.md:3`
  e `docs/briefs/v1-legal-prodotto/plan.md:3` (`d82b111`) sono stati modificati nei commit del
  ciclo ma dichiarano il commit precedente. Fix: aggiornare il commit di verifica.

### P2 del referto registro sale (2026-12-08-2)

Finding P2 del referto `docs/reviews/v1-registro-sale-2026-12-08-2.md`, non corretti nel ciclo
che ha chiuso P0 e P1 (`2026-12-09`). Di passata sono stati chiusi il path dell'indice e la
riga fuori tabella; l'ottavo finding (intestazioni di verifica) è chiuso dalla convenzione
dichiarata in `docs/index.md` §Convenzioni. Restano:

- **`--check` va in traceback su stato o slug mancante** — `scraper/scraper/tools/registry_merge.py:285`
  (`_counts`) e `:543` (`_validate_manual`): una voce con `status` fuori da `STATUSES` o `slug`
  assente solleva `KeyError` prima di stampare l'errore (`_counts([{'status': 'bogus'}])` e
  `_validate_manual([{}], [])` → `KeyError`). Fix: rendere i due punti difensivi.
- **MiC assente saltato in silenzio con `--source all`** — `scraper/scraper/tools/ingest_cinemas.py:113-116`:
  se manca `MIC_CSV`, il registro viene scritto degradato senza `check_registry`. Fix:
  richiedere il file per `all`/`mic` e validare prima di scrivere.
- **`source` ancora opzionale nel brief originale** — `docs/briefs/v1-registro-sale/plan-brief.md:39-41`:
  `REQUIRED_FIELDS` lo impone. Fix: spostarlo tra i campi obbligatori.
- **Mojibake residuo nell'appendice Umbria** — `docs/scraper/copertura.md:589-653`: sequenze
  `├`/`┬` al posto di «à»/«è» e delle virgolette («Citt├á della Pieve», «┬½Ciak... si mangia┬╗»).
  `scraper/scraper/tools/ingest_cinemas.py` e `docs/stato-e-diario.md` ora sono UTF-8 puliti.
  Fix: ripristinare l'UTF-8 nella tabella.
- **Test dedup senza eccezione stagionale** — `scraper/tests/test_registry.py:230`: vieta coppie
  omonime sotto 150 m anche quando una è `seasonal`, mentre `_deduplicate` e `_validate_dedup`
  le ammettono. Fix: applicare la stessa eccezione nel test.
- **`clean_city` non canonicalizza** — `scraper/scraper/tools/registry_data.py:325`: città come
  `Faena`, `S.agata Bolognese`, `Bolzano - Bozen` non risolvono. Fix: alias o lookup dal registro
  comuni. Il nuovo check città/regione le salta quando non risolvono, quindi non produce falsi
  positivi.

### La tab bar di React Navigation usa la prop pointerEvents deprecata su web
**Dove**: `node_modules/@react-navigation/bottom-tabs/src/views/BottomTabBar.tsx:385` e
`BottomTabView.tsx:326` · **Prova**: avvio del dev server (`npx expo start --web`) + console del
client web → `props.pointerEvents is deprecated. Use style.pointerEvents` · **Data**: `2026-09-23`
react-native-web 0.21 depreca la prop `pointerEvents` delle View in favore di `style.pointerEvents`.
La tab bar di React Navigation 7 la passa ancora come prop (`pointerEvents={isTabBarHidden ? 'none' :
'auto'}`), quindi la console web del dev server mostra un warning che non viene dal nostro codice:
l'istanza nostra (`app/src/screens/FilmsTab.js`) è stata corretta nella stessa data. Si risolve con un
upgrade di react-navigation che converta la prop in stile; non si patcha `node_modules`.

### Il confronto dello slug del permalink si rompe con query o fragment
**Dove**: `scraper/scraper/connectors/postmodernissimo.py` (`_first_films_permalink`) · **Prova**:
`_first_films_permalink('"permalink":"https://www.postmodernissimo.com/films/x?fbclid=1"', 0, 200,
'x')` → `None` · **Data**: `2026-11-21`
Lo slug si ricava con `rstrip("/").split("/")[-1]` sulla stringa grezza: se il payload porta
query o fragment (`?fbclid=…`, `#trailer`) il segmento non combacia e la risoluzione fallisce in
silenzio (film con `source_url` assente, nessun log). Oggi i fixture e i dati committati hanno URL
puliti, quindi è latente. Fix: `urlparse(permalink).path` prima dello split.

### The Space risponde 403 solo dagli IP datacenter: CineMap è il ripiego accettato
**Dove**: `scraper/scraper/connectors/thespace.py` (`_scrape_via_api`) · **Prova**: la stessa
`POST https://www.thespacecinema.it/api/microservice/auth/token`, con gli stessi header e lo stesso
User-Agent, eseguita due volte il 2026-11-29: dalla macchina Fly `80ee113b137e28`
(`CF-RAY: …-FRA`) → `403 Forbidden`, `Cf-Mitigated: challenge`, body `<title>Just a moment...</title>`;
dal PC di sviluppo su rete residenziale (`CF-RAY: …-MXP`) → `200 OK` con `microservicesToken`,
`microservicesRefreshToken`, `accessTokenExpirationTime`. Riverifica del `2026-12-05` dalla stessa
macchina Fly `80ee113b137e28` (regione `fra`): `GET
https://www.thespacecinema.it/cinema/terni/al-cinema` → `403`, `CF-RAY: a654b6ab8e2a1e1c-FRA`,
`Cf-Mitigated: challenge`, body `<title>Just a moment...</title>` · **Data**: `2026-12-05`
Le due richieste del 2026-11-29 differiscono solo per l'IP: il sito risponde, il connettore è
corretto. È Cloudflare che applica la managed challenge all'ASN del datacenter; la prova del
2026-12-05 conferma che la pagina venue è ancora chiusa dalla produzione. **Verdetto: CineMap
ripiego accettato** (`connectors/cinemap.py`), che pubblica le stesse sessioni come
`schema.org/ScreeningEvent` ed è raggiungibile da Fly. Restano **non valutabili**, finché la fonte
ufficiale è bloccata, i campi che il ripiego non espone: il numero di sala (`screenName` →
`Showing.screen` sempre `None`), gli attributi di sessione oltre la lingua (`2D`, `3D`, `IMAX`,
rassegne, in `Showing.session_attributes`) e l'URL di prenotazione della singola sessione (CineMap
espone `offers.url` ufficiale ma consolidato per data e lingua, non per orario); anche la
risoluzione del venue id da `/showings/cinemas` resta fuori dal percorso CineMap. I metadati del
film (poster, trama, generi, regia, durata, anno) restano coperti dalla pagina film di CineMap.
Non esistono host alternativi: la
piattaforma del gruppo Vue (`www.myvue.com`) risponde 200 da Fly ma espone solo i 91 venue UK; gli
host italiani dei certificati (`api-int`, `sc10api`, `partner`, `api`, `anteprime`) stanno sulla
stessa zona di `www`; il frontend chiama gli orari su `/api/microservice/showings/...` sullo stesso
origin e `api-int.thespacecinema.it/prod/api/v1/` serve solo l'area fedeltà. Il ripiego **CineMap**
è attivo dal 2026-11-29. Le osservazioni su myvue.com (91 venue GBP,
nessun italiano), sul feed RSS di myMovies («Pagina in manutenzione») e sui bundle JS (base
`/showings` relativa, `api-int…/prod/api/v1/{reward,subscription}`) sono verifiche di sessione del
2026-11-29, non riproducibili da un comando del repo. La fonte ufficiale resta illeggibile dalla
produzione: se Cloudflare smette di bloccare l'ASN, il ripiego non viene
usato; se CineMap cambia struttura o chiude l'accesso, le due sale tornano mute. Le alternative a
pagamento (licenza CloakBrowser, proxy residenziale) sono state scartate per scelta: nessuna spesa.

### I lettori di dettaglio non hanno un guard esplicito su `/extra/`
**Dove**: `scraper/scraper/connectors/postmodernissimo.py` (`fetch_film_detail`,
`_fetch_detail_shows`) · **Prova**: `grep -n "_EXTRA_ROUTE" scraper/scraper/connectors/postmodernissimo.py`
→ solo in `_parse_rsc_payload` · **Data**: `2026-11-21`
Nessuna richiesta verso la route morta parte oggi, perché il permalink è già filtrato a monte (e
`_fetch_detail_shows` ha il guard gemello per `/eventi/`). La promessa "mai una GET verso
`/extra/`" dipende da quel solo punto: una futura modifica che conservi un permalink `/extra/`
farebbe partire una 404 registrata come errore `detail`. Fix: le due righe gemelle del guard
`/eventi/`.

### La programmazione corrente di Astra San Giustino è vuota: la fonte espone solo l'archivio 2025
**Dove**: `scraper/scraper/connectors/cinema_astra_san_giustino.py` · **Prova**: sonde del `2026-12-05` → `GET https://www.astrazioni.net/programmazione/` 200 con 0 eventi; `GET https://www.astrazioni.net/programmazione/cinema` 200 con 0 eventi; `GET https://www.astrazioni.net/programmazione/archivio` 200 con eventi del 2025 (ultimo `16/12/2025`) · **Data**: `2026-12-05`
Il parser legge il markup reale delle date (`h3` + `.views-field-nothing` + `dc:date`), ma al 2026-12-05 la sala non pubblicava la programmazione corrente: le due pagine attuali restituiscono il contenitore `view-eventi-astra` senza gruppi datati, mentre l'archivio si ferma al 2025. La sala resta `occasionale`: il connettore restituisce `[]` senza errori e il canarino sorveglia la struttura; nessun orario inventato.

### Ed Lewis: la fonte comunale è paginata ma il tetto lascia fuori gli eventi oltre la quinta pagina
**Dove**: `scraper/scraper/connectors/cinema_ed_lewis.py:172` (`collect_ed_lewis_events`) · **Prova**: sonde del `2026-12-05` → `GET https://comune.montone.pg.it/eventi` 200 con `total="207"` e `load-url="https://comune.montone.pg.it/menu/2619123/carica"`; `GET …/carica?page=2` 200 JSON `{"data": [6 eventi]}`, `meta.last_page=35`, 0 eventi in comune con la pagina 1 · **Data**: `2026-12-05`
Il parametro `page` è rispettato: il connettore legge fino a `ED_LEWIS_MAX_PAGES=5` pagine / `ED_LEWIS_MAX_EVENTS=30` eventi, deduplica per `id` e tiene la pagina 1 se una successiva fallisce. Resta il limite reale: la fonte è un elenco di **eventi comunali** (non una programmazione cinematografica) con 207 eventi in 35 pagine, quindi un evento della sala oltre la quinta pagina resta fuori e gli eventi misti richiedono filtro. Se la sala pubblica con regolarità su un canale dedicato, valutare una fonte più diretta.

### P2 del ciclo scraper nazionale (2026-12-09)

- **Quattro `website` del registro rispondono 404** — `scraper/data/cinemas_master.json`:
  `cinema-teatro-nuovo-varese` (`https://www.filmstudio90.it/cinema-teatro-nuovo-varese/`),
  `arena-4-palme-bari` (`https://www.multicinemagalleria.it/arena-4-palme-2/`),
  `centrale-viareggio` (`http://www.viareggiocinema.com/cinema-centrale/`) e
  `giometti-cinema-pesaro-pesaro` (`https://www.ucicinemas.it/uci_pesaro/index.php/`).
  **Prova**: `scraper/data/platform_census.json` → i quattro campioni hanno `"status": 404`;
  tabella in `docs/scraper/piattaforme.md` §Falsi positivi. **Data**: `2026-12-09`. Le prime tre
  sono `pending` e non bloccano la run; la quarta è una sala `pending` con un dominio che non la
  serve più. Fix: rivalutare gli URL al prossimo giro di registro.
- **`main.py` è a 671 righe, sopra la soglia di 400** — `scraper/scraper/main.py` contiene ancora
  dedup, fusione per Wikidata, delta e scrittura output; il blocco stato/checkpoint è già stato
  estratto in `run_state.py`. **Prova**: `(Get-Content scraper/scraper/main.py).Count` = 671;
  `AGENTS.md` §Qualità strutturale («oltre 400 righe si spezza»). **Data**: `2026-12-09`. Fix:
  estrarre in un modulo `dedup.py`/`merge.py` con i test già esistenti, senza cambiare il
  comportamento.
- **`NOTICE` parla ancora di sole sale dell'Umbria** — `NOTICE:28` dice «siti pubblici delle
  singole sale dell'Umbria», mentre il registro copre 30 sale in Umbria, Lombardia, Sardegna e
  Veneto. **Prova**: `scraper/data/cinemas_master.json` → `meta.counts.covered=30` e
  `meta.platform_covered` con le 4 sale fuori Umbria. **Data**: `2026-12-09`. Il file è protetto
  da `AGENTS.md` («si modifica solo su richiesta esplicita»): la modifica va chiesta all'utente,
  non fatta in autonomia. Fix: estendere la frase alle sale del registro nazionale.

### P2 del ciclo backend nazionale (2026-12-10)

- **Tetto di 500 KB non verificabile su Roma e Milano** — `docs/backend/api.md` §4.12.
  **Prova**: `scraper/data/cinemas_master.json` → Roma 53 sale e Milano 29, tutte `status:
  "pending"`, zero `covered`; `GET /api/v1/showings?city=Roma&date_from=2026-12-10&date_to=2026-12-17`
  → `200`, corpo `[]`, `X-Total-Count: 0` (2 byte). **Data**: `2026-12-10`. La decisione B3
  («la risposta di una città resta sotto 500 KB») è misurata solo sulle città con sale coperte
  (massimo Perugia, 174.466 byte). Quando i connettori copriranno Roma e Milano, rimisurare il
  payload; se una città supera il tetto, paginare per data (non per cinema) e aggiornare
  `docs/backend/api.md`.

I dieci P2 di `docs/reviews/v1-backend-nazionale-2026-12-10.md` non sono stati corretti nel
ciclo `fix-p0p1-backend-nazionale` (perimetro in `docs/briefs/fix-p0p1-backend-nazionale/plan-brief.md`,
§Esclusioni). Il referto ha `file:riga` e prova di ognuno; qui restano tracciati:

- **`HEAD` senza ETag** — `backend/app/main.py:40`: `_is_cacheable_read` esige `GET`; `HEAD` non riceve ETag né Cache-Control. Fix: accettare `GET` e `HEAD`.
- **Limiter sui path statici** — `backend/app/middleware/ratelimit.py:93` e `:155-167`: su Fly il budget copre `/_expo/*` e il fallback SPA. Fix: limiter ai soli path `/api/`.
- **Query sincrona nel router async** — `backend/app/routers/images.py:47`: `get_poster` è `async` ma fa una query sincrona sull'event loop, prima della cache. Fix: threadpool o allowlist dopo la cache.
- **Indici non usabili dai filtri** — `backend/app/repositories/cinema_repo.py:32`: i filtri usano `lower(trim(colonna))`, gli indici restano inutilizzati e manca l'`EXPLAIN` documentato. Fix: indici di espressione o correzione del documento.
- **Test dell'offset debole** — `backend/tests/test_routers_filters.py:247`: asserisce solo lunghezza e totale; con `offset=0` resterebbe verde. Fix: asserire le righe esatte.
- **Città senza cinema non testata su `/cinema`** — `docs/backend/api.md:268` promette `200`, `[]`, totale `0`; `rg -n 'cinema\?q=' backend/tests` non trova test. Fix: test.
- **Commento con byte diversi dalla misura** — `backend/app/config.py:23` (870 B/riga, 435 KB per 500 righe) contro `docs/backend/api.md:760-761` (500 righe, 422.400 byte, ~845 B/riga, ~412 KB). Fix: allineare.
- **Repository senza chiamanti** — `backend/app/repositories/showing_repo.py:45,60`: `list_by_date` ha solo il test e `list_by_date_range` nessun chiamante di produzione. Fix: rimuoverli col test che li copre.
- **Esempi mancanti per tre parametri** — `docs/backend/api.md:208-212`, `481-484`: `region`, `cinema_slug`, `offset` senza esempio di risposta. Fix: un esempio per ciascuno.
- **Contraddizione sul DNS rebinding** — `docs/briefs/v1-backend-nazionale/plan-brief.md:51` promette «nessuna richiesta verso IP privati» mentre `backend/app/services/poster_proxy.py:12` dichiara il limite noto. Fix: allineare il brief o fissare il transport all'IP validato.

### P2 del referto qualità e lancio (2026-12-11)

- **Il copy pubblico dice ancora «Umbria», mentre il prodotto è nazionale** —
  `backend/app/services/seo_service.py:29,125,152,178` (description di default, titolo della home
  e titolo/description delle schede film), `deploy/web/manifest.json:4` e `deploy/web/og.svg:11,25`;
  restano anche `README.md:3` e `AGENTS.md:8`. **Prova**: `rg -n Umbria deploy/web
  backend/app/services/seo_service.py` → le righe citate; `docs/product.md` §9 (P1) dichiara il
  prodotto nazionale e `docs/index.md` è stato allineato. **Data**: `2026-12-11`. Manifest e asset
  web sono codice: non si toccano da un documento. Fix: cambio di copy con deploy (più una
  decisione esplicita per `AGENTS.md`).

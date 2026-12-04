# CinePosto — Problemi aperti

> Verificato su `f85581b` (2026-12-01): chiusura della copertura (26 sale, 92 comuni spuntati).
> OSM è stato interrogato il 2026-12-01 via mirror (`maps.mail.ru`): la voce sulla terza fonte
> è stata chiusa. I debiti San Giustino/Ed Lewis sono rimandati a un piano dedicato.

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

### Un sequel con numero romano può essere fuso con il primo film
**Dove**: `scraper/scraper/normalizer.py` (`fuzzy_match`, ramo di contenimento) · **Prova**:
`fuzzy_match("Rocky II", "Rocky")` → `True` (le chiavi `rockyii`/`rocky`, la prima contiene la
seconda) · **Data**: `2026-09-23`
La guardia sulle cifre finali protegge «Amori e incantesimi 2» dai numeri arabi, non i numeri
romani («Rocky II») né i titoli che contengono l'altro («Dune»/«Dune Part Two», caso voluto dal
test di contenimento). `_ROMAN_NUM_SUFFIX` (`normalizer.py`) è compilato ma mai applicato:
decidere se usarlo (con un test che «Rocky II» resta «Rocky II») o eliminarlo.

### L'arricchimento Wikidata non aggancia i titoli "urlati" o delle riedizioni
**Dove**: `scraper/scraper/metadata.py` (`_search_fuzzy` / `enrich_film`) · **Prova**:
`scraper/.wikidata_cache.json` → `"cars - 20esimo anniversario" → "__NOT_FOUND__"`; in
`scraper/output/films.json` la forma «CARS - MOTORI RUGGENTI - 20MO ANNIVERSARIO» ha
`wikidata_id: null` · **Data**: `2026-09-23`
Entrambe le forme della riedizione del 20° anniversario di *Cars* restano senza entità: se la
trovassero, la fusione per `wikidata_id` le unirebbe senza bisogno di alias. È il motivo per cui
`title_aliases.py` esiste (soluzione ripiegata, non quella giusta): migliorare la ricerca
dell'entità (titolo originale, anno), poi la voce di alias potrà sparire.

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

### The Space risponde 403 solo dagli IP datacenter: la fonte primaria è inaccessibile
**Dove**: `scraper/scraper/connectors/thespace.py` (`_scrape_via_api`) · **Prova**: la stessa
`POST https://www.thespacecinema.it/api/microservice/auth/token`, con gli stessi header e lo stesso
User-Agent, eseguita due volte il 2026-11-29: dalla macchina Fly `80ee113b137e28`
(`CF-RAY: …-FRA`) → `403 Forbidden`, `Cf-Mitigated: challenge`, body `<title>Just a moment...</title>`;
dal PC di sviluppo su rete residenziale (`CF-RAY: …-MXP`) → `200 OK` con `microservicesToken`,
`microservicesRefreshToken`, `accessTokenExpirationTime` · **Data**: `2026-11-29`
Le due richieste differiscono solo per l'IP: il sito risponde, il connettore è corretto. È Cloudflare
che applica la managed challenge all'ASN del datacenter. Non esistono host alternativi: la
piattaforma del gruppo Vue (`www.myvue.com`) risponde 200 da Fly ma espone solo i 91 venue UK; gli
host italiani dei certificati (`api-int`, `sc10api`, `partner`, `api`, `anteprime`) stanno sulla
stessa zona di `www`; il frontend chiama gli orari su `/api/microservice/showings/...` sullo stesso
origin e `api-int.thespacecinema.it/prod/api/v1/` serve solo l'area fedeltà. Mitigazione attiva dal
2026-11-29: ripiego **CineMap** (`connectors/cinemap.py`), che pubblica le stesse sessioni come
`schema.org/ScreeningEvent` ed è raggiungibile da Fly. Le osservazioni su myvue.com (91 venue GBP,
nessun italiano), sul feed RSS di myMovies («Pagina in manutenzione») e sui bundle JS (base
`/showings` relativa, `api-int…/prod/api/v1/{reward,subscription}`) sono verifiche di sessione del
2026-11-29, non riproducibili da un comando del repo. Resta aperto il fatto che la fonte ufficiale
non è leggibile dalla produzione: se Cloudflare smette di bloccare l'ASN, il ripiego non viene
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

### La programmazione di San Giustino è coperta da un campione, non da una riga reale
**Dove**: `scraper/tests/test_cinema_astra_san_giustino.py` · **Prova**: `GET https://www.astrazioni.net/programmazione/` del `2026-11-30` → la view `view-eventi-astra` è vuota (0 righe) · **Data**: `2026-11-30`
Il connettore e i test funzionano, ma il ramo positivo usa un campione minimo di markup Views: quando il cinema pubblica la settimana, registrare la riga reale come fixture e sostituire il campione. **Rimandato**: piano dedicato dopo la chiusura della copertura (decisione 2026-12-01), non si chiude in `copertura-100-sale`.

### Ed Lewis ha una fonte eventi fragile e non paginata
**Dove**: `scraper/scraper/connectors/cinema_ed_lewis.py` · **Prova**: `GET https://comune.montone.pg.it/eventi` del `2026-11-30` → il markup dichiara `total="205"` ma incorpora 6 eventi e `load-url` non è paginato · **Data**: `2026-11-30`
La sala è attiva ma il programma esce su social/WhatsApp: il connettore legge solo la prima pagina di eventi comunali. Se il cinema pubblica con regolarità su un canale raggiungibile, sostituire la fonte. **Rimandato**: piano dedicato dopo la chiusura della copertura (decisione 2026-12-01), non si chiude in `copertura-100-sale`.

### Melies: il giorno D+7 annunciato in prosa non entra in app
**Dove**: `scraper/scraper/connectors/cinegatti.py` · **Prova**: GET
`https://www.cinegatti.it/sale/cinema-melies/` del `2026-12-04` (due run, 10:30 e 10:52) →
«Giovedì 10 & venerdì 11 proiezioni ore 15.00 - 16.00 - 18.00 - 21.00»; GET
`https://cineposto.fly.dev/api/v1/showings?date_from=2026-12-11&date_to=2026-12-11` → 0 spettacoli
per `cinema-melies` · **Data**: `2026-12-04`
I microdata coprono fino a giovedì 10; il venerdì 11 esiste solo nella prosa della scheda film e va
perso ogni giorno: è la stessa classe del P0 del 10/12, su una data che il referto del 2026-12-03
non copriva. Fix: leggere le righe «Giovedì N & venerdì M proiezioni ore …» come orari.

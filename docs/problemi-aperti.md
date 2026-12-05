# CinePosto — Problemi aperti

> Verificato su `ed6d4fb` (2026-12-05): The Space riverificato dalla produzione (fonte ufficiale
> `403` Cloudflare, CineMap ripiego accettato). Le voci risolte sono state cancellate; restano
> aperti il limite della fonte Astra San Giustino e il limite della fonte Ed Lewis.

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

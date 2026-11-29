# CinePosto — Problemi aperti

> Verificato su `b41bdef` (`2026-11-29`): aggiunta la voce su The Space non scrapabile dalla
> produzione Fly; le altre voci non sono state ricontrollate in questa sessione.
> Precedente: `4c18aa7` (`2026-11-21`, slug del permalink e guard `/extra/`).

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

### The Space non è scrapabile dalla produzione Fly
**Dove**: `scraper/connectors/thespace.py` (`_scrape_via_api`, `_scrape_via_browser`) · **Prova**:
run del 2026-11-29 su Fly (`fly ssh console -C "python -m scraper.main --once"`) → `403 Forbidden`
su `/api/microservice/auth/token`, poi `CloakBrowserLicenseError: No CloakBrowser license key` ·
**Data**: `2026-11-29`
Le due sale The Space (Corciano, Terni) restano a 0 film in produzione, mentre gli altri 6 connettori
scrapano regolarmente (32 film, 139 spettacoli). Da decidere: licenza CloakBrowser nel container
oppure un connettore alternativo per The Space.

### I lettori di dettaglio non hanno un guard esplicito su `/extra/`
**Dove**: `scraper/scraper/connectors/postmodernissimo.py` (`fetch_film_detail`,
`_fetch_detail_shows`) · **Prova**: `grep -n "_EXTRA_ROUTE" scraper/scraper/connectors/postmodernissimo.py`
→ solo in `_parse_rsc_payload` · **Data**: `2026-11-21`
Nessuna richiesta verso la route morta parte oggi, perché il permalink è già filtrato a monte (e
`_fetch_detail_shows` ha il guard gemello per `/eventi/`). La promessa “mai una GET verso
`/extra/`” dipende da quel solo punto: una futura modifica che conservi un permalink `/extra/`
farebbe partire una 404 registrata come errore `detail`. Fix: le due righe gemelle del guard
`/eventi/`.

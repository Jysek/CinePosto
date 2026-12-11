# App — React Native + Expo

> Verificato su `main` (`a788015`) il `2026-12-11`: privacy 1.2, misura condizionale spenta,
> web installabile come PWA con service worker e pagina offline, SEO con head iniettato dal
> backend. 248 test app (Jest + React Native Testing Library, 37 suite) e 58 smoke Playwright
> (56 eseguiti + 2 skip previsti).
> Precedente: `feat/app-nazionale` (`cf55040`) il `2026-12-10`: contesto città esplicito
> (`CityContext`, storage `@cineposto_city`, città più vicina calcolata sul dispositivo),
> selettore città per regione, home e mappa filtrate per città/regione, elenco cinema
> paginato (`X-Total-Count`, tetto 20 pagine), preferiti cinema in
> `@cineposto_favorite_cinemas`, condivisione con link web assoluto, `.ics` reale, privacy 1.1
> che dichiara posizione e preferiti locali, deep link `/film/:id`, `/cinema/:slug`,
> `/oggi/:date`. 149 test app (19 suite) e 38 smoke Playwright (37 eseguiti + 1 skip previsto).
> La storia del file sta in `docs/stato-e-diario.md`.

App mobile/web di CinePosto: mostra i film in programmazione dei cinema italiani nel
contesto di una città scelta esplicitamente, con orari per data e sala, ricerca,
dettaglio film, mappa, preferiti cinema, condivisione e calendario. Consuma il backend
FastAPI del monorepo.

Stato: **integrata e funzionante su web e smartphone**, agganciata al backend
(non più mock). Sostituisce la vecchia app placeholder basata su Expo Router.

---

## Stack

| Cosa | Versione / scelta |
|---|---|
| React Native | 0.88.2 |
| Expo | SDK 58 |
| React | 19.3.0 |
| Navigazione | **React Navigation 7** (bottom-tabs + native-stack) — entry classico `App.js`, *non* Expo Router |
| Linguaggio | JavaScript `.js` |
| Web | `react-native-web` 0.21.4 (stessa codebase per il browser) |
| Mappa | OpenFreeMap + MapLibre GL JS dentro `react-native-webview` (nativo) / `<iframe>` (web) |
| Storage locale | `@react-native-async-storage/async-storage` (città e preferiti) |
| Posizione | `expo-location`, solo sul dispositivo: al server va il nome della città |
| File e condivisione | `expo-file-system` + `expo-sharing` per il `.ics` su telefono; download sul web |

> **NON usare `npx create-expo-app`**: il progetto è già inizializzato, basta
> `npm install`. Per rigenerare i file nativi si usa `npx expo prebuild`, non un
> template nuovo.
>
> Per il nativo non si inseguono le release di **Expo Go** (supporta solo l'ultima
> SDK e cambia a ogni release): conviene un **development build**
> (`eas build --profile development`), così la versione dell'app la controlliamo noi.

---

## Struttura

```
app/
├── App.js                 ← root: splash + navigazione (tab + stack annidati)
├── index.js               ← registerRootComponent(App)
├── app.json               ← name "CinePosto", slug "cineposto", tema scuro
├── package.json           ← dipendenze SDK 58
├── babel.config.js        ← babel-preset-expo
├── metro.config.js        ← shim web per react-native-webview
├── shims/                 ← codegenNativeComponent.web.js (compat web WebView)
├── assets/                ← logo, icone, loghi cinema (post.jpg, uci.png, the-space.jpg,
│                            zenith.png, castello.png, concordia.png, metropolis.png)
│   └── loghi/             ← 12 PNG 256×256 dei marchi delle sale (vedi «Loghi delle sale»)
└── src/
    ├── api/api.js         ← client HTTP verso il backend + preferiti cinema locali
    ├── context/
    │   └── CityContext.js ← città/regione corrente, storage `@cineposto_city`, posizione
    ├── constants/
    │   ├── config.js      ← API_BASE (configurabile via env)
    │   ├── colors.js      ← palette tema scuro
    │   ├── cinemas.js     ← registro `CINEMA_PRESENTATION`/`CINEMA_LOGOS`: colore, logo, iniziali
    │   └── legal.js       ← testi legali come dati: privacy, termini, note, versione e contatto
    ├── utils/
    │   ├── dates.js       ← date in ora locale (YYYY-MM-DD), prossimi 7 giorni, data+ora locale
    │   ├── mapsUrl.js     ← URL di Google Maps di un cinema (place URL o fallback a coordinate)
    │   ├── search.js      ← confronto testuale senza accenti
    │   ├── cities.js      ← elenco città, filtro per città/regione, centro della mappa
    │   ├── nearestCity.js ← città più vicina alle coordinate, in linea d'aria
    │   ├── share.js       ← messaggio e URL web assoluto di un film, condivisione
    │   ├── ics.js         ← file `.ics` di uno spettacolo (puro) e salvataggio per piattaforma
    │   ├── analytics.js   ← quattro eventi di misura con allowlist e sink inerte senza fornitore
    │   └── timeout.js     ← limite di attesa per un'operazione che può non rispondere
    ├── components/
    │   ├── SwipeableHero.js   ← carosello "hero" della Home
    │   ├── MovieGrid.js       ← griglia locandine adattiva
    │   ├── DateBar.js         ← barra date (oggi + 6 giorni)
    │   ├── StaleDataBanner.js ← avviso "programmazione non aggiornata" (non bloccante)
    │   ├── PosterImage.js     ← poster con gestione immagini panoramiche
    │   ├── SplashScreen.js    ← animazione logo all'avvio
    │   ├── CityPickerSheet.js ← scelta città, raggruppata per regione
    │   ├── CinemaFilterSheet.js ← filtro per sala della Home
    │   ├── CinemaMap.js       ← mappa nativa (WebView)
    │   ├── CinemaMap.web.js   ← mappa web (iframe) — Metro sceglie in automatico
    │   ├── mapHtml.js         ← HTML della mappa condiviso dalle due mappe
    │   └── AppFooter.js       ← footer con i link alle pagine legali
    └── screens/
        ├── FilmsTab.js        ← Home "Films"
        ├── SearchTab.js       ← "Cerca"
        ├── LocationTab.js     ← "Località" (mappa, elenco e preferiti)
        ├── MovieDetailScreen.js ← dettaglio film, condivisione, calendario
        └── LegalScreen.js     ← privacy, termini e note legali
```

---

## Navigazione (`App.js`)

All'avvio parte lo `SplashScreen` animato; a fine animazione si passa alla
`NavigationContainer`. La navigazione è un **bottom-tab** con tre voci:

- **Films** e **Cerca** sono in realtà due piccoli *stack* (lista → dettaglio):
  così `MovieDetailScreen` si apre **dentro** la tab, mantenendo la barra in basso.
- **Località** è una schermata singola (la mappa).

```
SplashScreen
  └─ CityProvider              ← città corrente + catalogo cinema condiviso
       └─ NavigationContainer (linking)
            └─ Bottom Tabs
                 ├─ Films   → Stack(FilmsHome, MovieDetail, Legal)
                 ├─ Cerca   → Stack(SearchHome, MovieDetail)
                 └─ Località → LocationTab
```

### Deep link

`App.js` passa a `NavigationContainer` una configurazione `linking` con prefissi
`https://cineposto.fly.dev` e `cineposto://`:

| URL | Dove apre |
|---|---|
| `/film/:id` | dettaglio del film, dentro la tab Films |
| `/cerca/film/:id` | dettaglio dentro la tab Cerca (stessa schermata, rotta distinta) |
| `/cinema/:slug` | tab Località, con la sala evidenziata e il cenno «Cinema dal link» |
| `/oggi/:date` | Home sulla data indicata (formato `YYYY-MM-DD`, altrimenti oggi) |
| `/legal/:section` | pagina legale (privacy, termini o note) |

Un id mancante o inesistente porta a «Film non trovato» con il bottone per tornare
indietro: il link rotto non produce una schermata bianca. Il server statico
(`scripts/serve-web.mjs`) fa già fallback su `index.html`, quindi le rotte funzionano
anche in locale.

---

## Schermate

- **FilmsTab** (Home): la città è il primo dato (decisione A7). Senza città la schermata
  mostra un invito esplicito («Scegli la città», con la nota che la posizione resta sul
  telefono) e **non chiede spettacoli**; la chip della città è sempre visibile e apre
  `CityPickerSheet`. Con la città scelta, **2 richieste**: `GET /dataset` (banner di
  freschezza) e `GET /showings?date=X&city=Y` — oppure `region=`, quando si guarda tutta
  la regione. Il catalogo dei cinema arriva una volta sola da `CityContext`
  (`GET /cinema` paginato) e serve al filtro, al picker e alla mappa. Gli spettacoli
  arrivano già denormalizzati con
  film e cinema annidati: ne nasce una card per film, con `cinemaSlugs` per il filtro e
  `cinemaNames` per l'hero (`SwipeableHero` lo legge: se resta vuoto i nomi dei cinema
  spariscono senza errori visibili). Così ogni giorno mostra esattamente ciò che è in
  cartellone, tutte le sale dell'ambito in una sola chiamata. In cima un header compatto con il
  logo 132×40 e `marginTop` 32 px su nativo / 12 px sul web; poi il carosello con i primi
  film, alto `Math.min(height * 0.38, 420)` (a 390×844 circa 321 px), la
  `DateBar` (7 giorni) e la `MovieGrid`. Il filtro per cinema è un `CinemaFilterSheet`
  (bottom sheet) che elenca solo le sale dell'ambito e c'è il pull-to-refresh. **Con un cinema selezionato** ogni card della griglia mostra la
  forma che quella sala pubblica (campo `display_title` dell'API, es. «SHREK - 25MO
  ANNIVERSARIO») e la griglia si ordina per il titolo mostrato; **senza filtro** e
  nell'hero resta il titolo canonico del film. La card legge
  `movie.displayTitle || movie.title`, quindi un `display_title` assente o `null`
  ricade sul canonico senza rompere nulla. Nel filtro una sala senza spettacoli nella data scelta **resta
  elencata**, in grigio con `(nessun orario)`, e resta selezionabile: una sala muta non
  deve sparire né sembrare rotta. Il `CinemaFilterSheet` occupa l'85% dell'altezza
  (`maxWidth` 560 px su web), in cima ha un campo di ricerca su nome + città senza
  accenti, poi la riga fissa «Tutti i cinema» e le sale dell'ambito scelto in ordine
  alfabetico, con badge da 36 px, città come sottotitolo e `(nessun orario)` per le sale mute; le righe
  sono alte 48 px e la selezione chiude il pannello senza ricaricare i dati già scaricati.
  Sotto l'header compare il banner `StaleDataBanner` quando il backend dice che i
  dati non sono aggiornati (`GET /dataset`, campo `is_stale`): **non bloccante** —
  la programmazione resta leggibile, l'avviso la accompagna — e con il bottone
  «Riprova» che rifà il caricamento. Se `/dataset` non risponde la home funziona
  lo stesso: niente banner e `console.warn` con il motivo (mai errori ingoiati).
  La soglia di freschezza **non** è duplicata nell'app: arriva già calcolata dal
  backend insieme a `latest_scraped_at`, mostrato in ora locale con
  `formatDateTime()` (`utils/dates.js`).
- **SearchTab** (Cerca): ricerca per titolo con **debounce 300 ms** e annullamento
  delle risposte obsolete (`requestId`): se digiti in fretta conta solo l'ultima query.
  **2 richieste** per query utile — `GET /film/search?q=` e
  `GET /showings?date_from&date_to` sulla finestra `getNext7Days()` — poi match per
  `film.id` per riempire `cinemaNames`; un film senza orari nella finestra resta senza
  cinema. La schermata **non cambia** col titolo per sala: il backend cerca anche nelle
  forme delle sale, ma l'interfaccia resta quella di sempre (titolo canonico). La ricerca
  resta sul catalogo nazionale: non è filtrata dalla città, ma il dettaglio che si apre
  mostra solo le sale dell'ambito scelto (limite dichiarato).
- **LocationTab** (Località): mappa ed elenco delle sale dell'ambito scelto, non più il catalogo
  intero. La chip del contesto è sempre visibile e apre `CityPickerSheet`; con una città attiva
  c'è anche «Tutta la regione», che allarga l'ambito alla regione e ricentra la mappa (zoom 11
  sulla città, 8 sulla regione). La mappa OpenFreeMap mostra i marker da 36 px con logo o
  iniziali quando le sale sono poche; sopra le 60 passa a un GeoJSON con **clustering nativo di
  MapLibre** (un solo layer canvas, mai centinaia di nodi DOM) e il click su un punto apre lo
  stesso popup di sempre. Un deep link `/cinema/:slug` evidenzia la sala e mostra «Cinema dal
  link». **I preferiti sono cinema** (non film): la stella su ogni riga scrive in
  `@cineposto_favorite_cinemas` (niente rete, niente account) e «Solo preferiti» filtra insieme
  mappa ed elenco; quando non ci sono preferiti la schermata lo dice. L'elenco ha badge da 40 px e indirizzi; il tap apre il cinema in Google Maps **alla scheda del
  luogo salvato** (nome, foto, recensioni, orari): unica fonte dell'URL è
  `cinemaMapsUrl()` in `utils/mapsUrl.js`, che usa `maps_place_url` dell'API e
  quando manca cade indietro alla ricerca a coordinate (pin senza scheda).
  Anche il **popup della mappa è interamente cliccabile**: il rettangolo bianco
  è un `<a>` DOM puro (`href` via `setAttribute`, testi in `textContent`) con la
  stessa URL dell'elenco, padding 10 px e offset 20 px dal marker. Comportamento doppio per i due ambienti: dentro la
  WebView nativa il click manda un messaggio `openMaps` al contenitore
  (`onMessage` di `CinemaMap.js`, che valida la URL e chiama `Linking`, che passa
  per l'app Maps del sistema); dentro l'iframe web il browser segue
  l'`href target="_blank"` e apre una nuova scheda.
  **I dati dei cinema arrivano dall'API** (`getCinemas()` paginato, dal catalogo condiviso di
  `CityContext`): slug, nome, indirizzo, coordinate e place URL non sono costanti dell'app. In
  `constants/cinemas.js` restano colore e logo (presentazione) più la
  riesportazione di `cinemaMapsUrl` per `mapHtml.js`.
- **MovieDetailScreen** (dettaglio): **1 richiesta** — `GET /film/{id}`, che porta già
  `showings[]` con il `cinema` annidato e **senza** `film` (il film è il padre della
  risposta). Gli orari sono **filtrati al contesto città/regione**: non si mostrano sale a
  800 km, e quando il film non è programmato nell'ambito la schermata lo dice invece di
  restare vuota. La città o la regione del contesto resta sempre in chiaro: sotto «Orari
  per data» una riga «Orari a <città>» con icona posizione è visibile anche quando la data
  scelta non ha spettacoli (decisione A7). Senza città (link aperto da un dispositivo nuovo)
  si mostrano tutti gli orari della finestra. Gli orari vengono riportati alla finestra `getNext7Days()`, perché il
  backend li restituisce da oggi in poi anche oltre i 7 giorni: senza il filtro una
  data fuori finestra risulterebbe selezionata senza tab attivo.
  Poster, durata, regista, generi, trama con "leggi di più", link al trailer (ricerca
  YouTube) e **orari raggruppati per cinema** nella data scelta. Si apre sulla data da
  cui arrivi (passata dalla Home) e, se quel film in quella data non ha orari, salta
  alla prima data utile. **Ogni gruppo cinema** mostra come sottotitolo la forma
  pubblicata dalla sala (`display_title` del primo spettacolo non vuoto del gruppo),
  **solo se diversa** dal titolo canonico; la testa del dettaglio resta canonica.
  Sotto il titolo il bottone **Condividi** produce il testo con titolo e URL assoluto
  (`https://cineposto.fly.dev/film/{id}`): foglio di condivisione di sistema su telefono,
  Web Share sul browser e, se il browser non ce l'ha, copia negli appunti con il messaggio
  «Link copiato negli appunti.» — nessuna terza parte nuova.
  Ogni gruppo cinema ha **«Aggiungi al calendario»**: costruisce un `.ics` (evento sul primo
  orario del gruppo, `DTSTART`/`DTEND`, titolo e sala, escape RFC 5545, righe piegate a 75
  caratteri, ora locale «floating» perché il cinema è in Italia), lo scarica sul web e apre
  il foglio di condivisione su telefono. Sotto compare l'esito («Film · Sala · oggi ore
  21:00»); un errore diventa un messaggio comprensibile, non uno stack trace. Il file è
  stato verificato per contenuto e con download reale in Playwright; **non** è stato provato
  il foglio di condivisione su un telefono fisico (limite dichiarato).
  La trama è collassata a `SYNOPSIS_COLLAPSED_LINES` righe (`numberOfLines`) e il
  bottone "Leggi di più" / "Mostra meno" compare **solo se il testo sfora davvero**:
  un testo invisibile senza clamp misura con `onLayout` l'altezza naturale e la
  confronta con `SYNOPSIS_COLLAPSED_HEIGHT` (righe × line height, tolleranza
  sub-pixel per il web). Niente soglia in caratteri: a schermo largo 700 caratteri
  stanno in 3 righe, a schermo stretto no — conta il layout, non la lunghezza.
- **LegalScreen** (privacy, termini, note): una sola schermata per le tre pagine legali, scelta
  dal parametro `section` della rotta (`privacy` è il ripiego). Titolo, versione e data in vigore
  arrivano da `constants/legal.js`; le sezioni sono rese come titoli e paragrafi. In fondo il
  blocco contatto: mostra `EMAIL_CONTATTO` e apre `mailto:` quando è un indirizzo vero, altrimenti
  resta testo con la nota che sarà pubblicato appena disponibile. Oggi il contatto è
  `cineposto@protonmail.com`. Il bottone indietro riporta alla schermata precedente. La privacy,
  versione 1.2 in vigore dal 10 dicembre 2026, dichiara anche la posizione letta sul dispositivo
  e mai inviata, la città e i preferiti in memoria locale, il solo nome di città o regione
  inviato all'API e che oggi **non** c'è alcuna misura di analisi attiva, nessun cookie e nessun
  fornitore; le note legali mostrano la stessa `PRIVACY_VERSION`. La copia d'archivio degli
  stessi testi vive in `docs/legal/`.

## Componenti chiave

- **SwipeableHero**: carosello a **scorrimento manuale** (niente auto-scroll) con
  indicatore a pallini. Ogni slide ha una **locandina piccola e nitida** più lo
  stesso poster **sfocato** come sfondo (i poster dei cinema sono a bassa risoluzione:
  a schermo pieno e nitidi risulterebbero sgranati).
- **PosterImage**: se un poster è panoramico (16:9) invece che verticale (2:3), lo
  mostra intero sopra una versione sfocata e scurita di sé stesso, senza deformarlo.
- **CityContext**: un solo posto per la città corrente. Espone scope
  (`{ city, region }`), catalogo cinema, città raggruppabili, `locate()` e i setter;
  salva in `@cineposto_city` e non richiede la posizione più di una volta
  (`@cineposto_location_asked`). Il tentativo di posizione è chiuso in
  `withTimeout(10 s)`: un prompt ignorato non lascia l'app su uno spinner. Una scelta
  manuale fatta mentre la posizione è ancora in corso vince: il risultato della posizione
  non la sovrascrive.
- **CityPickerSheet**: sheet di scelta città — «Usa la mia posizione», ricerca senza
  accenti su città e regione, gruppi per regione con «Tutta la regione» e città con il
  numero di sale. Sul web è largo al massimo 560 px. Un permesso negato mostra il
  messaggio e la via d'uscita (l'elenco).
- **CinemaMap**: usa `react-native-webview` sul telefono e un `<iframe>` sul web (Metro
  carica `CinemaMap.web.js` da solo). L'HTML della mappa è condiviso (`mapHtml.js`), che
  riceve centro e zoom del contesto e sceglie marker DOM o clustering.
- **CinemaBadge**: icona di una sala — logo se presente, altrimenti le iniziali nel colore
  della sala. La prop `size` fissa i pixel: 28 nel dettaglio, 36 nel filtro, 40 nella lista
  Località.
- **CinemaFilterSheet**: bottom sheet del filtro cinema — alto l'85% (`maxWidth` 560 px su
  web), campo di ricerca su nome e città senza accenti, riga fissa «Tutti i cinema» e le
  sale dell'ambito scelto in ordine alfabetico con badge, città e `(nessun orario)` per le
  sale mute. La selezione chiude il pannello e il filtro agisce sui dati già scaricati,
  senza reload.
- **AppFooter**: footer in fondo allo scroll della home, uguale su web e mobile. Porta privacy,
  termini e note legali (`onOpenLegal` passa la chiave della sezione) e mostra il contatto, come
  link `mailto:` solo se è un indirizzo reale. Tre link con area di tocco da 44 px e andata a
  capo invece di overflow su schermi stretti.

## Loghi delle sale

I marchi sono **presentazione locale**, non un campo dell'API: l'anagrafica dei cinema
(`getCinemas()`) porta slug, nome, indirizzo e coordinate, mentre `CINEMA_PRESENTATION` e
`CINEMA_LOGOS` in `app/src/constants/cinemas.js` associano a ogni slug colore, logo e
iniziali di ripiego. Ogni file serve un marchio, condiviso da più sale quando è lo stesso
circuito: Cinegatti per tre sale (Méliès, Sant'Angelo, Carpine) e Clarici per due
(Politeama e Supercinema). Le 8 sale storiche usano gli asset già in `assets/`; le altre
15 sono coperte dai 12 PNG in `assets/loghi/`. In totale **26 sale: 23 con logo, 3 a
iniziali** (Monicelli e Don Bosco senza marchio ufficiale; Astra San Giustino scartato
perché il marchio è bianco su trasparente, invisibile sulla tela bianca).

I file sono PNG RGB 256×256, ciascuno ≤80 KB, con margine attorno al marchio; il marker
della mappa resta **36 px** e li mostra con `object-fit: cover`. Sopra le 60 sale la mappa
passa però ai punti clusterizzati (GeoJSON), quindi i loghi restano visibili nei badge di
elenco, filtro e dettaglio e sulla mappa quando le sale dell'ambito sono poche. Nessun hotlink a runtime:
i PNG sono committati e importati da Metro, così l'app non contatta i siti delle sale. I
due marchi disponibili solo in SVG (Sala Pegasus, Politeama Lucioli) sono stati
rasterizzati una volta in locale con il Chromium di Playwright. Il `NOTICE` resta
invariato: i marchi sono dei rispettivi titolari, uso non commerciale.

| slug | file | URL sorgente | data | esito |
|---|---|---|---|---|
| `multisala-politeama-clarici` | `clarici.png` | https://www.cinemaclarici.it/apple-touch-icon.png | 2026-12-05 | TENUTO |
| `multisala-supercinema-clarici` | `clarici.png` | https://www.cinemaclarici.it/apple-touch-icon.png | 2026-12-05 | TENUTO |
| `cinema-astra-gubbio` | `astra-gubbio.png` | https://www.cinemaastra.com/wp-content/uploads/2024/03/cropped-Logo-nero-png-192x192.png | 2026-12-05 | TENUTO |
| `cinema-caporali` | `caporali.png` | https://nuovocinemacaporali.it/wp-content/uploads/2025/12/cropped-favicon_c-192x192.png | 2026-12-05 | TENUTO |
| `cinema-melies` | `cinegatti.png` | https://www.cinegatti.it/wp-content/uploads/2026/09/cropped-favicon-192x192.png | 2026-12-05 | TENUTO |
| `sant-angelo-cinematografo` | `cinegatti.png` | https://www.cinegatti.it/wp-content/uploads/2026/09/cropped-favicon-192x192.png | 2026-12-05 | TENUTO |
| `nuovo-cinema-carpine` | `cinegatti.png` | https://www.cinegatti.it/wp-content/uploads/2026/09/cropped-favicon-192x192.png | 2026-12-05 | TENUTO |
| `cinema-esperia` | `esperia.png` | https://www.cinemaesperiabastia.it/wp-content/themes/esperia/css-pix/esperialogo.png | 2026-12-05 | TENUTO |
| `cinema-nido-dell-aquila` | `nido-dell-aquila.png` | https://www.cinemanidodellaquila.it/wp-content/uploads/2018/12/cropped-favicon-1-192x192.png | 2026-12-05 | TENUTO (wordmark crema invisibile su bianco: usata l'icona quadrata ufficiale) |
| `cinema-sala-frau` | `sala-frau.png` | https://cinemasalafrau.it/wp-content/uploads/2022/02/logo-sala-frau.png | 2026-12-05 | TENUTO |
| `cinema-sala-pegasus` | `sala-pegasus.png` | https://cinemasalapegasus.it/wp-content/uploads/2020/06/icona.svg | 2026-12-05 | TENUTO (SVG rasterizzato una volta con Chromium) |
| `politeama-lucioli` | `politeama-lucioli.png` | https://www.cinemapoliteamaterni.it/img/cinema%20politeama%20terni%20-%20favicon.svg | 2026-12-05 | TENUTO (SVG rasterizzato, monogramma) |
| `multisala-corso` | `cinetuscia.png` | https://www.cinetusciavillage.it/sites/all/themes/CTV/images/hlogo.png | 2026-12-05 | TENUTO |
| `cinema-ed-lewis` | `montonein.png` | https://montonein.it/wp-content/uploads/2025/07/logo-montonein-colori.png | 2026-12-05 | TENUTO |
| `cinema-ridotto-assisi` | `16noni.png` | https://www.16noniassisi.it/wp-content/themes/16noni/assets/images/apple-touch-icon.png | 2026-12-05 | TENUTO |
| `cinema-teatro-astra-san-giustino` | — | https://www.astrazioni.net/sites/default/files/g608_0.png | 2026-12-05 | SCARTATO (marchio bianco su trasparente, invisibile su tela bianca) |
| `cinema-monicelli` | — | — | 2026-12-05 | ASSENTE |
| `cinema-don-bosco` | — | — | 2026-12-05 | ASSENTE |

---

## Client API (`src/api/api.js`)

Chiama il backend via `fetch`; l'indirizzo base è in `constants/config.js`.

| Funzione | Endpoint backend |
|---|---|
| `getFilmsToday()` | `GET /film/oggi` |
| `searchFilms(q)` | `GET /film/search?q=` |
| `getFilmById(id)` | `GET /film/{id}` |
| `getCinemas(filters)` | `GET /cinema` (+ `offset`: tutte le pagine, vedi sotto) |
| `getCinemaBySlug(slug)` | `GET /cinema/{slug}` |
| `getCinemaShowings(slug, from, to)` | `GET /cinema/{slug}/showings?date_from=&date_to=` |
| `getShowingsToday()` | `GET /showings` |
| `getShowings(filters)` | `GET /showings?date=YYYY-MM-DD&city=` oppure `&region=`, o un range `date_from`/`date_to` (tutte le pagine: vedi sotto) |
| `getDatasetInfo()` | `GET /dataset` |

`getShowings` **e `getCinemas`** non si fermano alla prima pagina: il backend tronca le liste
(`limit` di default 500 spettacoli e 200 cinema) e con 400 sale una sola pagina perderebbe dati
in silenzio. Un helper interno legge `X-Total-Count` e richiede con `offset` finché non ha tutte
le righe (tetto di sicurezza 20 pagine). Se l'header manca, o non è un numero, resta la prima
pagina: il comportamento non peggiora su un backend vecchio.

**Nessuna richiesta porta coordinate.** Il contesto viaggia solo come `city` o `region`
(`scopeFilters()` in `utils/cities.js`); la posizione si legge con `expo-location`, viene
convertita in città da `nearestCity()` e non viene salvata né inviata. `api.test.js` esegue
tutte le funzioni del client e verifica che nessun URL contenga `lat`/`lon`, `latitude` o
decimali da coordinate; Playwright fa lo stesso sulle richieste reali della pagina.

Usate dalle schermate: `getDatasetInfo` e `getShowings({ date, city|region })` per la Home (il
catalogo arriva da `CityContext`); `searchFilms` e `getShowings({ date_from, date_to })` per la
Cerca; `getFilmById` per il dettaglio (che così non chiama nessun endpoint di spettacoli). Restano
esposte ma non chiamate dalle schermate `getFilmsToday`, `getCinemaBySlug`, `getShowingsToday` e
`getCinemaShowings`. I preferiti sono **cinema**, slug in `@cineposto_favorite_cinemas`
(`getFavoriteCinemas`, `addFavoriteCinema`, `removeFavoriteCinema`,
`toggleFavoriteCinema`): locali, senza rete e senza account. Restano in `api.js` anche i
vecchi preferiti film (`addFavorite`, `getFavorites`, …), non usati dalle schermate.

> **Forma dei dati**: gli spettacoli di `GET /showings` (`ShowingDetail`) hanno il film e il
> cinema **annidati** → si leggono `s.film.id` e `s.cinema.slug` (non campi piatti). In
> `GET /film/{id}` ogni spettacolo (`ShowingWithCinema`) ha il `cinema` annidato ma **non** il
> `film`: il padre della risposta è già il film.

### Indirizzo del backend — `config.js`

```js
export const API_BASE =
  process.env.EXPO_PUBLIC_API_BASE || 'http://localhost:8000/api/v1';
```

Si sovrascrive a runtime con la variabile d'ambiente **`EXPO_PUBLIC_API_BASE`**, che
Expo inserisce nel bundle all'avvio. `localhost` va bene su web e simulatore iOS; su un
**telefono reale** (Expo Go) serve l'**IP di rete locale** del computer che esegue il backend.

---

## Web installabile, SEO e misura

Il web è un export Expo client-rendered servito da FastAPI sul deploy Fly. Non c'è un prerender:
i meta si iniettano a runtime.

- **Head iniettato dal backend**: `spa_fallback` (`backend/app/main.py`) serve `/`, `/film/{id}` e
  `/cinema/{slug}` come HTML con `<title>`, description, canonical, Open Graph, Twitter, JSON-LD,
  manifest, `theme-color`, tag iOS e registrazione del service worker. Il `<title>` generico
  dell'export viene sostituito, non duplicato; i file e `/_expo/*` restano identici. La pagina
  risponde con ETag debole e `Cache-Control: public, max-age=60`.
- **Limite dichiarato**: il testo dei film non è nel DOM iniziale (lo carica la SPA). Google esegue
  il JavaScript, ma una copertura SEO piena richiederebbe SSR, che non si fa.
- **PWA**: manifest (`/manifest.json`), icone 192 e 512, `og.png` 1200×630, pagina
  `/offline.html` e service worker (`/sw.js`). Il service worker è network-first per l'HTML —
  `cache: no-cache`, mai HTML in cache — e mostra «Sei offline» con un bottone «Riprova» quando la
  rete manca; gli asset `/_expo/*` sono cache-first (hash nel nome), il resto è network-first con
  cache solo non-HTML. `CACHE_VERSION` si cambia quando cambia la strategia.
- **Misura**: quattro eventi (`film_open`, `buy_click`, `share`, `city_change`) con allowlist
  `filmId`/`cinemaSlug`/`city`/`region` e nessun identificatore personale. Il sink
  `globalThis.cinepostoAnalytics` lo installa solo il fornitore: senza `ANALYTICS_SRC` non esiste
  e gli eventi restano sul dispositivo. Nessun cookie, nessuno storage e nessuna fetch.
- **Privacy 1.2**: dichiara che oggi non c'è alcuna misura attiva e nessun cookie; il fornitore
  sarà indicato prima dell'attivazione. Le note legali seguono la stessa versione.

Gli asset PWA vivono in `deploy/web`, non nell'export: le immagini di produzione li copiano
(`deploy/fly.Dockerfile` in `/app/static`, `deploy/web.Dockerfile` in `/srv`). Dettaglio in
[deploy.md](../deploy.md).

---

## Come si avvia (backend + app)

L'app da sola non basta: serve il backend acceso con dati seedati.

### 1. Backend

```bash
cd backend
python3.12 -m venv venv && source venv/bin/activate   # Python 3.12 OBBLIGATORIO
pip install -r requirements.txt
python -m app.seed_from_json                          # popola cineposto.db dai JSON scraper
uvicorn app.main:app --host 0.0.0.0 --port 8000       # 0.0.0.0 = raggiungibile dal telefono
```

### 2. App

```bash
cd app
npm install
# IP LAN del Mac (macOS): ipconfig getifaddr en0
EXPO_PUBLIC_API_BASE="http://<IP-LAN>:8000/api/v1" npx expo start
```

- **Web** → apri `http://localhost:8081` (o premi `w`).
- **Telefono** → apri **Expo Go** e scansiona il QR (telefono e Mac sulla **stessa Wi-Fi**;
  se macOS chiede di consentire connessioni in entrata, accetta).

### Build web statica

```bash
npx expo export --platform web    # output in dist/
```

I file PWA — manifest, icone, `og.png`, `offline.html`, `sw.js` — **non** nascono dall'export:
vivono in `deploy/web` e le immagini di produzione li copiano accanto all'export
(`deploy/fly.Dockerfile`, `deploy/web.Dockerfile`). In locale `scripts/serve-web.mjs` li
sovrappone all'export per Playwright e `make check-app-web`, così i test vedono gli stessi file
della produzione.

### Verifica dell'app web

```bash
make up && make seed        # backend con dati
make check-app-web          # build + server statico su http://localhost:3000
```

`scripts/check-app-web.sh` costruisce l'export e lo serve, stampando la checklist
di accettazione (home, filtro cinema, mappa, dettaglio). È il modo ripetibile di
controllare l'app dopo un upgrade di SDK o una modifica alle schermate.

### Test automatici dell'app

Due comandi coprono i regressi dell'app.

```bash
cd app
npm test                          # Jest + React Native Testing Library: 248 test, 37 suite
npx expo export --platform web    # export necessario prima degli E2E
npx playwright test               # smoke sull'export web: 58 test (29 per project; 2 skip totali)
```

`npm test` copre contesto città (lettura da storage, permesso negato, città più vicina,
timeout, scelta manuale durante la posizione), elenco città e ricerca senza accenti,
`CityPickerSheet`, `CinemaFilterSheet`, `CinemaBadge`, griglia, HTML della mappa (marker e
clustering), client API (paginazione, preferiti cinema, nessuna coordinata negli URL),
condivisione, `.ics` (escape, piegatura, cavallo di mezzanotte), Località con preferiti e
filtro, dettaglio film con la città del contesto, contenuti e schermata legali, eventi di misura
(allowlist e sink inerte).
`npx playwright test` apre l'export statico a 390×844 (project `mobile`) e 1280×800 (project
`desktop`); dei 58 test complessivi 56 girano e 2 sono saltati: il controllo della piega nel
project `desktop` (la piega interessa solo il telefono) e il controllo del focus da tastiera nel
project `mobile` (il focus si prova da desktop). Copre primo avvio con l'invito alla città,
persistenza al riavvio, filtro cinema nell'ambito, cambio città che azzera il filtro, nessuna coordinata nelle richieste API,
Località per città e per regione, preferiti con stella/filtro/riavvio, clustering con 80 sale,
deep link a film/cinema/giorno, link rotto con messaggio, condivisione (Web Share registrata),
download di un `.ics` di oggi letto dal disco e home ricaricata con rete assente che mostra
«Sei offline» invece di una pagina bianca. Le fixture
committate (`app/e2e/fixtures/api.json`) intercettano `/api/v1/**`, quindi **il backend
non serve** per gli E2E; il primo avvio richiede `npx playwright install chromium`.
Limite dichiarato: **nessun telefono fisico** — Playwright copre solo il web, quindi il foglio
di condivisione nativo del `.ics` non è provato su hardware.

---

## Note tecniche (dietro le scelte)

- **Sfocatura poster**: `blurRadius` (prop React Native) funziona su iOS/Android ma
  **non** su `react-native-web`; sul web la sfocatura è fatta con la CSS `filter: blur()`.
- **Mappa**: le tile vettoriali arrivano da OpenFreeMap e MapLibre da unpkg → **la mappa richiede
  internet** (non è offline). Alla demo serve connessione.
- **Date in ora locale**: `utils/dates.js` evita `toISOString()` (UTC), che tra
  mezzanotte e le 2 avrebbe restituito la data di ieri.

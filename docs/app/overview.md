# App — React Native + Expo

> Verificato su `feat/backend-nazionale` (`a9a0425`) il `2026-12-10`: il client pagina `getShowings` leggendo
> `X-Total-Count` (tetto 20 pagine, header assente = prima pagina); 26 sale, di cui 23 con logo e
> 3 a iniziali; filtro cinema a bottom sheet, hero al 38% (tetto 420 px), marker della mappa da
> 36 px con `object-fit: cover`; pagine legali (privacy, termini, note) raggiungibili dal footer
> della home; 75 test app (Jest + React Native Testing Library) e 14 smoke Playwright (13 eseguiti
> + 1 skip previsto). La storia del file sta in `docs/stato-e-diario.md`.

App mobile/web di CinePosto: mostra i film in programmazione nei cinema dell'Umbria,
con orari per data e cinema, ricerca, dettaglio film e mappa. Consuma il backend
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
| Storage locale | `@react-native-async-storage/async-storage` (preferiti) |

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
    ├── api/api.js         ← client HTTP verso il backend + preferiti locali
    ├── constants/
    │   ├── config.js      ← API_BASE (configurabile via env)
    │   ├── colors.js      ← palette tema scuro
    │   ├── cinemas.js     ← registro `CINEMA_PRESENTATION`/`CINEMA_LOGOS`: colore, logo, iniziali
    │   └── legal.js       ← testi legali come dati: privacy, termini, note, versione e contatto
    ├── utils/
    │   ├── dates.js       ← date in ora locale (YYYY-MM-DD), prossimi 7 giorni, data+ora locale
    │   └── mapsUrl.js     ← URL di Google Maps di un cinema (place URL o fallback a coordinate)
    ├── components/
    │   ├── SwipeableHero.js   ← carosello "hero" della Home
    │   ├── MovieGrid.js       ← griglia locandine adattiva
    │   ├── DateBar.js         ← barra date (oggi + 6 giorni)
    │   ├── StaleDataBanner.js ← avviso "programmazione non aggiornata" (non bloccante)
    │   ├── PosterImage.js     ← poster con gestione immagini panoramiche
    │   ├── SplashScreen.js    ← animazione logo all'avvio
    │   ├── CinemaMap.js       ← mappa nativa (WebView)
    │   ├── CinemaMap.web.js   ← mappa web (iframe) — Metro sceglie in automatico
    │   ├── mapHtml.js         ← HTML della mappa condiviso dalle due mappe
    │   └── AppFooter.js       ← footer con i link alle pagine legali
    └── screens/
        ├── FilmsTab.js        ← Home "Films"
        ├── SearchTab.js       ← "Cerca"
        ├── LocationTab.js     ← "Località" (mappa)
        ├── MovieDetailScreen.js ← dettaglio film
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
  └─ NavigationContainer
       └─ Bottom Tabs
            ├─ Films   → Stack(FilmsHome, MovieDetail, Legal)
            ├─ Cerca   → Stack(SearchHome, MovieDetail)
            └─ Località → LocationTab
```

---

## Schermate

- **FilmsTab** (Home): **3 richieste** in parallelo — `GET /dataset` (banner di
  freschezza), `GET /cinema` (filtro cinema, tutte le sale) e `GET /showings?date=X`
  (cartellone della data selezionata). Gli spettacoli arrivano già denormalizzati con
  film e cinema annidati: ne nasce una card per film, con `cinemaSlugs` per il filtro e
  `cinemaNames` per l'hero (`SwipeableHero` lo legge: se resta vuoto i nomi dei cinema
  spariscono senza errori visibili). Così ogni giorno mostra esattamente ciò che è in
  cartellone, tutti i cinema in una sola chiamata. In cima un header compatto con il
  logo 132×40 e `marginTop` 32 px su nativo / 12 px sul web; poi il carosello con i primi
  film, alto `Math.min(height * 0.38, 420)` (a 390×844 circa 321 px), la
  `DateBar` (7 giorni) e la `MovieGrid`. Il filtro per cinema è un `CinemaFilterSheet`
  (bottom sheet) e c'è il pull-to-refresh. **Con un cinema selezionato** ogni card della griglia mostra la
  forma che quella sala pubblica (campo `display_title` dell'API, es. «SHREK - 25MO
  ANNIVERSARIO») e la griglia si ordina per il titolo mostrato; **senza filtro** e
  nell'hero resta il titolo canonico del film. La card legge
  `movie.displayTitle || movie.title`, quindi un `display_title` assente o `null`
  ricade sul canonico senza rompere nulla. Nel filtro una sala senza spettacoli nella data scelta **resta
  elencata**, in grigio con `(nessun orario)`, e resta selezionabile: una sala muta non
  deve sparire né sembrare rotta. Il `CinemaFilterSheet` occupa l'85% dell'altezza
  (`maxWidth` 560 px su web), in cima ha un campo di ricerca su nome + città senza
  accenti, poi la riga fissa «Tutti i cinema» e le 26 sale in ordine alfabetico, con
  badge da 36 px, città come sottotitolo e `(nessun orario)` per le sale mute; le righe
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
  forme delle sale, ma l'interfaccia resta quella di sempre (titolo canonico).
- **LocationTab** (Località): mappa OpenFreeMap con i cinema (marker da 36 px con logo o
  iniziali) e l'elenco con badge da 40 px e indirizzi; il tap apre il cinema in Google Maps **alla scheda del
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
  **I dati dei cinema arrivano dall'API** (`getCinemas()`, oggi 26 sale): slug, nome,
  indirizzo, coordinate e place URL non sono costanti dell'app. In
  `constants/cinemas.js` restano colore e logo (presentazione) più la
  riesportazione di `cinemaMapsUrl` per `mapHtml.js`.
- **MovieDetailScreen** (dettaglio): **1 richiesta** — `GET /film/{id}`, che porta già
  `showings[]` con il `cinema` annidato e **senza** `film` (il film è il padre della
  risposta). Gli orari vengono riportati alla finestra `getNext7Days()`, perché il
  backend li restituisce da oggi in poi anche oltre i 7 giorni: senza il filtro una
  data fuori finestra risulterebbe selezionata senza tab attivo.
  Poster, durata, regista, generi, trama con "leggi di più", link al trailer (ricerca
  YouTube) e **orari raggruppati per cinema** nella data scelta. Si apre sulla data da
  cui arrivi (passata dalla Home) e, se quel film in quella data non ha orari, salta
  alla prima data utile. **Ogni gruppo cinema** mostra come sottotitolo la forma
  pubblicata dalla sala (`display_title` del primo spettacolo non vuoto del gruppo),
  **solo se diversa** dal titolo canonico; la testa del dettaglio resta canonica.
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
  `cineposto@protonmail.com`. Il bottone indietro riporta alla schermata precedente. La copia d'archivio
  degli stessi testi vive in `docs/legal/`.

## Componenti chiave

- **SwipeableHero**: carosello a **scorrimento manuale** (niente auto-scroll) con
  indicatore a pallini. Ogni slide ha una **locandina piccola e nitida** più lo
  stesso poster **sfocato** come sfondo (i poster dei cinema sono a bassa risoluzione:
  a schermo pieno e nitidi risulterebbero sgranati).
- **PosterImage**: se un poster è panoramico (16:9) invece che verticale (2:3), lo
  mostra intero sopra una versione sfocata e scurita di sé stesso, senza deformarlo.
- **CinemaMap**: usa `react-native-webview` sul telefono e un `<iframe>` sul web (Metro
  carica `CinemaMap.web.js` da solo). L'HTML della mappa è condiviso (`mapHtml.js`).
- **CinemaBadge**: icona di una sala — logo se presente, altrimenti le iniziali nel colore
  della sala. La prop `size` fissa i pixel: 28 nel dettaglio, 36 nel filtro, 40 nella lista
  Località.
- **CinemaFilterSheet**: bottom sheet del filtro cinema — alto l'85% (`maxWidth` 560 px su
  web), campo di ricerca su nome e città senza accenti, riga fissa «Tutti i cinema» e le 26
  sale in ordine alfabetico con badge, città e `(nessun orario)` per le sale mute. La
  selezione chiude il pannello e il filtro agisce sui dati già scaricati, senza reload.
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
della mappa resta **36 px** e li mostra con `object-fit: cover`. Nessun hotlink a runtime:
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
| `getCinemas()` | `GET /cinema` |
| `getCinemaBySlug(slug)` | `GET /cinema/{slug}` |
| `getCinemaShowings(slug, from, to)` | `GET /cinema/{slug}/showings?date_from=&date_to=` |
| `getShowingsToday()` | `GET /showings` |
| `getShowings(filters)` | `GET /showings?date=YYYY-MM-DD` oppure `GET /showings?date_from=&date_to=` (tutte le pagine: vedi sotto) |
| `getDatasetInfo()` | `GET /dataset` |

`getShowings` non si ferma alla prima pagina: il backend tronca le liste (`limit` di default 500) e
la settimana ne misura più di mille, quindi un helper interno legge `X-Total-Count` e richiede con
`offset` finché non ha tutte le righe (tetto di sicurezza 20 pagine). Se l'header manca, o non è un
numero, resta la prima pagina: il comportamento non peggiora su un backend vecchio. Lo stesso helper
non è applicato a `getCinemas` (default 200): con 30 sale non morde, ed è un residuo dichiarato.

Usate dalle schermate: `getDatasetInfo`, `getCinemas` e `getShowings({ date })` per la Home;
`searchFilms` e `getShowings({ date_from, date_to })` per la Cerca; `getFilmById` per il dettaglio
(che così non chiama nessun endpoint di spettacoli). Restano esposte ma non chiamate dalle schermate
`getFilmsToday`, `getCinemaBySlug`, `getShowingsToday` e `getCinemaShowings`.
I preferiti (`addFavorite`, `getFavorites`, …) sono **locali**, salvati
in AsyncStorage.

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
npm test                          # Jest + React Native Testing Library: 71 test
npx expo export --platform web    # export necessario prima degli E2E
npx playwright test               # smoke sull'export web: 14 test (7 per project; 1 skip totale)
```

`npm test` esegue i test di componente (griglia, ricerca senza accenti, `CinemaBadge`,
`CinemaFilterSheet`, HTML della mappa, registro dei loghi) più i contenuti legali e la schermata
legale.
`npx playwright test` apre l'export statico a 390×844 (project `mobile`) e 1280×800 (project
`desktop`); dei 14 test complessivi 13 girano e 1 è saltato, il controllo della piega nel project `desktop`
(la piega interessa solo il telefono). Le fixture
committate (`app/e2e/fixtures/api.json`) intercettano `/api/v1/**`, quindi **il backend
non serve** per gli E2E; il primo avvio richiede `npx playwright install chromium`.
Limite dichiarato: **nessun telefono fisico** — Playwright copre solo il web.

---

## Note tecniche (dietro le scelte)

- **Sfocatura poster**: `blurRadius` (prop React Native) funziona su iOS/Android ma
  **non** su `react-native-web`; sul web la sfocatura è fatta con la CSS `filter: blur()`.
- **Mappa**: le tile vettoriali arrivano da OpenFreeMap e MapLibre da unpkg → **la mappa richiede
  internet** (non è offline). Alla demo serve connessione.
- **Date in ora locale**: `utils/dates.js` evita `toISOString()` (UTC), che tra
  mezzanotte e le 2 avrebbe restituito la data di ieri.

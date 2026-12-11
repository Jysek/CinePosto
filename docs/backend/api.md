# CinePosto — Contratto API (v1)

> Verificato su `main` (`6b1648a`) il `2026-12-10`: rotte web di sistema per SEO e PWA
> (`/robots.txt`, `/sitemap.xml`, `/manifest.json`, `/sw.js`, §4.13), head iniettato a runtime
> nelle risposte HTML della SPA (non JSON) e misura spenta senza `ANALYTICS_SRC`.
> Precedente `feat/backend-nazionale` (`a9a0425`) il `2026-12-10`: proxy fidati nel rate limit
> (`TRUSTED_PROXIES`) con budget separato di 60/min per le locandine, cache del proxy normalizzata
> e con tetto su disco. Filtri nazionali (`region`, `province`, `q`, `city`, `cinema_slug`),
> paginazione con `X-Total-Count`, cache HTTP con ETag/304, rate limit con `429` e proxy locandine
> con allowlist (§2, §4.1, §4.8, §4.11, §4.12). Misura del payload del palinsesto nazionale (§4.12).
> Precedente `feat/backend-nazionale` (`291882a`) il `2026-12-10`: filtri nazionali
> (`region`, `province`, `q`, `city`, `cinema_slug`), paginazione con `X-Total-Count`, cache HTTP
> con ETag/304, rate limit con `429` e proxy locandine con allowlist (§2, §4.1, §4.8, §4.11,
> §4.12). Misura del payload del palinsesto nazionale (§4.12).
> Precedente `main` (`a31ee4d`) il `2026-12-03`: gli spettacoli espongono `display_title`
> (forma del titolo pubblicata dalla sala, `null` quando coincide col canonico), ereditato da
> `ShowingDetail` e `ShowingWithCinema` (§3, §4.6, §4.8).
> Precedente `8d8323a` (2026-12-02): 26 sale coperte, nuova entrata il Cinema al Ridotto
> di Assisi; conteggi dei test 114 backend, 471 scraper (1 `xfail`).
> Precedente: `0af560a` (2026-11-29): `GET /dataset` espone `sources[]` con i conteggi per sala,
> mute comprese (§4.10).
> Precedente: `b27b223` (2026-11-29): `GET /showings` accetta `date` oppure `date_from`/`date_to`
> (§4.8), `GET /cinema/{slug}/showings` risponde 422 sul range invertito con il 404 che scatta prima
> (§4.3), `GET /film/{id}` annida `cinema` in `showings[]` senza ripetere il film (§4.6).
> Precedente: `cd3804c` (2026-11-19): `latest_scraped_at` viene dalla run di scraping, non dall'insert (§4.10).
> Precedente: fase-7 (2026-10-03) — nuovo endpoint pubblico `GET /dataset` (§4.10).
> Precedente: fase-19 (2026-10-03) — campo `maps_place_url` in `Cinema`/`CinemaWithCount` (§4.1, §4.2).
> Precedente: `a360d5a` (`2026-09-25`) — semantica dei film/spettacoli archiviati (§2, §4.6, §5).

> **Contratto autorevole degli endpoint**: URL, forma delle risposte, affidabilità
> dei dati, CORS. L'app è ora costruita e integrata — per il **client reale** vedi
> [app/overview.md](../app/overview.md).
> Gli snippet lato-app qui sotto (config, client, checklist) restano come **riferimento storico**.
>
> ⚠️ **La §9 "Affidabilità dei dati" resta obbligatoria**: molti campi arrivano `null`
> perché lo scraper dipende da fonti esterne (siti cinema + Wikidata).

**API version**: `v1`

---

## 1. Base URL e configurazione

| Ambiente | Base URL | Note |
|---|---|---|
| **Dev locale (backend nel tuo Mac)** | `http://localhost:8000/api/v1` | avvia backend con `uvicorn app.main:app --reload --port 8000` |
| **Dev su VM Linux del team** | `http://<vm-ip>:8000/api/v1` | Yonas condivide l'IP nel canale team |
| **Prod (dopo deploy)** | `https://api.cineposto.it/api/v1` | placeholder — da definire prima della consegna |

Nell'app RN, la base URL sta in `app/src/constants/config.js`:

```js
// app/src/constants/config.js
export const API_BASE =
  process.env.EXPO_PUBLIC_API_BASE || 'http://localhost:8000/api/v1';
```

Su Android, se il backend gira sul PC (non sull'emulatore), invece di `localhost` usa `10.0.2.2` (Android emulator) o l'IP LAN del Mac (iOS device fisico).

---

## 2. Convenzioni

| Cosa | Convenzione |
|---|---|
| **Content-Type richiesta** | `application/json` (solo su POST admin, GET non richiede body) |
| **Content-Type risposta** | `application/json; charset=utf-8` |
| **Formato date** | `YYYY-MM-DD` (ISO 8601), es. `"2026-07-02"` |
| **Formato orari** | Array di stringhe `"HH:MM"`, es. `["18:30", "21:00"]` |
| **Encoding** | UTF-8 (accenti, caratteri speciali gestiti) |
| **Timezone** | Europe/Rome (orari locali delle sale) |
| **Paginazione** | `limit`/`offset` su `/cinema` (default 200, max 500) e `/showings` (default 500, max 1000). Fuori range → `422` |
| **Totale** | Header `X-Total-Count` sulle liste: quante righe soddisfano i filtri, **indipendente** da `limit`/`offset`. C'è anche quando la lista è vuota (`0`) |
| **Cache HTTP** | ETag debole (hash del corpo) + `Cache-Control: public, max-age=60, stale-while-revalidate=300` sulle letture pubbliche JSON |
| **Rivalidazione** | Se `If-None-Match` coincide con l'ETag, la risposta è `304` a corpo vuoto con ETag e Cache-Control |
| **Rate limit** | API: 120 richieste al minuto per IP, in memoria; il proxy locandine ha un budget proprio di 60/min (§4.11). Oltre → `429` con header `Retry-After` (secondi interi). Esenti solo `/health` e i preflight `OPTIONS`. L'IP è il peer diretto; se il peer è elencato in `TRUSTED_PROXIES` (default vuoto = nessuno fidato) diventa l'ultimo hop non fidato di `X-Forwarded-For`, oppure il valore di `CLIENT_IP_HEADER` quando è impostato (su Fly: `fly-client-ip`) |
| **Proxy locandine** | `GET /api/v1/img/poster`: `Cache-Control: public, max-age=2592000, immutable` (30 giorni), escluso dall'ETag; consuma il budget rate limit proprio di 60/min per IP |
| **Cosa torna agli endpoint** | Solo film e spettacoli **in programmazione**: le righe fuori dai JSON dell'ultima importazione sono archiviate nel DB (`removed_at`) e non compaiono — nemmeno i loro spettacoli. `removed_at` **non è esposto**: la forma delle risposte non cambia |
| **CORS** | Backend accetta origini configurate in `.env`; per dev locale già configurato per `localhost:*` ed Expo Go. Espone a JavaScript `X-Total-Count`, `ETag` e `Retry-After` (§6) |

---

## 3. Shape delle risposte (JSDoc)

Il progetto è **JavaScript** (`.js`), non TypeScript. Per avere comunque **autocomplete** e **type-checking** nell'editor (VS Code), si usano commenti JSDoc, che VS Code interpreta come tipi.

> Nel progetto **non esiste un file di schemi dedicato** (tipo `app/api/schemas.js`): i tipi qui
> sotto sono un **riferimento** da usare dove serve. Il client reale sta in
> `app/src/api/api.js` (vedi [app/overview.md](../app/overview.md)).

```js
// Tipi JSDoc delle risposte dell'API — solo commenti per l'IDE,
// niente runtime overhead. VS Code offre autocomplete su tutti questi tipi.

/**
 * @typedef {Object} Cinema
 * @property {string} slug           - PK, es. "postmodernissimo". Usalo come key nelle liste.
 * @property {string} name           - es. "PostModernissimo"
 * @property {string} city           - es. "Perugia"
 * @property {string} address
 * @property {string} region         - es. "Umbria"
 * @property {string|null} province  - provincia estesa del registro, es. "Perugia"; oggi valorizzata
 *   per tutte le 30 sale. Nullable by design per un DB legacy non ancora ri-seedato
 * @property {number} lat
 * @property {number} lon
 * @property {string|null} website
 * @property {string|null} phone
 * @property {string|null} maps_place_url - place URL di Google Maps del luogo salvato
 */

/**
 * @typedef {Cinema & { showings_count: number }} CinemaWithCount
 */

/**
 * @typedef {Object} Film
 * @property {number} id             - PK intero
 * @property {string} title
 * @property {number|null} year
 * @property {number|null} runtime_minutes
 * @property {string|null} genres    - CSV: "Drama,Thriller" — parseLo con .split(',')
 * @property {string|null} poster_url
 */

/**
 * @typedef {Object} FilmDetail
 * @property {number} id
 * @property {string} title
 * @property {number|null} year
 * @property {number|null} runtime_minutes
 * @property {string|null} genres
 * @property {string|null} poster_url
 * @property {string|null} original_title
 * @property {string|null} director
 * @property {string|null} synopsis
 * @property {string|null} wikidata_id
 * @property {ShowingWithCinema[]} showings - prossimi spettacoli, ordinati per data; ognuno porta il
 *   `cinema` annidato e NON il `film` (il film è già questo oggetto)
 */

/**
 * @typedef {Object} Showing
 * @property {number} id
 * @property {string} date           - "2026-07-02" — parseLo con new Date(date)
 * @property {string[]} times        - ["18:30", "21:00"]
 * @property {string|null} display_title - forma del titolo pubblicata dalla sala
 *   (es. "SHREK - 25MO ANNIVERSARIO", "Dune C.A."); `null` quando coincide col canonico.
 *   Il client mostra `display_title ?? film.title`
 * @property {string|null} language  - "ITA" | "ENG" | "ORIG-SUB" | null
 * @property {string|null} screen    - "Sala 1"
 * @property {string|null} buy_url   - link diretto per acquisto biglietto
 */

/**
 * @typedef {Showing & { cinema: Cinema, film: Film }} ShowingDetail
 */

/**
 * @typedef {Showing & { cinema: Cinema }} ShowingWithCinema
 *   - spettacolo di un film: il `cinema` c'è, il `film` no, perché è il padre della
 *     risposta `GET /film/{id}`
 */

/**
 * @typedef {Object} ApiError
 * @property {string} detail         - es. "Cinema non trovato"
 */

// Non c'e' nulla da esportare: questi sono solo commenti per l'IDE.
export {};
```

**Come usare i tipi nei file dell'app** (`.js`):

```jsx
// Esempio illustrativo di come si usano i tipi nei file dell'app
// (il progetto non ha un file `schemas.js`: qui si finge per l'IDE).

/**
 * @param {Film[]} films
 */
function FilmList({ films }) {
  return films.map(f => (
    <View key={f.id}>
      <Text>{f.title}</Text>
    </View>
  ));
}

// Dentro il componente
/** @type {Film[]} */
const films = await apiGet('/film/oggi');
```

VS Code darà autocomplete su `f.title`, `f.poster_url`, ecc., e ti avvisa se scrivi `f.titel` (typo).

---

## 4. Endpoint disponibili

### 4.1 `GET /cinema` — Lista cinema, filtrata e paginata

**URL**: `GET /api/v1/cinema`
**Response**: `Cinema[]` ordinati per `name`, poi `slug` (ordinamento stabile tra pagine)

| Parametro | Tipo | Default | Significato |
|---|---|---|---|
| `region` | string | — | regione della sala, case-insensitive (es. `Umbria`, `Lazio`) |
| `province` | string | — | provincia estesa del registro, case-insensitive (es. `Perugia`) |
| `q` | string | — | ricerca testuale in **nome o città**, case-insensitive; lunghezza 2..80, fuori range → `422` |
| `limit` | int | `200` | righe nella pagina; massimo `500` |
| `offset` | int | `0` | righe da saltare prima della pagina |

I filtri si combinano in AND. Il totale che li soddisfa arriva nell'header
**`X-Total-Count`** ed è **indipendente** da `limit`/`offset`: cambiare pagina non cambia il
totale. Senza filtri il totale è 30 (misura del `2026-12-10`).

**Esempio richiesta**:
```bash
curl -i "http://localhost:8000/api/v1/cinema?province=Perugia"
```

**Esempio risposta reale** (`2026-12-10`, header inclusi):
```http
HTTP/1.1 200 OK
content-type: application/json
x-total-count: 22
etag: W/"cbbf175d0d78898467d7f7f08a0ec628186414da132463bc15b0411de1846ae7"
cache-control: public, max-age=60, stale-while-revalidate=300
```
```json
[
  { "...": "..." },
  {
    "slug": "cinema-zenith",
    "name": "Cinema Zenith",
    "city": "Perugia",
    "address": "Via Benedetto Bonfigli, 5, 06126 Perugia PG",
    "region": "Umbria",
    "province": "Perugia",
    "lat": 43.10421,
    "lon": 12.39403,
    "website": "https://cinemazenith.it",
    "phone": null,
    "maps_place_url": "https://www.google.com/maps/place/Cinema+Zenith/@43.1041966,12.3941355,17z/data=!3m1!4b1!4m6!3m5!1s0x132ea0628a88a375:0xc2531e10ebbcd02b!8m2!3d43.1041966!4d12.3941355!16s%2Fg%2F1tj357f8"
  },
  { "...": "..." },
  {
    "slug": "postmodernissimo",
    "name": "PostModernissimo",
    "city": "Perugia",
    "address": "Via del Carmine 4, 06121 Perugia PG",
    "region": "Umbria",
    "province": "Perugia",
    "lat": 43.1129,
    "lon": 12.3933,
    "website": "https://www.postmodernissimo.com",
    "phone": null,
    "maps_place_url": "https://www.google.com/maps/place/PostModernissimo/@43.112795,12.3933012,17z/data=!3m1!4b1!4m6!3m5!1s0x132ea07e158767a5:0xf07683069b4f710c!8m2!3d43.112795!4d12.3933012!16s%2Fg%2F11bbw_zg66"
  },
  { "slug": "the-space-corciano", "...": "..." }
]
```

`province` è valorizzata per **tutte le 30 sale** del DB seedato il `2026-12-10`; nel contratto
resta `string | null` perché un DB legacy non ancora ri-seedato può avere la colonna vuota.

**Città senza cinema**: `GET /api/v1/cinema?q=Roma` (o `?province=Roma`) risponde `200` con
`[]` e `X-Total-Count: 0`. Non è un `404`: una zona senza sale è uno stato legittimo, non una
risorsa mancante.

**Snippet illustrativo** (RN/Expo — il client reale usa le funzioni di `app/src/api/api.js`):
```js
/**
 * @returns {Promise<{ items: import('./schemas').Cinema[], total: number }>}
 */
async function fetchCinemas({ region, province, q, limit = 200, offset = 0 } = {}) {
  const params = new URLSearchParams();
  if (region) params.set('region', region);
  if (province) params.set('province', province);
  if (q) params.set('q', q);
  params.set('limit', String(limit));
  params.set('offset', String(offset));

  const res = await fetch(`${API_BASE_URL}/cinema?${params}`);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const total = Number(res.headers.get('X-Total-Count'));
  return { items: await res.json(), total };
}
```

---

### 4.2 `GET /cinema/{slug}` — Dettaglio cinema

**URL**: `GET /api/v1/cinema/{slug}`
**Path params**: `slug` (string, es. `postmodernissimo`)
**Response**: `CinemaWithCount`

**Esempio risposta** (200 OK):
```json
{
  "slug": "postmodernissimo",
  "name": "PostModernissimo",
  "city": "Perugia",
  "address": "Via del Carmine 4, 06121 Perugia PG",
  "region": "Umbria",
  "province": "Perugia",
  "lat": 43.1129,
  "lon": 12.3933,
  "website": "...",
  "phone": null,
  "maps_place_url": "...",
  "showings_count": 40
}
```

**Errori**: `404 Not Found` se `slug` non esiste.

---

### 4.3 `GET /cinema/{slug}/showings` — Programmazione di un cinema

**URL**: `GET /api/v1/cinema/{slug}/showings?date_from=YYYY-MM-DD&date_to=YYYY-MM-DD`
**Path params**: `slug`
**Query params** (entrambi opzionali):
- `date_from` (default: oggi)
- `date_to` (default: `date_from` + 7 giorni, cioè 8 giorni inclusi anche quando `date_from` è nel
  futuro)

I default sono gli stessi di `GET /showings` (§4.8): le due rotte condividono la finestra, quindi lo
stesso range dà la stessa copertura sia su un cinema sia su tutti.

**Response**: `ShowingDetail[]` — include il film per ogni spettacolo (niente N+1 lato client).

**Esempio richiesta**:
```bash
curl "http://localhost:8000/api/v1/cinema/postmodernissimo/showings?date_from=2026-07-02&date_to=2026-07-08"
```

**Esempio risposta**:
```json
[
  {
    "id": 128,
    "date": "2026-07-02",
    "times": ["18:30", "21:00"],
    "display_title": null,
    "language": "ITA",
    "screen": "Sala 1",
    "buy_url": "https://www.postmodernissimo.com/...",
    "film": {"id": 7, "title": "Dune", "year": 2021, ...},
    "cinema": { "...": "..." }
  }
]
```

**Errori**:
- `404` se `slug` non esiste. Scatta **prima** del controllo sul range: uno slug sbagliato non
  diventa un 422.
- `422` se `date_from` è successiva a `date_to`. Un range invertito è una richiesta malformata e
  adesso è un errore esplicito, non una lista vuota.
- Nessun 404 quando il cinema esiste ma non ha spettacoli nella finestra: risponde `[]`.

**Nota**: l'app integrata non chiama questo endpoint (la Home usa `GET /showings?date=`, vedi §8).

---

### 4.4 `GET /film/oggi` — Film in programmazione oggi

**URL**: `GET /api/v1/film/oggi`
**Response**: `Film[]` (versione "card", senza sinossi/regista)

Uso principale previsto: caricamento leggero della sola lista film. L'app integrata non lo chiama:
la Home costruisce il cartellone dagli spettacoli di una data (`GET /showings?date=YYYY-MM-DD`,
vedi §8).

**Esempio risposta**:
```json
[
  {
    "id": 7,
    "title": "Dune",
    "year": 2021,
    "runtime_minutes": 155,
    "genres": "Drama,Sci-Fi",
    "poster_url": "https://..."
  }
]
```

---

### 4.5 `GET /film/settimana` — Film nei prossimi 7 giorni

**URL**: `GET /api/v1/film/settimana`
**Response**: `Film[]`

Uguale a `oggi` ma range più ampio (oggi → +6 giorni).

---

### 4.6 `GET /film/{id}` — Dettaglio film

**URL**: `GET /api/v1/film/{id}`
**Path params**: `id` (integer)
**Response**: `FilmDetail` — versione completa con sinossi + `showings[]`

`showings[]` è `ShowingWithCinema`: gli stessi campi di uno spettacolo più il `cinema` annidato,
**senza** `film` (il film è già il padre della risposta: ripeterlo dentro ogni orario
duplicherebbe la stessa scheda una volta per sala e per data). Gli spettacoli tornano da oggi in
poi, anche oltre i 7 giorni; l'app li filtra alla finestra del selettore date.

Ogni spettacolo porta `display_title`: la forma del titolo pubblicata da quella sala, `null`
quando coincide col titolo canonico del film (`title` in questa stessa risposta). Il seed la
popola dal JSON dello scraper; il client usa `display_title ?? film.title`.

**Esempio risposta**:
```json
{
  "id": 7,
  "title": "Dune",
  "year": 2021,
  "runtime_minutes": 155,
  "genres": "Drama,Sci-Fi",
  "poster_url": "https://...",
  "original_title": "Dune",
  "director": "Denis Villeneuve",
  "synopsis": "Un giovane uomo si ritrova coinvolto in una lotta...",
  "wikidata_id": "Q97154362",
  "showings": [
    {
      "id": 128,
      "date": "2026-07-02",
      "times": ["18:30"],
      "display_title": null,
      "language": "ITA",
      "screen": "Sala 1",
      "buy_url": "https://...",
      "cinema": { "slug": "postmodernissimo", "name": "PostModernissimo", "...": "..." }
    }
  ]
}
```

**Errori**: `404` se `id` non esiste o è archiviato (fuori programmazione: la scheda sparisce, non diventa vuota).

---

### 4.7 `GET /film/search?q=...` — Ricerca per titolo

**URL**: `GET /api/v1/film/search?q=dune&limit=20`
**Query params**:
- `q` (obbligatorio, min 2 caratteri; sotto → `422`)
- `limit` (default 20)

**Response**: `Film[]`

Ricerca case-insensitive, ignora punteggiatura/accenti (es. "citta" trova "città").
Trova anche le **forme di sala**: cercando `25MO` o `C.A.` torna il film che uno spettacolo
pubblicizza con quella forma (`display_title`), senza perdere il match sul titolo canonico.
Film e spettacoli archiviati restano esclusi.

Uso principale: **barra ricerca** con debounce lato app (300ms) per non spammare.

---

### 4.8 `GET /showings` — Spettacoli di una data o di un range, filtrati e paginati

**URL**: `GET /api/v1/showings?date=YYYY-MM-DD` oppure
`GET /api/v1/showings?date_from=YYYY-MM-DD&date_to=YYYY-MM-DD`

**Query params** (tutti opzionali):

| Parametro | Tipo | Default | Significato |
|---|---|---|---|
| `date` | `YYYY-MM-DD` | — | una sola data; se presente **vince** su `date_from`/`date_to` |
| `date_from` | `YYYY-MM-DD` | oggi | inizio del range (incluso) |
| `date_to` | `YYYY-MM-DD` | `date_from` + 7 giorni | fine del range (inclusa): 8 giorni in totale |
| `city` | string | — | città della sala, case-insensitive (es. `Perugia`) |
| `region` | string | — | regione della sala, case-insensitive (es. `Umbria`) |
| `cinema_slug` | string | — | slug **esatto** della sala (es. `postmodernissimo`) |
| `limit` | int | `500` | righe nella pagina; massimo `1000` |
| `offset` | int | `0` | righe da saltare prima della pagina |

Regole:
- con `date` la risposta è quella della data singola, identica a prima che il range esistesse.
  `date` **decide quale query parte**, non rende lecita una sintassi sbagliata: il range viene
  validato comunque.
- senza `date` vale il range `date_from..date_to`. Il default di `date_to` si ancora a `date_from`,
  non a «oggi»: una finestra che parte nel futuro resta di 8 giorni.
- `date_from > date_to` → **422** con un `detail` esplicito (`date_from non può essere successiva a
  date_to`). Un range invertito è un errore della richiesta, non una lista vuota.
- i filtri `city`, `region` e `cinema_slug` si combinano in AND e valgono in entrambe le modalità
  (data singola o range).

**Response**: `ShowingDetail[]` — include cinema e film annidati per ogni showing. L'ordine è
stabile (`date`, nome cinema, `id`) per non saltare o duplicare righe cambiando pagina. Il campo
`display_title` di ogni showing è la forma della sala (`null` quando coincide col canonico).

**Totale e paginazione**: l'header **`X-Total-Count`** conta le righe che soddisfano i filtri ed è
**indipendente** da `limit`/`offset`: la seconda pagina ha lo stesso totale della prima. Il dump
globale senza filtri, con il default `limit=500`, restituisce 500 righe su 1040 totali (misura del
`2026-12-10`, §4.12): il client che vuole tutto il dump pagina con `offset` leggendo
`X-Total-Count`.

**Città senza cinema**: `GET /api/v1/showings?city=Roma&date_from=2026-12-10&date_to=2026-12-17`
risponde `200` con `[]` e `X-Total-Count: 0`. Non è un `404`.

**Esempio richiesta**:
```bash
curl -i "http://localhost:8000/api/v1/showings?city=Corciano&date=2026-12-10&limit=100"
```

**Esempio risposta reale** (`2026-12-10`: 16 righe per Corciano, qui una di esse):
```http
HTTP/1.1 200 OK
content-type: application/json
x-total-count: 16
etag: W/"fe2c35c953ec764193862c3cc8e035591a2afc7505840b455307991d07f4f4d9"
cache-control: public, max-age=60, stale-while-revalidate=300
```
```json
[
  { "...": "..." },
  {
    "id": 2489,
    "date": "2026-12-10",
    "times": ["22:20"],
    "display_title": "EXIT 8",
    "language": "ITALIANO",
    "screen": "Sala 6",
    "buy_url": "https://www.thespacecinema.it/film/exit-8",
    "cinema": {
      "slug": "the-space-corciano",
      "name": "The Space Cinema Corciano",
      "city": "Corciano",
      "address": "Via Pierluigi Nervi, 06073 Corciano PG",
      "region": "Umbria",
      "province": "Perugia",
      "lat": 43.099,
      "lon": 12.3144,
      "website": "https://www.thespacecinema.it",
      "phone": null,
      "maps_place_url": "https://www.google.com/maps/place/The+Space+Cinema+Crociano-Perugia/@43.099009,12.314361,17z/data=!3m1!4b1!4m6!3m5!1s0x132ea711b9c24fdb:0xe2c0ffd36eaeceec!8m2!3d43.099009!4d12.314361!16s%2Fg%2F11b7ln0zcy"
    },
    "film": {
      "id": 147,
      "title": "Exit 8",
      "year": null,
      "runtime_minutes": 95,
      "genres": "thriller",
      "poster_url": "https://www.thespacecinema.it/-/media/the-space-cinema/schede-film/2026/12/exit-8/locandina_exit8.jpg?rev=da35cba8b28e414b94850f88a89d980c"
    }
  }
]
```

**Uso**: la Home chiede gli spettacoli di una data (`date=`) e può aggiungere `city=` per la
propria zona; la ricerca chiede la settimana (`date_from`/`date_to`). È una sola richiesta al posto
di una per cinema (vedi §8).

---

### 4.9 `GET /health` — Liveness probe

**URL**: `GET /health` (NB: no `/api/v1` prefix)
**Response**: `{"status": "ok"}`

Usato da UptimeRobot / monitoring. L'app **non** lo chiama.

---

### 4.10 `GET /dataset` — Stato e freschezza dei dati

**URL**: `GET /api/v1/dataset`
**Query params**: nessuno
**Auth**: **nessuna — è pubblico di proposito**. L'app deve poter avvisare l'utente quando la
programmazione non è aggiornata, e un token admin nel bundle JS non è un segreto. L'endpoint
admin `/admin/dataset-info` resta protetto e **separato**: non è questo.
**Response**: `DatasetInfo`

| Campo | Tipo | Significato |
|---|---|---|
| `latest_scraped_at` | `string \| null` | istante della run di scraping che ha prodotto i dati oggi nel DB: il `generated_at` di `showings.json`, ISO **con offset UTC**; `null` se non c'è nessun dato |
| `age_hours` | `number \| null` | ore trascorse da `latest_scraped_at`; `null` se non c'è nessun dato |
| `is_stale` | `boolean` | `true` se non c'è nessun dato **oppure** `age_hours > stale_after_hours`. La regola di dominio è calcolata dal backend: l'app la mostra e basta |
| `stale_after_hours` | `number` | soglia applicata, esplicita (oggi 36: `Settings.dataset_stale_after_hours`) — il client non la indovina |
| `showings` | `number` | righe in `showings` (conteggio totale, archiviate incluse) |
| `cinemas` | `number` | righe in `cinemas` |
| `sources` | `array` | una voce per **ogni sala registrata**: `{slug, name, showings}`. `showings` conta gli spettacoli **attivi** (non archiviati, film attivo), quindi la somma delle voci può essere minore del totale. Le sale a 0 ci sono: è così che una sala muta si vede |

**Esempio richiesta**:
```bash
curl http://localhost:8000/api/v1/dataset
```

**Esempio risposta** (200 OK, dati freschi — run delle 11:17 UTC):
```json
{
  "latest_scraped_at": "2026-10-03T11:17:44.649380+00:00",
  "age_hours": 0.0,
  "is_stale": false,
  "stale_after_hours": 36,
  "showings": 1196,
  "cinemas": 8,
  "sources": [
    { "slug": "cinema-metropolis", "name": "Cinema Metropolis", "showings": 140 },
    { "slug": "cinema-teatro-concordia", "name": "Cinema Teatro Concordia", "showings": 180 },
    { "slug": "cinema-zenith", "name": "Cinema Zenith", "showings": 150 },
    { "slug": "nuovo-cinema-castello", "name": "Nuovo Cinema Castello", "showings": 96 },
    { "slug": "postmodernissimo", "name": "PostModernissimo", "showings": 210 },
    { "slug": "the-space-corciano", "name": "The Space Cinema Corciano", "showings": 0 },
    { "slug": "the-space-terni", "name": "The Space Cinema Terni", "showings": 0 },
    { "slug": "uci-perugia", "name": "UCI Cinemas Perugia", "showings": 420 }
  ]
}
```

**Esempio risposta** (200 OK, dati vecchi — ultima run 48 h fa, anche se il seed è appena girato):
```json
{
  "latest_scraped_at": "2026-10-01T11:17:44.649380+00:00",
  "age_hours": 48.0,
  "is_stale": true,
  "stale_after_hours": 36,
  "showings": 1196,
  "cinemas": 8,
  "sources": [
    { "slug": "cinema-metropolis", "name": "Cinema Metropolis", "showings": 140 },
    { "slug": "cinema-teatro-concordia", "name": "Cinema Teatro Concordia", "showings": 180 },
    { "slug": "cinema-zenith", "name": "Cinema Zenith", "showings": 150 },
    { "slug": "nuovo-cinema-castello", "name": "Nuovo Cinema Castello", "showings": 96 },
    { "slug": "postmodernissimo", "name": "PostModernissimo", "showings": 210 },
    { "slug": "the-space-corciano", "name": "The Space Cinema Corciano", "showings": 0 },
    { "slug": "the-space-terni", "name": "The Space Cinema Terni", "showings": 0 },
    { "slug": "uci-perugia", "name": "UCI Cinemas Perugia", "showings": 420 }
  ]
}
```

**Conteggi per sala (`sources`)**: sono la fotografia che rende visibile una sala muta. Le
voci ci sono **tutte**, comprese quelle a 0, ordinate per nome, e ogni `showings` conta gli
spettacoli attivi — lo stesso perimetro delle altre API pubbliche (`removed_at IS NULL` e film
attivo). Il totale in `showings` resta invece il conteggio storico del DB, archiviate
incluse: la somma di `sources` può quindi essere più bassa. Il campo è additivo: un client che
non lo conosce continua a leggere i totali.

La sentinella schedulata (`.github/workflows/prod-health.yml`) e `make health-sources`
leggono proprio `sources`: un deploy precedente al campo risponde senza `sources`, e i due
strumenti ripiegano sui totali invece di rompersi.

**Formato del timestamp**: ISO 8601 **con offset UTC** (`+00:00`), in controtendenza col
«Timezone Europe/Rome» di §2: qui serve un **istante**, non una data di programmazione. In
JavaScript `new Date(iso)` converte da solo nell'ora locale del dispositivo (su Perugia mostra
l'ora italiana senza calcoli dal lato app).

**Semantica di `is_stale`**: la soglia è **36 ore** perché lo scraping gira una volta al giorno
(09:00, timer systemd). Due cicli mancati non si perdonano, uno saltato sì: la programmazione di
domani è spesso già pubblicata oggi. La regola vive **solo** nel backend
(`dataset_service`): nell'app non c'è nessuna soglia duplicata.

**Da dove viene il timestamp**: dal `generated_at` di `showings.json`, cioè l'istante che la run
dichiara quando produce il palinsesto. Il seed lo scrive nella tabella `dataset_meta` e l'endpoint
lo restituisce in UTC. Ne segue che una run che non inserisce righe nuove resta **fresca**, e un
seed eseguito su JSON vecchi risulta **vecchio** anche se le righe sono appena state scritte.
L'anagrafica (`cinemas.json`, `films.json`) non entra in questa data: a misurare la freschezza è
il palinsesto, non il fatto che il seed sia stato lanciato.

**Fallback su DB legacy**: se `dataset_meta` è vuota — DB seedato prima che la tabella esistesse —
l'endpoint usa `max(Showing.scraped_at)` e lascia un warning nei log a ogni risposta che passa di
lì. Non è equivalente: quel valore è l'istante di **insert** della riga più recente, non quello
della run, e `upsert` non aggiorna `scraped_at` sulle righe già esistenti; la freschezza può
quindi risultare più vecchia (la riga non è stata reinserita) o più recente (righe vecchie
inserite adesso) di quella reale. Serve solo a non mostrare un banner falso su un DB legacy, e la
finestra si chiude al primo seed: **dopo un deploy lancia `make seed`**, oppure aspetta la run
del mattino delle 09:00 (timer systemd: scraper e poi seed).

**Errori**: nessun errore dedicato. Un DB vuoto è uno stato **legittimo**, non un 500: risponde
200 con `is_stale: true`, `latest_scraped_at: null`, `age_hours: null` e conteggi a 0.

---

### 4.11 `GET /img/poster` — Proxy delle locandine

**URL**: `GET /api/v1/img/poster?u=<url>`
**Query params**: `u` (obbligatorio) — URL `https` della locandina.
**Response**: i byte dell'immagine, con il `Content-Type` originale.

Il proxy non ridistribuisce le locandine: le inoltra al posto del client, che ha già il proprio
fallback quando un poster non arriva. L'allowlist degli host è la somma di:

- gli host presenti nei `poster_url` dei film nel DB;
- gli host elencati in `POSTER_ALLOWED_HOSTS` (CSV, opzionale).

Regole:
- solo URL `https`, senza credenziali e sulla porta 443 (o senza porta);
- nessun redirect seguito: un `3xx` è trattato come poster mancante;
- gli indirizzi risolti devono essere pubblici (privati, loopback, link-local, reserved,
  multicast e unspecified rifiutati);
- timeout complessivo 5 s che include **anche la risoluzione DNS**; tetto del corpo 5 MB;
  `Content-Type` deve essere un'immagine ammessa (`image/jpeg`, `image/png`, `image/webp`,
  `image/gif`, `image/avif`, `image/svg+xml`);
- cache su disco con nome `sha256(url senza #fragment).<ext>`: un hit non fa né DNS né rete e due
  URL che differiscono solo per il fragment condividono il file. La cartella è derivata dal DB
  (`/data/poster_cache` in produzione, `backend/data/poster_cache` in dev) o da `POSTER_CACHE_DIR`
  se valorizzata;
- tetto della cache `POSTER_CACHE_MAX_BYTES` (64 MB): prima di scrivere si cancellano i file più
  vecchi per mtime; un singolo corpo oltre il tetto non viene salvato.

**Errori**:
- **`403`** se l'host non è in allowlist o l'URL non rispetta le regole (schema, credenziali,
  porta, IP non pubblico). Il corpo è un JSON con `detail`.
- **`404` con corpo vuoto** se la locandina non è recuperabile: rete, status diverso da 200,
  `Content-Type` non ammesso, corpo oltre 5 MB, timeout. Mai un `500`: il client ha già il suo
  fallback.
- **`429`** se lo stesso IP supera le 60 richieste al minuto del budget locandine: rispetta
  `Retry-After` come per le API.

**Header di successo**: `Cache-Control: public, max-age=2592000, immutable` (30 giorni: una
locandina non cambia), `X-Content-Type-Options: nosniff` e una CSP che neutralizza contenuti
attivi. Il proxy è **escluso dall'ETag** (ha una cache propria) e consuma un budget dedicato di
60 richieste/minuto per IP (`POSTER_RATE_LIMIT_REQUESTS`), separato dalle 120 delle API, così una
pagina con 20 poster non esaurisce il budget dei dati.

**Esempio reale** (host non in allowlist, nessuna richiesta di rete):
```bash
curl -i "http://localhost:8000/api/v1/img/poster?u=https://example.org/x.jpg"
```
```http
HTTP/1.1 403 Forbidden
content-type: application/json

{"detail":"Locandina non ammessa: Host non in allowlist: example.org"}
```

Con un host in allowlist la risposta è `200` con i byte dell'immagine e il `Content-Type`
originale; la seconda chiamata allo stesso URL viene servita dalla cache su disco.

---

### 4.12 Misura del payload del palinsesto nazionale

Misura del `2026-12-10` sulla `feat/backend-nazionale` (`291882a`), su un DB locale seedato
dalla run del `2026-12-10`: 30 sale, 1040 spettacoli attivi nella finestra
`2026-12-10..2026-12-17`. Ogni riga è la risposta di
`GET /api/v1/showings?city=<città>&date_from=2026-12-10&date_to=2026-12-17` con il limite di
default (500); i byte sono il corpo JSON **non compresso** (prima del GZip), come lo produce il
backend.

| Città | Righe | `X-Total-Count` | Byte | Sotto il tetto di 500 KB |
|---|---:|---:|---:|---|
| Perugia | 197 | 197 | 174.466 (~170 KB) | sì |
| Brescia | 191 | 191 | 140.707 (~137 KB) | sì |
| Cagliari | 106 | 106 | 83.843 (~82 KB) | sì |
| Rovigo | 97 | 97 | 75.884 (~74 KB) | sì |
| Roma | 0 | 0 | 2 (corpo `[]`) | non misurabile |
| Milano | 0 | 0 | 2 (corpo `[]`) | non misurabile |

**Dump globale**: `GET /api/v1/showings?date_from=2026-12-10&date_to=2026-12-17` senza `limit`
restituisce **500 righe su 1040 totali**, 422.400 byte (~412 KB). Il default taglia la pagina, non
il totale: chi vuole l'intero dump pagina con `offset` leggendo `X-Total-Count` (§4.8).

**Metodo**: script temporaneo in `backend/data/` eseguito con
`docker compose run --rm -e PYTHONPATH=/app backend python /data/<script>.py`, mai committato.
Lo script chiama l'app con `TestClient` e misura `len(response.content)` e l'header
`X-Total-Count`.

**Esito per Roma e Milano**: `GET /showings?city=Roma` e `?city=Milano` rispondono `200` con
corpo `[]`, `X-Total-Count: 0` e 2 byte. Nel registro nazionale (`scraper/data/cinemas_master.json`)
Roma ha 53 sale e Milano 29, **tutte `pending`**: zero sale `covered`, quindi non esistono
spettacoli da misurare e la città non è un caso di payload grande.

**Esito sul tetto B3**: il limite di 500 KB per la risposta di una città è verificato **solo
sulle città con sale coperte**; il massimo misurato è Perugia con 174 KB, sotto il tetto. Non è
verificato su Roma e Milano perché non hanno sale coperte: va rimisurato quando arriveranno i
loro connettori. Se una città supererà il tetto, si pagina **per data**, non per cinema. Il gap
è tracciato in [problemi-aperti.md](../problemi-aperti.md) come P2 del `2026-12-10`.

---

### 4.13 Rotte web di sistema

Non sono API JSON: stanno **fuori** da `/api/v1` e fuori da OpenAPI (`include_in_schema=False`).
Servono il web quando FastAPI lo serve con `WEB_DIST` (deploy Fly); con Caddy davanti il Caddyfile
non proxa queste rotte al backend, quindi meta, `robots.txt` e `sitemap.xml` non ci sono e Caddy
serve solo i file statici. Il deploy canonico resta Fly. Lì i deep link `/`, `/film/{id}` e
`/cinema/{slug}` restano **HTML** con il `<head>` iniettato a runtime (titolo, description,
canonical, Open Graph, Twitter, JSON-LD); il contratto JSON resta sotto `/api/v1` (§4.1-§4.12).
L'`og:image` delle schede film è la locandina servita da `/api/v1/img/poster?u=...` (§4.11), con
`/og.png` come ripiego quando il poster manca o non è https.

| Metodo | Path | Content type | Cache-Control | Note |
|---|---|---|---|---|
| `GET` | `/robots.txt` | `text/plain` | `public, max-age=3600` | generato dalla configurazione: consente il sito, esclude `/api/` e annuncia la sitemap |
| `GET` | `/sitemap.xml` | `application/xml` | `public, max-age=600` | dal DB: home, cinema del DB e film con spettacolo oggi; `lastmod` dalla run; niente duplicati |
| `GET` | `/manifest.json` | `application/manifest+json` | `public, max-age=3600` | servito da `WEB_DIST`; `404` se la cartella o il file mancano |
| `GET` | `/sw.js` | `text/javascript` | `no-cache` | servito da `WEB_DIST`; sempre rivalidato, così una versione vecchia non resta attiva; `404` se manca |

`robots.txt` e `sitemap.xml` non dipendono da `WEB_DIST`: la sitemap legge il DB e la base
pubblica (`PUBLIC_BASE_URL`). `manifest.json` e `sw.js` sono file dell'export web: senza
`WEB_DIST` rispondono `404`, senza inventare contenuti. Le rotte sono registrate **prima** del
catch-all della SPA, quindi non vengono coperte dal fallback.

---

## 5. Codici HTTP che devi gestire

| Codice | Significato | Cosa fai nell'app |
|---|---|---|
| **200** | OK | Mostra dati |
| **304** | Non modificato: `If-None-Match` coincide con l'ETag della copia in cache | Usa la copia locale, non scaricare di nuovo il corpo |
| **403** | Host della locandina non in allowlist o URL del proxy non ammesso | Mostra il fallback immagine; non è un errore di rete |
| **404** | Risorsa non esiste (film_id o cinema_slug errato) oppure film archiviato; sul proxy, locandina non recuperabile con corpo vuoto | Mostra schermata "non trovato" o il fallback immagine |
| **422** | Query param malformato (es. `date=pippo`) oppure range invertito (`date_from` successiva a `date_to`, sia su `/showings` sia su `/cinema/{slug}/showings`) | Mostra errore "parametri non validi" — bug tuo, non del backend |
| **429** | Troppe richieste dallo stesso IP nella finestra del rate limit | Rispetta `Retry-After` (secondi interi) e riprova dopo; **non** fare retry immediato |
| **500** | Errore server | Mostra "riprova più tardi" |
| **Network error** | Backend giù o offline | Cache locale se disponibile, altrimenti "offline" |

---

## 6. CORS (per l'app web build)

Il backend accetta richieste da questi origin (default dev in `app/config.py`; lista
sovrascrivibile in `.env`, variabile `CORS_ORIGINS`, formato JSON array):
- `http://localhost:8081` (Metro bundler)
- `http://localhost:8090` (Metro, `make dev` / quando la 8081 è occupata)
- `http://localhost:19006` (Expo web)
- `http://localhost:3000` (test web occasionale)

In produzione l'origin dell'app web va aggiunto a `CORS_ORIGINS` nel `.env` del server (vedi
[docs/deploy.md](../deploy.md) quando il deploy sarà fatto).

Il backend espone a JavaScript gli header **`X-Total-Count`**, **`ETag`** e **`Retry-After`**
(`Access-Control-Expose-Headers`). Senza questa esposizione il browser nasconde gli header alle
pagine web: la paginazione non leggerebbe il totale, il client non potrebbe rivalidare con
`If-None-Match` e un `429` non mostrerebbe l'attesa.

---

## 7. Client HTTP

**Nella v1**: nativo `fetch` va benissimo. Non serve axios.

**Il client reale sta in [`app/src/api/api.js`](../../app/src/api/api.js)**: espone una
funzione per endpoint (`getFilmsToday`, `getCinemas`, `getCinemaShowings`, …) e gestisce
anche i preferiti locali. Dettagli in [app/overview.md](../app/overview.md).

Lo snippet qui sotto è il **punto di partenza storico** (prima dell'integrazione),
conservato come riferimento per il pattern di gestione errori:

```js
import { API_BASE_URL } from '../config';

export class ApiError extends Error {
  constructor(status, detail) {
    super(`API ${status}: ${detail}`);
    this.status = status;
    this.detail = detail;
  }
}

/**
 * GET generico verso l'API. Ritorna il JSON parsato.
 * Lancia ApiError se lo status non e' 2xx.
 *
 * @param {string} path - path relativo, es. "/film/oggi"
 * @returns {Promise<any>}
 */
export async function apiGet(path) {
  const res = await fetch(`${API_BASE_URL}${path}`);
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch { /* body non JSON, tengo il default */ }
    throw new ApiError(res.status, detail);
  }
  return res.json();
}
```

Uso reale (client integrato):

```jsx
import { getFilmsToday } from '../api/api';

const films = await getFilmsToday();
```

### Paginazione, `X-Total-Count` e cache ETag

Il client che consuma i filtri (§13) deve leggere gli header, non solo il JSON:

```js
const cache = new Map(); // url -> { etag, body }

async function apiGetCached(url, retried = false) {
  const hit = cache.get(url);
  const headers = hit?.etag ? { 'If-None-Match': hit.etag } : {};

  const res = await fetch(url, { headers });

  if (res.status === 304 && hit) return hit.body;
  if (res.status === 429) {
    // Un solo retry, dopo l'attesa dichiarata dal server.
    if (retried) throw new Error('HTTP 429');
    const retryAfter = Number(res.headers.get('Retry-After') ?? 1);
    await new Promise((resolve) => setTimeout(resolve, retryAfter * 1000));
    return apiGetCached(url, true);
  }
  if (!res.ok) throw new Error(`HTTP ${res.status}`);

  const body = await res.json();
  cache.set(url, { etag: res.headers.get('ETag'), body });
  return body;
}
```

Per una lista paginata: `limit` è la pagina richiesta, `offset` parte da `0` e avanza di
`items.length` finché `offset < Number(X-Total-Count)`. Il totale non cambia tra le pagine; non
dedurlo da `items.length` (l'ultima pagina è più corta del limite).

Un `429` non si ritenta subito: il server dichiara `Retry-After` in secondi interi e il client
aspetta quel tempo. Un `304` non ha corpo: si riusa la copia locale e si aggiornano solo gli
header se serve.

---

## 8. Suggerimenti operativi per l'app

### Quando caricare cosa (uso reale dell'app integrata)

| Schermata | Richieste |
|---|---|
| Home "Films" (cartellone del giorno) | `GET /dataset` (banner di freschezza) + `GET /cinema` (modal filtro, tutte le sale) + `GET /showings?date=YYYY-MM-DD` — 3 GET |
| Cerca | `GET /film/search?q=...` con debounce 300 ms + `GET /showings?date_from=X&date_to=Y` sulla finestra `getNext7Days()` per i nomi dei cinema — 2 GET |
| Dettaglio film | `GET /film/{id}` — 1 GET, gli orari sono già dentro `showings[]` |
| Lista cinema / Mappa | `GET /cinema` (lat/lon per i marker) |

Il range di `GET /showings` esiste proprio per **non** fare il fan-out: una richiesta sola copre
tutti i cinema della finestra, quindi non serve più una chiamata per sala. `GET /film/oggi` e
`GET /film/settimana` restano disponibili ma l'app integrata non li chiama: il cartellone della Home
si costruisce dagli spettacoli della data scelta (ogni `ShowingDetail` porta il film annidato).

Il contratto nazionale aggiunge due possibilità che la Home non usa ancora (i filtri del client
non sono stati toccati in questo ciclo):

- restringere gli spettacoli alla città scelta: `GET /showings?city=Perugia&date=2026-12-10`;
- aprire il modal filtro per regione: `GET /cinema?region=Umbria`.

Con `city` il payload scende (Perugia: 197 righe, 174.466 byte il `2026-12-10`, §4.12) e il
`X-Total-Count` dice quante righe esistono oltre la pagina.

Il client attuale (`app/src/api/api.js`) **pagina da solo**: `getShowings(filters)` chiede la
prima pagina senza `offset`, legge `X-Total-Count` e continua con `offset=items.length` finché non
ha tutte le righe (tetto `MAX_LIST_PAGES=20`; header assente o non numerico → resta la prima
pagina). La Home chiama `GET /showings?date=YYYY-MM-DD`, la schermata Cerca
`GET /showings?date_from=X&date_to=Y` sulla finestra di 7 giorni: nessun filtro `city`, `region`,
`cinema_slug` o `q`, nessun `If-None-Match` e nessun uso del proxy locandine.

**Sala senza spettacoli nella data scelta**: nel modal filtro della Home la sala compare lo stesso,
etichettata `(nessun orario)` e ancora selezionabile. È una scelta di prodotto — una sala che oggi
non proietta nulla non deve sparire dal filtro né sembrare rotta — quindi selezionandola la griglia
resta vuota (`Nessun film trovato`) e non è un errore da gestire.

### Cache lato client

Il dataset nazionale non è più quello dell'Umbria: la misura del `2026-12-10` dà 30 sale, 59 film
attivi e 1040 spettacoli attivi nella finestra di 8 giorni. Il payload di una città resta piccolo
(§4.12), il dump globale no: non scaricarlo intero. Puoi:
- Fare cache in memoria durante la sessione (state React) e riusarla con l'ETag (`If-None-Match`):
  una risposta `304` costa un corpo vuoto (§7)
- Persistere la lista cinema in `AsyncStorage` (raramente cambia, 30 righe)
- Paginare con `limit`/`offset` e leggere `X-Total-Count` quando ti serve più di una pagina
- **Non** serve react-query in v1; se in futuro serve refetch complesso, si valuterà

### Poster mancanti

`poster_url` può essere `null` per film di nicchia. Preparate un placeholder image nell'app.

Il backend offre `GET /api/v1/img/poster?u=...` (§4.11) per servire le locandine senza mandare
l'IP dell'utente ai CDN dei cinema, ma **l'app attuale non lo usa ancora**: è un contratto pronto
per il client, non un'integrazione fatta in questo ciclo.

### Buy URL

`buy_url` in `Showing` può essere `null` per PostModernissimo (che non ha e-commerce). Se null → nascondi il bottone "Acquista".

---

## 9. Affidabilità dei dati (LEGGERE PRIMA DI PROGETTARE L'UI)

⚠️ **La sorgente dati è fragile**: lo scraper prende i film dai siti dei cinema e li arricchisce con Wikidata. Molti film di nicchia o appena usciti **non sono su Wikidata** → alcuni campi arrivano `null`. Se l'UI dà per scontato che siano sempre presenti, si rompe.

Le percentuali qui sotto sono una **misura storica al 2026-07-02** sul dataset di allora (**19 film, 241 spettacoli, 3 cinema**): da rimisurare man mano che il dataset cambia. Restano valide come ordine di grandezza e per capire quali campi sono fragili.

Il dataset attuale (misura del `2026-12-10`, DB seedato dalla run del `2026-12-10`) è **30 sale,
59 film attivi e 1040 spettacoli attivi** nella finestra `2026-12-10..2026-12-17`; `province` è
valorizzata per tutte le 30 sale. Le percentuali sotto non sono state ricalcolate su questo
dataset: valgono come indicazione storica, non come copertura attuale.

### 🟢 SEMPRE presenti (100%) — usa senza `if`

| Campo | Dove | Uso tipico UI |
|---|---|---|
| `title` | `Film` | Titolo mostrato |
| `poster_url` | `Film` | Locandina in card e dettaglio |
| `synopsis` | `Film` | Testo descrittivo |
| `cinema.slug` `name` `city` `address` `region` `province` `lat` `lon` `website` `maps_place_url` | `Cinema` | Card cinema, marker mappa, link sito, apertura in Maps |
| `date` `times` | `Showing` | Data + array orari |
| `buy_url` | `Showing` | Bottone "Acquista biglietto" |

### 🟡 QUASI sempre (89-95%) — controlla ma affidati

| Campo | Copertura | Se null → azione UI |
|---|---|---|
| `film.director` | 95% (1/19 null) | Nascondi la riga *"Regia:"* |
| `showing.language` | 89% | Nascondi il tag lingua (ITA/ENG/…) |
| `showing.screen` | 89% | Nascondi "Sala X" |
| `showing.display_title` | variabile | **Nullable by design**: `null` = la sala usa il canonico. Mostra `display_title ?? film.title`, mai `null` in UI |

### 🟠 SPESSO ma non sempre (69-74%) — SEMPRE fallback

| Campo | Copertura | Se null → azione UI |
|---|---|---|
| `film.runtime_minutes` | 74% | Non mostrare "durata", oppure "—" |
| `film.genres` | 69% | Non mostrare chip generi. **Formato**: CSV `"Drama,Thriller"` → `.split(',')` |

### 🔴 META' delle volte (37%) — assumi che sia null

| Campo | Copertura | Se null → azione UI |
|---|---|---|
| `film.year` | 37% | Non mostrare `"(2024)"` accanto al titolo |
| `film.original_title` | 16% | Nascondi la riga *"Titolo originale:"* |
| `film.wikidata_id` | 37% | **Uso interno**, l'app non lo mostra |

### ⚫ SEMPRE null (0%) — non usare proprio

| Campo | Perché |
|---|---|
| `cinema.phone` | Non presente nella config sorgente. Ignora nell'UI. |

### 6 regole d'oro per l'app

1. **Optional chaining ovunque**: `film?.director`, `showing?.language`
2. **Null coalescing** con placeholder: `film.runtime_minutes ?? '—'`
3. **`genres` è CSV, non array**: `film.genres?.split(',') ?? []` (già scritto qui per non sbagliare)
4. **`times` invece è già array**: `showing.times[0]` funziona direttamente, no parse
5. **`date` è stringa ISO** `"2026-07-02"`: parsa con `new Date(showing.date)` per formattare
6. **`year`, `original_title`, `phone`** → considerali sempre null di default, mostra solo se presenti
7. **`maps_place_url`** → oggi è valorizzata per tutti i 30 cinema (URL raccolte a mano il 2026-09-25), ma resta **nullable by design**: se è null apri la ricerca a coordinate (vedi `app/src/utils/mapsUrl.js`)

### Esempio pattern React Native

```jsx
// ✅ FilmCard difensivo
function FilmCard({ film }) {
  const genres = film.genres?.split(',') ?? [];

  return (
    <View>
      <Image source={{ uri: film.poster_url }} />
      <Text style={styles.title}>
        {film.title}{film.year && ` (${film.year})`}
      </Text>
      {film.director && <Text>Regia: {film.director}</Text>}
      {film.runtime_minutes && <Text>{film.runtime_minutes} min</Text>}
      {genres.length > 0 && (
        <View style={styles.chips}>
          {genres.map(g => <Chip key={g}>{g.trim()}</Chip>)}
        </View>
      )}
      <Text>{film.synopsis}</Text>
    </View>
  );
}
```

### Cosa NON promettere all'utente

- ❌ Filtro "anno" — solo 37% dei film ha `year`, il filtro funzionerebbe male
- ❌ Filtro "genere" con menu di tutti i generi — parte dei film non ha genres
- ❌ "Ricerca avanzata regista/durata" — coperture troppo variabili
- ✅ Ricerca per titolo → `title` è sempre presente, funziona bene
- ✅ Filtro per data → sempre presente sui showings
- ✅ Filtro per cinema → tutti i cinema hanno slug

---

## 10. Errori comuni da evitare

| ❌ Errore | ✅ Fix |
|---|---|
| Chiamare `/api/v1/cinemas` (plurale) | È `/cinema` (singolare in URL, plurale nella response) |
| Chiamare `film_id` come stringa (`"7"`) | È **numero** intero, cast prima di passare in URL |
| Parse `times` con `JSON.parse` | Già array, `times[0]` diretto |
| Non gestire `null` sui campi opzionali | Molti campi possono essere `null` — usa `??` o optional chaining |
| Non escapare `q` nella search | Usa `encodeURIComponent(q)` nell'URL |
| Hardcode `http://localhost:8000` | Usa `API_BASE_URL` da config |

---

## 11. Cosa NON esiste (fuori scope MVP)

- **Autenticazione utente**: non esiste, app pubblica read-only
- **Preferiti**: fuori scope MVP
- **Notifiche push**: RNF opzionale, non priorità
- **Recensioni utenti**: fuori scope
- **Trailer video**: fuori scope
- **Acquisto biglietti in-app**: rimandiamo al `buy_url`

---

## 12. Responsabilità

- **Backend e dati** → Emanuele
- **CORS e deploy** → Yonas
- Se cambia la struttura dell'API, si aggiorna questo documento e si avvisa il team.

---

## 13. Stato dell'integrazione

L'integrazione dell'app con questa API è **completata**: il client sta in `app/src/api/api.js`, la base URL è configurabile via `EXPO_PUBLIC_API_BASE`, tutte le schermate leggono dal backend (niente più dati finti), con gestione di loading ed errori, e la mappa dei cinema usa OpenFreeMap con MapLibre GL JS. La home chiama anche `GET /dataset` e mostra il banner «Programmazione non aggiornata» quando `is_stale` è vero (§4.10). Il dettaglio del client è in [app/overview.md](../app/overview.md).

Il backend `feat/backend-nazionale` (`f44cf05`) espone in più: filtri `region`, `province`, `q`,
`city`, `cinema_slug`; paginazione con `X-Total-Count`; cache HTTP con ETag/`304`; rate limit con
`429` e `Retry-After`; proxy locandine `/api/v1/img/poster`. L'app **legge già `X-Total-Count`**:
`getShowings` pagina con `offset` finché non ha tutte le righe della finestra richiesta, perché il
default di 500 troncherebbe la settimana. Restano fuori dal client i nuovi filtri, `If-None-Match` e
il proxy: l'integrazione di quelli è il passo successivo, e i parametri sono additivi, quindi il
client continua a funzionare con il comportamento precedente (`/showings?date=` senza filtri).

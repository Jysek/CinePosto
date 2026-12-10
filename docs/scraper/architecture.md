# DOCS — Documentazione tecnica CinePosto Scraper

> Verificato su `main` (`1254f1f`) il `2026-12-09`: registro nazionale delle sale in
> `data/cinemas_master.json` (MiC + OSM, 20 regioni, 849 sale, 30 coperte: 26 manuali + 4 di
> piattaforma); canarino a due livelli (offline sulle fixture, live con marcatore e history);
> orchestrazione guidata dal registro con rate limit per host, budget e ripresa da checkpoint.
> il Cinema al Ridotto di Assisi. Conteggi: 612 test scraper; backend non toccato in questa
> sessione.
> Precedente: `09ae080` (2026-11-30): metadati film presi dalle pagine delle sale (CineMap,
> pagine film schema.org, UCI), trama solo dalle sale, poster della sala prima di Wikidata e
> sinossi ridotta a testo semplice al seed.

## Indice

1. [Architettura generale](#architettura-generale)
2. [Modulo config.py](#modulo-configpy)
3. [Modulo models.py](#modulo-modelspy)
4. [Connettori](#connettori)
   - [PostModernissimo](#postmodernissimo)
   - [The Space Cinema Corciano](#the-space-cinema-corciano)
   - [UCI Cinemas Perugia](#uci-cinemas-perugia)
   - [Altre famiglie (schema.org, The Space Terni)](#connettori)
5. [Helpers condivisi](#helpers-condivisi)
6. [Modulo normalizer.py](#modulo-normalizerpy)
7. [Modulo metadata.py — Wikidata enrichment](#modulo-metadatapy--wikidata-enrichment)
8. [Modulo delta.py — Merge e storico](#modulo-deltapy--merge-e-storico)
9. [Modulo errors.py](#modulo-errorspy)
10. [Modulo browser.py — CloakBrowser fallback](#modulo-browserpy--cloakbrowser-fallback)
11. [Modulo main.py — Orchestrazione](#modulo-mainpy--orchestrazione)
12. [Modello dati output](#modello-dati-output)
13. [Flusso completo di un run](#flusso-completo-di-un-run)
14. [Registro delle sale](#registro-delle-sale)
15. [Deploy e systemd](#deploy-e-systemd)

---

## Architettura generale

```
scraper/
├── main.py              # Entry point, orchestrazione sequenziale
├── config.py            # Costanti, URL, path, timezone
├── models.py            # Dataclass Film, Showing, CinemaError, ScrapeResult
├── delta.py             # Merge con run precedente, storico history
├── errors.py            # Scrittura errors.json accumulativo
├── metadata.py          # Enrichment Wikidata (poster, regista, durata, anno; niente trama)
├── normalizer.py        # Normalizzazione titoli, fuzzy match, Levenshtein
├── title_aliases.py     # Alias di titoli fra fonti + match cross-fonte (match_cross_source)
├── source_canary.py     # Canarino offline: 30 fonti, marcatori, cadenza e silenzio
├── canary.py            # Canarino live: una GET per URL, marcatore + history
├── browser.py           # CloakBrowser singleton (Chromium anti-fingerprint)
└── connectors/
    ├── base.py          # BaseConnector ABC (scrape + fetch_film_detail)
    ├── schema_org.py    # SchemaOrgExtractor condiviso (JSON-LD + microdata)
    ├── postmodernissimo.py
    ├── thespace.py      # parametrizzato: Corciano + Terni
    ├── uci.py
    ├── cinema_zenith.py
    ├── nuovo_cinema_castello.py
    ├── cinema_teatro_concordia.py
    └── cinema_metropolis.py
```

**Pattern architetturale:** Strategy + ABC. Ogni cinema è un `BaseConnector` con metodo `scrape(today, dates) -> ScrapeResult`. L'orchestratore (`main.py`) chiama i connettori in sequenza, aggrega i risultati, deduplica, arricchisce con Wikidata e fonde con il run precedente.

**Flusso dati:**

```
Connettori (8) → all_films: list[Film]
                ↓
         _deduplicate_films()         ← match cross-fonte (alias OR fuzzy grezzo OR fuzzy canonico)
                ↓
         enrich_film()                ← Wikidata per ogni film
                ↓
         _merge_films_by_wikidata_id() ← stessa identità Wikidata → stesso film
                ↓
         merge_films()                ← delta con movies.json precedente
                ↓
         output_to_json()             → output/movies.json (scrittura atomica)
```

---

## Modulo config.py

Unica fonte di verità per costanti e path. Non contiene logica.

| Costante | Valore / Descrizione |
|---|---|
| `BASE_DIR` | Directory radice del progetto |
| `OUTPUT_DIR` | `output/` — file prodotti |
| `HISTORY_DIR` | `output/history/` — snapshot giornalieri |
| `CACHE_DIR` | `output/cache/` — cache per-cinema |
| `MOVIES_JSON` | `output/movies.json` |
| `ERRORS_JSON` | `output/errors.json` |
| `WIKIDATA_CACHE` | `.wikidata_cache.json` — cache persistente Wikidata, esclusa dall'immagine Docker (`.dockerignore`) |
| `FILMS_JSON` | `output/films.json` — tabella `films` DB-ready |
| `SHOWINGS_JSON` | `output/showings.json` — tabella `showings` DB-ready |
| `SCRAPER_TZ` | `ZoneInfo("Europe/Rome")` (override con `SCRAPER_TZ` env) |
| `DEFAULT_USER_AGENT` | UA browser-like condiviso tra connettori e healthcheck |
| `REQUEST_TIMEOUT` | 30s |
| `REQUEST_RETRY` | 3 tentativi |
| `RETRY_BACKOFF` | base 2 (esponenziale: 2s, 4s) |
| `SCHEDULE_INTERVAL_HOURS` | 24h |
| `REMOVAL_THRESHOLD_DAYS` | 7 giorni — soglia per marcare "rimosso" |
| `WIKIDATA_ENDPOINT` | `https://query.wikidata.org/sparql` |
| `WIKIDATA_TIMEOUT` | 15s |
| `CLOAKBROWSER_PAGE_TIMEOUT` | 30000ms |

**Funzioni helper:**
- `today_local() -> date` — data odierna nel fuso `Europe/Rome`
- `get_week_dates(ref_date?) -> list[str]` — 8 date ISO da oggi (oggi + 7)

Le directory `output/`, `output/history/`, `output/cache/` vengono create automaticamente all'import di `config.py`.

---

## Modulo models.py

Quattro dataclass che definiscono il modello dati interno.

### `Showing`

Una proiezione di un film in un cinema per una data specifica.

| Campo | Tipo | Descrizione |
|---|---|---|
| `cinema` | str | Nome del cinema |
| `cinema_slug` | str | Slug URL del cinema |
| `date` | str | Data ISO (`YYYY-MM-DD`) |
| `times` | list[str] | Orari (`HH:MM`) |
| `screen` | str\|None | Nome sala / formato (2D, 3D, IMAX…) |
| `source_url` | str\|None | URL pagina del film sul sito del cinema |
| `language` | str\|None | Lingua (ITA, OV…) |
| `session_attributes` | list[str] | Attributi aggiuntivi (e.g. "Dolby Atmos") |
| `display_title` | str\|None | Forma del titolo pubblicata dalla sala (es. il grezzo UCI «Mustang C.A.»); si emette nei JSON solo se differisce dal titolo canonico |

### `Film`

Rappresentazione interna di un film durante il run.

| Campo | Tipo | Descrizione |
|---|---|---|
| `title` | str | Titolo originale (con HTML unescaped) |
| `title_normalized` | str | Titolo normalizzato (lowercase, senza suffissi) |
| `present_in` | list[Showing] | Tutte le proiezioni raccolte |
| `poster` | str\|None | URL poster finale: vale `source_poster` quando esiste, altrimenti il P18 Wikidata |
| `description` | str\|None | Trama, **solo dai siti delle sale** (homepage, pagina film o JSON-LD) |
| `genres` | list[str] | Generi |
| `status` | str | `"in_programmazione"` o `"rimosso"` |
| `history` | list[dict] | Log eventi: `{"date": "YYYY-MM-DD", "action": "added\|updated\|removed"}` |
| `source_poster` | str\|None | Poster dal sito del cinema: ha priorità e viene promosso a `poster` prima di Wikidata |
| `duration` | str\|None | Durata (`"N min"`) |
| `director` | str\|None | Regista |

### `CinemaError`

Errore accumulato durante un run.

```python
@dataclass
class CinemaError:
    cinema: str
    timestamp: str   # ISO datetime
    exception: str   # nome della classe eccezione
    phase: str       # "scrape", "parse_...", "scrape_fallback"
    url: str | None
    detail: str | None
```

Nota: `to_dict()` non emette un campo `"date"` — solo `"timestamp"`.

### `ScrapeResult`

Contenitore restituito da ogni `connector.scrape()`.

```python
@dataclass
class ScrapeResult:
    films: list[Film]
    errors: list[CinemaError]
```

### Funzioni di serializzazione

- `film_to_dict(film) -> dict` — serializza un Film per l'output JSON:
  - chiama `_consolidate_showings()` per raggruppare Showing con stessa (cinema, data, language, screen)
    e aggregare `display_title` (più frequente, a pari merito la prima)
  - emette `display_title` solo se differisce dal titolo canonico del film
  - chiama `normalize_duration()` sulla durata
  - chiama `html.unescape()` su titolo e descrizione
  - chiama `_clean_poster()` per estrarre l'URL reale dai proxy Next.js `/_next/image?url=...`
- `output_to_json(films, errors, city) -> dict` — produce la struttura finale di `movies.json`
- `films_to_json(films) -> dict` — produce `films.json` DB-ready (tabella `films`): id=title_normalized, campi anagrafici, first_seen/last_seen estratti da history
- `showings_to_json(films, date_from, date_to) -> dict` — produce `showings.json` DB-ready (tabella `showings`): film_id FK, cinema_slug FK, date, times JSON array
- `cinemas_to_json(locations) -> dict` — produce `cinemas.json` DB-ready (tabella `cinemas`): slug PK, nome, lat, lon, indirizzo, website, place URL di Google Maps (`maps_place_url`). Il serializer spedisce **tutte** le chiavi di `CINEMA_LOCATIONS` (`{"slug": slug, **data}`): ogni campo nuovo finisce da solo nel JSON, nessuna modifica al serializer serve

---

## Connettori

Tutti estendono `BaseConnector` (ABC in `connectors/base.py`) che impone:
```python
@property def cinema_name(self) -> str
@property def cinema_slug(self) -> str
def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult
def fetch_film_detail(self, film_url: str) -> Optional[dict]
```

Questa pagina descrive i **connettori storici** (PostModernissimo, The Space, UCI). Le sale
basate su **schema.org** (Zenith, Nuovo Cinema Castello, Cinema Teatro Concordia, Cinema
Metropolis, Esperia, Nido dell'Aquila, Méliès, Sant'Angelo, Caporali, Cinema al Ridotto di
Assisi) e The Space Terni usano connettori costruiti sull'estrattore condiviso
`SchemaOrgExtractor`: schede e contratto stanno in [connettori/](connettori/README.md).
L'elenco aggiornato delle sale implementate è in [copertura.md](copertura.md).

### PostModernissimo

**File:** `connectors/postmodernissimo.py`  
**Accesso:** HTML statico + parser RSC (Next.js 13+)  
**Anti-bot:** nessuno

PostModernissimo usa Next.js 13 con React Server Components. Il payload dati è embedded nella pagina HTML come sequenza di chunk:

```html
<script>self.__next_f.push([1,"...payload JSON escaped..."])</script>
```

**Flusso di scraping:**

1. `GET /` — scarica la homepage
2. `_parse_rsc_payload(html)` — estrae il chunk più grande dal pattern `self.__next_f.push([1,"..."])` e lo unescapa (solo `\"` e `\\`)
3. Regex `{"id":N,"title":"...","slug":"...","permalink":"..."}` trova tutti i film nel payload. Un permalink che contiene `/extra/` (route rimossa dal sito, risponde 404) viene **risolto** sul primo permalink `/films/` successivo al match, con lo stesso slug, **dentro lo stesso record** (la ricerca si ferma alla `}` che chiude il record, non a una finestra fissa; se quella `}` cade dentro una stringa il conteggio si chiude in anticipo e la ricerca ripiega sulla vecchia finestra di 3000 caratteri); se la risoluzione fallisce ma lo stesso slug ricompare più avanti come record `/films/`, è la fusione a completare il permalink, altrimenti il record resta senza link e le sue proiezioni escono con `source_url` assente. La risoluzione avviene prima della chiave di deduplica, quindi la voce `/extra/` e la voce `/films/` dello stesso film si fondono in un solo film
4. Per ogni film: `_extract_shows(text, pos)` cerca il blocco `"shows":[...]` entro 5000 caratteri dall'inizio del film; `_extract_details(text, pos)` cerca `"details":{...}` entro 3000 caratteri; `_extract_content(text, pos)` scorre i campi `"content":"..."` nella stessa finestra (si ferma se nel frattempo è iniziata un'altra voce film) e accetta solo un valore che sia una trama: almeno 40 caratteri, con lettere, non un solo importo (`$23`). Un `content` scartato non ferma il film: si ricade sulla pagina di dettaglio
5. `_is_event_stub(movie)` filtra eventi non-film (parole chiave: "ospiti", "rassegna", "concerto", ecc.)
6. Filtra gli show per `target_date_ints` e `opzioni != "noprog"`
7. `_parse_film_cards(soup)` — parser HTML parallelo per poster (da `<img>` nei `<li class="movie-item">`)
8. `_reconcile_with_detail(film)` — per ogni film, fa GET sulla pagina di dettaglio e confronta gli show; se diversi, sostituisce (vince il dettaglio come fonte canonica)
9. Fallback: se RSC restituisce 0 film, usa `_fallback_from_html()` con le card HTML (senza orari)

**Formato date nel payload:** `YYYYMMDD` (intero, non ISO). Conversione: `f"{d[:4]}-{d[4:6]}-{d[6:8]}"`.

**Parsing dettaglio:** `fetch_film_detail(url)` cerca la sinossi in ordine **dal più completo al più debole**: payload RSC della pagina di dettaglio (`content` della voce col giusto slug, con la stessa validazione da trama), poi primo `<p>` in `article, .film-content, .description`, infine `<meta name="description">` — che il CMS tronca a ~100 caratteri a metà parola, quindi è solo l'ultima spiaggia. Un dettaglio irraggiungibile non rompe la run: viene raccolto in `ScrapeResult.errors` (fase `detail`) e il film resta con la descrizione del payload, se presente.

**Finestre di ricerca hardcoded** (nota: possono causare dati incompleti su payload molto grandi):
- `details`: +3000 caratteri dalla posizione del film
- `shows index`: +5000 caratteri
- `shows array`: +20000 caratteri dall'inizio dell'array

### The Space Cinema Corciano

**File:** `connectors/thespace.py` (ripiego CineMap in `connectors/cinemap.py`)  
**Accesso:** API REST proprietaria con OAuth2 `client_credentials`  
**Fallback:** ripiego CineMap (schema.org) se l'API risponde 403, poi CloakBrowser

**Autenticazione:** POST `{API_BASE}/auth/token` con body `{}` (JSON vuoto). Il token non è presente nella risposta — la sessione `requests.Session` mantiene i cookie impostati dal server. Non c'è un campo `access_token` da estrarre.

**URL API:**
- Films: `{API_BASE}/showings/cinemas/1027/films?showingDate={date}&includesSession=true&includeSessionAttributes=true`
- Auth: `{API_BASE}/auth/token`

**Struttura risposta:** `data["result"]` o `data["films"]` → lista film. Per ogni film:
- `filmTitle` o `title` → titolo
- `posterImageSrc` o `panelImageUrl` → poster
- `synopsisShort` o `synopsis` → descrizione
- `runningTime` → durata (minuti, intero)
- `genres` → lista stringa o lista dict con `"name"`
- `director` → regista (stringa diretta)
- `showingGroups` → lista di oggetti con `"date"` (ISO/Z), `"sessions"` con `"startTime"` (ISO/Z), `"screenName"`, `"attributes"` (lista con `"attributeType": "Language"`)

**Parsing date:** le date arrivano in formato ISO con timezone Z; vengono convertite con `dt.fromisoformat(str(d).replace("Z", "+00:00"))`.

**Fallback CineMap:** quando l'API risponde `403` (Cloudflare interpone una managed challenge agli IP datacenter, quindi in produzione l'API è inaccessibile) il connettore chiama `scrape_cinemap` su `https://www.cinemap.it/{citta}/cinema/thespace-{citta}`, che pubblica le stesse sessioni come `schema.org/ScreeningEvent` in JSON-LD. Due richieste per cinema (pagina "oggi" + vista settimanale), più un'eventuale richiesta per ogni giorno che la vista settimanale non copre; `startDate` è UTC e va convertito in Europe/Rome (`16:45Z` → `17:45`); `inLanguage` diventa `language` (`it` → nessuna etichetta, `en` → `VERSIONE ORIGINALE`); `workPresented.@id` è la scheda film su CineMap e diventa `source_url`, mentre `offers.url` (la prenotazione ufficiale The Space) resta solo come ripiego. Dopo aver costruito i film, `enrich_films_with_movie_pages` legge **la pagina film di CineMap** per ogni `source_url` che sia una scheda CineMap (host `cinemap.it`; gli URL di prenotazione The Space non vengono interrogati): dal nodo `Movie` del JSON-LD arrivano poster TMDb, trama, generi, regia, durata e anno. Una richiesta per slug, con cache di modulo condivisa fra Terni e Corciano (la pagina film è la stessa, cambia solo il segmento città); una pagina rotta è non fatale (warning e film senza quei campi). Le schede film sono distanziate di 0,6 s e sul 403 intermittente di Cloudflare si riprova una volta dopo 3 s: senza questa pausa la raffica di richieste fa fallire l'arricchimento in produzione (verificato il 2026-11-30 dalla macchina Fly). Resta `screenName` assente: `Showing.screen` è `None`.

**Fallback browser:** `_scrape_via_browser(today)` usa CloakBrowser per aprire `{BASE_URL}/cinema/corciano/al-cinema` e parsare le card HTML con selettori generici. Recupera solo titolo, poster e orari (senza dettagli).

**`fetch_film_detail`:** GET sulla pagina HTML del film, cerca `[data-test*='synopsis'], .synopsis, .film-description`. Se fallisce → CloakBrowser.

### UCI Cinemas Perugia

**File:** `connectors/uci.py`  
**Accesso:** API Cloud Run non documentata  
**Motivo:** il sito `ucicinemas.it` è protetto da Cloudflare WAF; il backend Cloud Run non lo è

**URL API:**
```
https://myuci---uci-backend-production-nfluwp7wga-oc.a.run.app/api/theatres/uci-cinemas-perugia/programming/{date}
```

**Struttura risposta:** `data["data"]` → lista film. Per ogni film:
- `title` → titolo mostrato: `Film.title` è senza il suffisso di sala «C.A.» (`strip_c_a_suffix`), mentre lo showing conserva il titolo grezzo dell'API in `Showing.display_title`, che è la forma che la sala pubblica (es. «Mustang C.A.») ed è l'unica a finire in `display_title`; i JSON lo emettono solo se differisce dal canonico
- `slug` → usato per costruire `detail_url`
- `poster` o `top_image` → poster (verificato che inizi con `http`)
- `genres` → lista dict con `"name"` o lista stringa
- `description` → HTML grezzo: i blocchi diventano paragrafi separati da riga vuota, si tolgono l'etichetta «CONTENUTO ALTERNATIVO» e la coda «Si ricorda che il film inizia circa 25 minuti…», poi si rimuovono i tag
- `not_today: true` → film nel catalogo ma senza proiezioni **nella data richiesta** → si salta solo quella data (il film viene rivalutato alla data successiva); non va confuso con «film non in programmazione» in assoluto
- `screens` → struttura annidata: `[{formato: [{language, screen, performances: [{day, actual_start_at}]}]}]`

**Campi NON presenti nell'API UCI:** `director`, `duration`. Li porta la **pagina film** (`https://ucicinemas.it/film/<slug>/`) in un nodo JSON-LD `Movie`: `duration` ISO (`PT*`) e `director` (stringa o oggetto con `name`). `_complete_from_detail` la chiede una volta per slug e riempie solo i campi ancora vuoti; un errore di rete o di parsing è non fatale (warning, campi `None`). Wikidata resta l'ultima riserva per i buchi.

**`fetch_film_detail`:** stub che restituisce `None`: l'arricchimento vive dentro `_parse_programming_movie`, non nel contratto `fetch_film_detail`.

---

## Helpers condivisi

Per evitare duplicazione tra i connettori, alcuni helper sono centralizzati:

### `DEFAULT_USER_AGENT` (in `config.py`)

Stringa User-Agent browser-like usata da:
- `PostModernissimoConnector` (header `requests.Session`)
- `TheSpaceConnector` (sia API che fallback CloakBrowser)
- `UCIConnector` (chiamate all'API Cloud Run)
- `healthcheck.py` (ping endpoint)

Centralizzare l'UA in un'unica costante semplifica l'aggiornamento (e.g. quando un sito inizia a bloccare versioni Chrome vecchie) e garantisce coerenza tra connettori e healthcheck.

### `make_error(cinema, exc, phase, url=None, detail=None) -> CinemaError` (in `errors.py`)

Factory che costruisce un `CinemaError` riempiendo automaticamente `timestamp` (ISO now nel fuso `SCRAPER_TZ`) ed `exception` (nome della classe dell'eccezione).

```python
# Prima (duplicato in ogni connettore):
errors.append(CinemaError(
    cinema=self.cinema_name,
    timestamp=datetime.now(SCRAPER_TZ).isoformat(),
    exception=type(exc).__name__,
    phase="scrape",
    url=url,
    detail=str(exc),
))

# Dopo:
errors.append(make_error(self.cinema_name, exc, "scrape", url=url, detail=str(exc)))
```

Tutti i connettori usano `make_error` (7 moduli: i 3 storici + i 4 basati su `SchemaOrgExtractor`).

### `normalize_genres(raw) -> list[str]` (in `normalizer.py`)

Normalizza il campo `genres` proveniente dalle API in `list[str]`. Le API restituiscono formati eterogenei:

| Input | Output |
|---|---|
| `None` | `[]` |
| `"Drama"` | `["Drama"]` |
| `["Drama", "Thriller"]` | `["Drama", "Thriller"]` |
| `[{"name": "Drama"}, {"name": "Thriller"}]` | `["Drama", "Thriller"]` |
| `[{"name": ""}, "  Drama  "]` | `["Drama"]` (skip vuoti, strip whitespace) |

Usato da `TheSpaceConnector` (API restituisce talvolta lista stringhe, talvolta lista dict) e `UCIConnector` (lista dict con chiave `"name"`).

### Trama dalle pagine film (`is_weak_synopsis`, `fill_synopses_from_film_pages`, `extract_synopsis_from_html`)

Le homepage di Zenith, Nuovo Cinema Castello e Concordia portano al più un one-liner, a volte
una meta description troncata: non sono trame. Il connettore, dopo il filtro per data, chiama
`fill_synopses_from_film_pages` (`base.py`) che per ogni film con trama **debole** legge **la
pagina film** indicata dal primo `source_url` (una richiesta per film che ne ha bisogno).

Una trama è debole se è vuota, più corta di 150 caratteri (`MIN_SYNOPSIS_CHARS`), si chiude con i
puntini di sospensione o è un one-liner («film del 2026…», «film diretto da…»). La pagina si legge
in ordine di preferenza: primo `<p>` dentro `article`, poi `og:description`, infine la meta
description. Una pagina che non risponde è non fatale: warning nei log e, se il connettore passa
`errors`, una voce in `ScrapeResult.errors` con fase `detail`. La trama nuova sostituisce quella
debole solo se `pick_fuller_description` la preferisce (non troncata, poi più lunga).

`extract_synopsis_from_html` in `schema_org.py` è la funzione pura usata dal helper: riceve l'HTML
già scaricato e non fa I/O.

### Canarino delle fonti (`source_canary.py`, `canary.py`)

Il canarino ha due livelli, come deciso dal brief (decisione 3): uno offline che gira in CI e uno
live che si lancia a mano.

- **Offline (`source_canary.py`)** - `CANARY_SOURCES` ha una voce per ciascuna delle 30 sale coperte di
  `CINEMA_LOCATIONS`, con l'URL che il connettore legge davvero, un marcatore strutturale e la
  cadenza attesa (`SOURCE_CADENCE`). Dove il repository ha una fixture, `test_source_canary.py`
  riesegue il parser della sala e confronta il conteggio atteso; PostModernissimo e UCI restano a
  solo marcatore (decisione 16). Nessuna rete: un conteggio a zero con struttura intatta è sano.
- **Live (`canary.py`)** — raggruppa le sale per URL risolto (Clarici Politeama e Supercinema
  condividono `movies.json`; UCI sostituisce `{date}` con `today_local()`), fa **una GET per URL
  unico** con `retry_request` e lo User-Agent del progetto, poi cerca il marcatore nel corpo. Un
  2xx con marcatore è struttura sana; un 2xx senza marcatore è **struttura rotta**; una GET
  fallita (eccezione, timeout, 4xx/5xx, 403 Cloudflare) è **non valutabile** con il motivo: un
  sito che non risponde non è una struttura rotta. In parallelo legge `silence_days()` sulla
  history: `None` (history più corta di `SOURCE_SILENCE_DAYS`) è «non valutabile», `0..14` è sano,
  oltre la soglia è «mute da N giorni».
- **Exit code** — `1` solo per struttura rotta o per una sala `settimanale` muta oltre
  `SOURCE_SILENCE_DAYS`; le sale `occasionale`, la history corta e le fonti non valutabili escono
  `0`. Il comando è `make canary` (`python -m scraper.canary`), con `--history-dir` opzionale.

---

## Modulo normalizer.py

### `normalize_title(title: str) -> str`

Pipeline di normalizzazione applicata ai titoli per il confronto cross-cinema:

1. Strip spazi
2. Conversione smart quotes (`'`, `'`, `"`, `"`, `–`, `—`) in equivalenti ASCII
3. Rimozione suffissi tecnici (fino a 3 volte): `3D`, `IMAX`, `HFR`, `4DX`, `ScreenX`, `Dolby Atmos`, `OV`, `VOST`, `Sub ITA`, `F&S`, ecc.
4. Rimozione suffissi riedizione: `4K (RIED. 2024) C.A.`
5. Rimozione anno: `(2023)`, `[2023]`
6. Rimozione `C.A.` finale
7. Rimozione parola `AND`
8. Rimozione prefissi franchise: `STAR WARS:`, `MARVEL'S`, `DC`, `PIXAR`, `Disney`, `THE`, `IL`, `LA`
9. Collasso spazi multipli
10. Strip di punteggiatura finale

Le cifre finali **restano**: un numero finale è parte del titolo — «Amori e incantesimi 2» non è «Amori e incantesimi», è il suo sequel (l'`id` nei JSON cambia di conseguenza). Per lo stesso motivo restano i numeri romani finali («Rocky II»). Gli anni li toglie il punto 5.

La guardia anti-sequel di `fuzzy_match` usa `_ROMAN_NUM_SUFFIX` sul titolo normalizzato: il pattern è case-sensitive di proposito, perché sulle chiavi minuscole la «x» di «matrix» o la «i» di «taxi» sarebbero indistinguibili da un numero romano.

### `title_key(title: str) -> str`

`normalize_title` → lowercase → rimozione non-alfanumerici → rimozione spazi. Usato come chiave di lookup nei dict.

### `fuzzy_match(a: str, b: str) -> bool`

1. Se `title_key(a) == title_key(b)` → True
2. Se una chiave è l'altra più le cifre finali («Amori e incantesimi 2» vs «Amori e incantesimi») → **False**: è il sequel numerato, non un refuso
3. Se una chiave è l'altra più una coda di sequel romana o marcata → **False**: numero romano diretto («Rocky II» vs «Rocky») oppure `part`/`parte`/`capitolo`/`episodio`/`chapter`/`episode` seguito da numero arabo, numero romano o parola inglese da one a ten («Dune Part Two» vs «Dune», «Il Padrino Parte II» vs «Il Padrino»). La coda si toglie sul titolo normalizzato e il confronto è sulla chiave, quindi scatta solo quando la differenza è esattamente quella coda: refusi e contenimenti legittimi non vengono toccati
4. Se uno è sottostringa dell'altro → True
5. Se entrambe le chiavi hanno almeno 5 caratteri e la distanza di Levenshtein ≤ max(2, len(ka)//4) → True. Sotto i 5 caratteri la distanza non si applica: due sostituzioni su una chiave corta sono due titoli diversi, non un refuso («HOME»/«Hexe»)

Per la fusione cross-cinema `fuzzy_match` non si chiama direttamente: il giudice è
`match_cross_source` di `title_aliases.py` (vedi [`_deduplicate_films`](#_deduplicate_filmsfilms---listfilm)).

### `normalize_duration(duration: str | None) -> str | None`

Normalizza qualsiasi formato di durata a `"N min"`:
- `HH:MM` o `HH:MM:SS` → conversione in minuti
- `Nh Mm` → N*60+M
- Fallback: primo numero trovato nella stringa

---

## Modulo metadata.py — Wikidata enrichment

**Scopo:** arricchire ogni `Film` con poster, regista, durata, titolo originale, **anno di pubblicazione, wikidata_id** se non già presenti dal connettore. **La trama non viene da Wikidata**: arriva solo dai siti delle sale.

### Strategia

1. Promuove `source_poster` a `poster` se `poster` è vuoto (il poster della sala vince su Wikidata)
2. Controlla se `poster`, `director` e `duration` sono già presenti — in tal caso, skip
3. Cerca nella cache in-memory (`_cache: dict[str, dict]`) con chiave `normalize_title(title).lower()` — la chiave resta quella del titolo originale
4. Se non in cache, chiama `_search_fuzzy(title)` → API `wbsearchentities` di Wikidata; se il titolo intero non trova l'entità, riprova con la variante senza coda di riedizione (`- N° anniversario` / `20MO ANNIVERSARIO`, `(RIED. …)`, `4K`). La variante si cerca solo se differisce dal titolo intero; l'eventuale hit si salva sotto la chiave originale
5. Per ogni risultato, controlla se la descrizione contiene "film" o "movie"
6. Se trovato, chiama `_fetch_entity_details(entity_id)` → `EntityData/{id}.json`
7. **Estrae dalla entity Wikidata**:
   - `P18` (immagine) → `poster` (URL Commons) **solo se il nome file parla di poster/locandina/manifesto** (`_is_poster_filename`); un P18 che è una foto del cast o del festival viene scartato
   - `P57` (regista) → `director` (con secondo lookup per risolvere il nome)
   - `P2047` (durata) → `duration` ("109 min")
   - `P577` (data pubblicazione) → `year` (int, primi 4 char del `time` field)
   - `entity_id` stesso → `wikidata_id` (es. `"Q97154362"`)
   - `labels.it` / `labels.en` → `title`, `original_title`
8. Salva in cache e su disco (`.wikidata_cache.json`, formato v2 `{"version": 2, "entries": {…}}`)

### Meccanismi di protezione

| Meccanismo | Valore | Descrizione |
|---|---|---|
| Rate limit interval | 5s | Pausa minima tra query SPARQL |
| Circuit breaker | 3 fallimenti consecutivi | Sospende tutte le query fino al run successivo |
| Rate limit 429 | Header `Retry-After` | Backoff adattivo |
| Pausa post-ricerca | 2s | Sleep dopo ogni ricerca con successo |

**Nota:** il campo `"genres"` non viene mai popolato da Wikidata — `_fetch_entity_details` non estrae questo dato. Wikidata arricchisce: poster (solo se è una locandina), regista, durata, titolo originale, anno, wikidata_id.

**Copertura effettiva** (misura storica al 2026-07-02 su 19 film dei 3 cinema di allora; da rimisurare):
- `poster`: 100% (oggi però solo se il P18 è una locandina)
- `director`: 95%
- `runtime_minutes` (dopo parsing "X min"): 74%
- `genres`: 69% (viene dai connettori, non da Wikidata)
- **`year`, `wikidata_id`**: **37%** — molti film di nicchia (uscite piccole, sale d'essai) non sono su Wikidata → limite della fonte, non fixabile senza altra API.

**Nota:** la risoluzione del regista (P57) esegue un secondo `_fetch_entity_details(director_id)` che bypassa il rate limiter di `_sparql_query` (usa direttamente `requests.get`). Questo è accettabile dato che l'endpoint `/wiki/Special:EntityData/` è distinto da SPARQL.

### Cache negativa e formato v2

Il file `.wikidata_cache.json` è versionato: `{"version": 2, "entries": {chiave: dettaglio}}`. Un titolo assente da Wikidata viene registrato in `entries` con la sentinella `__NOT_FOUND__`: la run successiva lo ritrova e non ripete né la ricerca né lo sleep. La distinzione fra «cercato e non trovato» (sentinella) e «mai cercato» (chiave assente) è ciò che rende la cache negativa sicura da riusare.

Alla lettura di un file v1 (dict piatto chiave → dettaglio o `__NOT_FOUND__`) i hit vengono conservati e i miss scartati: un titolo che prima non agganciava l'entità viene ricercato una volta con la nuova forma della query (titolo intero, poi variante senza coda di riedizione) e poi torna in cache. La riscrittura in v2 avviene al primo salvataggio, senza cancellare il file a mano.

---

## Modulo delta.py — Merge e storico

### `merge_films(new_films, previous_data, today) -> list[Film]`

Fonde i risultati del run corrente con quelli del run precedente per mantenere la continuità dello storico.

**Logica per film presenti nel run corrente:**
- Se già presente nel precedente (`title_key` match): preserva `history`, aggiunge `"updated"` se gli orari sono cambiati
- Se nuovo: inizializza `history` con `{"date": today, "action": "added"}`
- Preserva poster e description dal precedente se mancanti nel nuovo

**Logica per film assenti dal run corrente (erano nel precedente):**
- Se già marcato `"rimosso"` e sono passati >14 giorni dall'ultima rimozione: **purge** (eliminato permanentemente)
- Se già marcato `"rimosso"`: mantenuto nello stato rimosso
- Se era `"in_programmazione"` e l'ultimo orario è >7 giorni fa: marcato `"rimosso"` con evento in history
- Se era `"in_programmazione"` e l'ultimo orario è ≤7 giorni fa: stato limbo — `present_in=[]`, aggiunge `"removed"` in history se non già presente

**Filtro finale:**
```python
return [f for f in merged if f.status != "rimosso" and any(s.times for s in f.present_in)]
```
I film con `status="rimosso"` e i film con `present_in=[]` (grace period) vengono esclusi dall'output. Il contatore `removed` viene loggato prima del filtro per visibilità.

### `_showings_changed(old, new) -> bool`

Confronta due liste di showing tramite chiavi ordinate `cinema_slug:date:HH:MM,HH:MM,...`. Restituisce `True` se la firma è diversa.

### `save_snapshot(today)` / `load_previous_movies()`

- `save_snapshot`: copia `movies.json` in `output/history/movies_{today}.json` dopo ogni run
- `load_previous_movies`: carica `movies.json` esistente e restituisce `data["films"]`

---

## Modulo errors.py

Gestisce il file `output/errors.json` in modo accumulativo.

**Struttura `errors.json`:**
```json
{
  "errors": [
    {"cinema": "...", "timestamp": "...", "exception": "...", "phase": "...", "url": null, "detail": "..."}
  ],
  "last_error_date": "YYYY-MM-DD",
  "last_error_timestamp": "...",
  "last_clean_date": "YYYY-MM-DD"
}
```

**Comportamento:**
- Se ci sono errori: aggiunge al file esistente, rimuovendo prima gli errori già presenti per `today` (pulizia idempotente)
- Se non ci sono errori: rimuove gli errori di `today` e scrive `last_clean_date`

**Nota:** la pulizia usa `e.get("timestamp", "").startswith(today)` come condizione efficace; `e.get("date") == today` è redundante perché `to_dict()` non emette mai un campo `"date"`.

---

## Modulo browser.py — CloakBrowser fallback

**Scopo:** fornire un browser Chromium con anti-fingerprint per aggirare le protezioni dei siti web quando le API REST non sono disponibili.

**Pattern singleton:** `_browser_instance` globale — il browser viene lanciato una volta e riutilizzato per tutta la durata del run.

**Interfaccia pubblica:**
- `get_browser()` — restituisce il browser esistente o ne lancia uno nuovo
- `new_page(browser?)` — crea una nuova pagina con timeout configurato
- `close_browser()` — chiude il browser al termine del run
- `fetch_page_html(url, wait_for?, timeout?) -> str` — naviga all'URL, aspetta il selettore CSS, restituisce l'HTML della pagina

**Health check problematico:** `get_browser()` verifica se il browser è ancora vivo chiamando `_browser_instance.new_page()`. Questa pagina non viene mai chiusa — resource leak su ogni chiamata a `get_browser()` quando il browser è già aperto.

**Configurazione:**
- `CLOAKBROWSER_HEADLESS`: env var (default `true`)
- `CLOAKBROWSER_FINGERPRINT_SEED`: env var (default `42069`)
- `CLOAKBROWSER_PAGE_TIMEOUT`: 30000ms (hardcoded in config.py)

---

## Modulo main.py — Orchestrazione

### `run_scraper()`

Flusso principale:

1. Calcola `today` e `week_dates`
2. Chiede i connettori al registro (`connectors_for(region, chain)`): `main.py` non
   contiene più la lista delle 26 istanze. `--list` stampa le sale selezionate senza rete;
   `--only-region` e `--only-chain` filtrano; `--budget-seconds` impone il tetto di tempo.
   Una selezione vuota (filtro senza sale o registro illeggibile) esce 1 prima di avviare la
   run: nessun file di stato o di output viene creato.
3. Chiama `connector.scrape(today, week_dates)` per tutti i connettori in sequenza. Ogni
   richiesta passa da `http.retry_request`, che applica il rate limit condiviso di **1
   richiesta al secondo per host** (`HostRateLimiter`).
4. Dopo ogni sala scrive il risultato e lo stato in `output/.run/` (checkpoint atomico). Una
   run interrotta riparte dalle sale mancanti; un budget scaduto scrive lo stato parziale e
   **non** tocca i quattro JSON finali. Una run filtrata per regione o catena è **parziale**:
   scrive i quattro JSON in `output/.run/partial/` (cartella svuotata a ogni run), lascia
   intatti i finali, non aggiorna `history/` né `errors.json` e chiude lo stato con
   `reason: "partial"`.
5. Per connettori falliti: attende `SCRAPER_RETRY_DELAY` secondi (default 300s) e riprova una
   volta. L'attesa non supera mai il budget residuo: a budget esaurito salta il retry e chiude
   con `budget_exhausted`.
6. Per connettori falliti al retry: carica cache dal file `output/cache/{slug}.json` come fallback
7. `_deduplicate_films(all_films)` — match cross-fonte (`match_cross_source`: alias OR fuzzy grezzo OR fuzzy canonico) sui titoli grezzi, raggruppamento transitivo, merge `present_in`
8. `enrich_film(film)` per ogni film — Wikidata (con try/except per continuare in caso di errore)
9. `_merge_films_by_wikidata_id(all_films)` — seconda fusione, per identità Wikidata (dopo l'arricchimento: prima `wikidata_id` non esiste ancora)
10. `merge_films(all_films, previous_data, today)` — delta con run precedente
11. Scrittura atomica (4 file) in `output/` — in `output/.run/partial/` per una run filtrata:
    - `movies.json` — stato interno completo con `history[]` e `present_in[]`
    - `films.json` — tabella `films` DB-ready (solo film `in_programmazione`)
    - `showings.json` — tabella `showings` DB-ready
    - `cinemas.json` — tabella `cinemas` DB-ready
12. `save_snapshot(today)` — snapshot giornaliero (solo run completa)
13. `write_errors(all_errors, today)` — aggiorna errors.json (solo run completa)
14. `close_browser()` — cleanup CloakBrowser

**Checkpoint e ripresa.** `output/.run/state.json` dichiara data, `complete`, motivo
(`budget`, `partial` o null), sale completate e mancanti; `output/.run/results/<slug>.json` contiene
film ed errori definitivi della sala. Una seconda invocazione dello stesso giorno riprende
solo una run incompleta: se `complete` è `true` riparte da zero. Una sala già fatta non si
riesegue, una sala fallita ha il suo checkpoint con `failed: true`. La cache di ieri non
conta come fonte fresca; un checkpoint fresco di oggi sì.

**Ritorno ed exit code.** `run_scraper()` restituisce
`ScrapeSummary(active_films, fresh_sources, budget_exhausted, partial)`.
`run_exit_code()` traduce il riepilogo nel codice del processo: **0** per la run fermata dal
budget, anche se filtrata; **1** per una run filtrata (`partial`), anche se ha prodotto film;
**1** se non resta
nessun film attivo **oppure** nessuna fonte ha prodotto film freschi (cache e delta non contano).
`main()` passa il codice a `sys.exit`; il job di produzione usa l'exit code per decidere se
seedare. Una run filtrata esce 1 proprio perché il job non deve seedare: i quattro JSON finali
restano quelli dell'ultima run completa.

### `_deduplicate_films(films) -> list[Film]`

**Prima fusione** (dentro la run, prima di Wikidata): raggruppa i film con lo stesso titolo provenienti da cinema diversi. «Sono lo stesso film?» ha un solo giudice, `match_cross_source(a, b)` di `title_aliases.py`, applicato ai titoli **grezzi** dei Film (`title_normalized`). Tre prove, in **OR** — mai in sequenza: la canonizzazione *sostituirebbe* il titolo e perderebbe la forma lunga, che è l'unica che contiene la forma breve (difetto del 2026-09-25):

1. stesso titolo canonico (`canonical_title`): è l'uguaglianza curata dell'alias, l'unica che unisce forme che nessuna regola di stringa avvicinerebbe;
2. `fuzzy_match` sulle forme grezze: il contenimento unisce «Cars - Motori Ruggenti» a «CARS - MOTORI RUGGENTI - 20MO ANNIVERSARIO», ma la guardia anti-sequel (cifre arabe finali, numeri romani, marcatori `part`/`parte`/`capitolo`/`episodio`/`chapter`/`episode` più numero) impedisce di fondere un seguito col primo film;
3. `fuzzy_match` sulle forme canoniche: la tolleranza ai refusi vale anche dopo l'alias.

Il raggruppamento è la **chiusura transitiva** del match: se A~B e B~C, anche A e C finiscono nella stessa scheda. Confrontare ogni film solo col primo risultato già presente dava 1 o 2 schede a seconda dell'ordine in cui arrivano i connettori. Gruppi e membri restano nell'ordine di arrivo; il fuso si costruisce con `_fuse_group`.

*Esempio — le tre scritture della riedizione del 20° anniversario di* Cars*:* The Space la chiama «CARS - MOTORI RUGGENTI - 20MO ANNIVERSARIO», Metropolis «Cars – 20esimo anniversario» (le due forme non si somigliano: le unisce l'alias), UCI e Nuovo Cinema Castello «Cars - Motori Ruggenti» (contenuto nella forma lunga, **non** in quella di Metropolis: è la transitività a chiudere il gruppo). Risultato: una scheda sola con tutti gli showings.

### `_merge_films_by_wikidata_id(films) -> list[Film]`

**Seconda fusione** (dopo l'arricchimento): unisce i film con lo stesso `wikidata_id` **non nullo**. Solo uguaglianza di identità, mai fuzzy_match (nessuna sorpresa); i film senza `wikidata_id` restano separati; ogni fusione è loggata (`Fusi per wikidata_id …`). È la fusione per identità, non per somiglianza: due varianti di titolo dello stesso film che Wikidata riconosce sono un solo film. Elimina alla radice anche il rischio di `IntegrityError` su `UNIQUE(wikidata_id)` al seed del backend. Idempotente, non modifica l'input.

### `_choose_master_title(titles) -> str` e `_fuse_group(group) -> Film`

Il titolo del film fuso è la **prima forma non "urlata"** del gruppo (se sono tutte maiuscole, il primo incontrato): la scelta non dipende dall'ordine dei connettori, e per un alias noto vale il titolo canonico. `_fuse_group` fonde un gruppo già riconosciuto in un **Film nuovo** (primo da base, gli altri cedono `present_in`, `history` e i metadati mancanti): l'input non viene modificato.

### Titolo per sala (`display_title`)

Ogni `Showing` porta la forma pubblicata dalla sua sala in `display_title`. La fusione (`_deduplicate_films` e `_merge_films_by_wikidata_id`, entrambe via `_fuse_group`) stampa la forma del membro **prima** di scegliere il titolo del gruppo e non sovrascrive un valore già presente (il grezzo «C.A.» di UCI). I film singoli adottano il proprio titolo, che a serializzazione coincide col canonico. `_consolidate_showings` aggrega le forme di una riga con «la più frequente, a pari merito la prima» ed emette il campo solo se differisce da `Film.title`: se due forme dello stesso film nello stesso giorno e sala non sono rappresentabili entrambe, la riga ne conserva una (limite dichiarato).

### Cache per-cinema

- **Salvataggio:** dopo ogni scrape riuscito → `output/cache/{slug}.json`
- **Caricamento:** solo come fallback quando il connettore fallisce entrambi i tentativi
- I dati in cache possono essere del giorno precedente — gli orari potrebbero non corrispondere alla data corrente

---

## Modello dati output

La pipeline produce 4 file in `output/`. I 3 DB-ready mappano 1:1 alle tabelle del backend.

### `output/movies.json` — stato interno

```json
{
  "generated_at": "2026-06-24T10:00:00.000000",
  "city": "Perugia",
  "films": [
    {
      "title": "Nome Film",
      "title_normalized": "nome film",
      "poster": "https://...",
      "description": "Trama",
      "genres": ["Drama"],
      "status": "in_programmazione",
      "director": "Nome Regista",
      "duration": "120 min",
      "present_in": [
        {
          "cinema": "UCI Cinemas Perugia",
          "cinema_slug": "uci-perugia",
          "date": "2026-06-24",
          "times": ["18:00", "20:30"],
          "screen": "2D",
          "language": "ITA",
          "display_title": "Nome Film C.A."
        }
      ],
      "history": [
        {"date": "2026-06-20", "action": "added"}
      ]
    }
  ],
  "errors": []
}
```

Usato come stato tra un run e il successivo (delta). Non destinato al backend.

### `output/films.json` — tabella `films` DB-ready

```json
{
  "generated_at": "...",
  "films": [
    {
      "id": "nome-film",
      "title": "Nome Film",
      "title_normalized": "nome film",
      "original_title": "Original Title",
      "poster": "https://...",
      "description": "Trama",
      "genres": ["Drama"],
      "director": "Nome Regista",
      "duration": "120 min",
      "status": "in_programmazione",
      "first_seen": "2026-06-20",
      "last_seen": "2026-06-24"
    }
  ]
}
```

Solo film con `status="in_programmazione"`. `first_seen`/`last_seen` estratti da `history[]`.

### `output/showings.json` — tabella `showings` DB-ready

```json
{
  "generated_at": "...",
  "date_from": "2026-06-24",
  "date_to": "2026-07-01",
  "showings": [
    {
      "film_id": "nome-film",
      "cinema_slug": "uci-perugia",
      "date": "2026-06-24",
      "times": ["18:00", "20:30"],
      "screen": "2D",
      "language": "ITA",
      "display_title": "Nome Film C.A."
    }
  ]
}
```

Una riga per combinazione (film, cinema, data). `film_id` FK→`films.id`, `cinema_slug` FK→`cinemas.slug`.
`display_title` è opzionale: c'è solo quando la forma della sala differisce dal titolo canonico del film.

### `output/cinemas.json` — tabella `cinemas` DB-ready

```json
{
  "generated_at": "...",
  "cinemas": [
    {
      "slug": "uci-perugia",
      "name": "UCI Cinemas Perugia",
      "address": "Via Corcianese 200, 06073 Corciano PG",
      "city": "Corciano",
      "region": "Umbria",
      "lat": 43.0745,
      "lon": 12.2891,
      "website": "https://ucicinemas.it",
      "maps_place_url": "https://www.google.com/maps/place/UCI+Cinemas+Perugia/@43.0964489,12.3554245,17z/data=!3m1!4b1!4m6!3m5!1s0x132ea0b98aff92ed:0x3fb73a068f3414bd!8m2!3d43.0964489!4d12.3554245!16s%2Fg%2F1td2q6pc"
    }
  ]
}
```

Il campo `maps_place_url` è la place URL di Google Maps del luogo salvato, **raccolta a mano**
(su Maps si apre il luogo e si prende l'URL risolto, senza i parametri di sessione `hl`/`entry`/
`g_ep`, che scadono). Serve all'app per aprire la scheda del luogo — nome, foto, recensioni, orari —
invece del pin di coordinate. Niente Places API di Google (chiave, costi, privacy): 26 cinema
manuali curati a mano bastano ed è il dato "giusto"; le 4 sale di piattaforma non hanno la
place URL (campo opzionale). `validate_output.py` segnala un **warning** se un
cinema non ce l'ha (il campo è opzionale) e un **errore** se una URL presente è malformata (non
è `https://www.google.com/maps/place/…`: manderebbe l'utente da una parte sbagliata di Maps).

Il sorgente è `CINEMA_LOCATIONS` in `config.py` (derivato da `MANUAL_CINEMA_LOCATIONS` +
registro): slug, nome, indirizzo, city, region, province, lat, lon, website, maps_place_url.
La serializzazione `cinemas_to_json` non filtra le chiavi, quindi ogni campo del dizionario
finisce nel JSON. `province` è obbligatoria in `cinemas.json` per le sale coperte (nome
esteso, dal registro o dal manuale) e `validate_output.py` la tratta come errore critico se
manca.

**Campi nullable:** `poster`, `description`, `director`, `duration`, `genres` (può essere `null`), `screen`, `language`, `source_url`, `session_attributes`, `display_title`.

**Campi assenti:**
- `rating` — **decisione consapevole**: TMDb vieta l'uso commerciale senza licenza; OMDb vieta anch'esso l'uso commerciale; Wikidata non ha copertura affidabile per i film recenti. Campo scartato definitivamente.
- `price` — **decisione consapevole**: scartato. PostMod ha prezzo fisso ma The Space e UCI richiederebbero scraping aggiuntivo fragile.
- `original_title` — **implementato via Wikidata** (label EN quando differisce dal label IT). Null se Wikidata non ha il film.
- `language` su PostModernissimo showings — **non disponibile**: il payload RSC non espone la lingua per spettacolo. Limitazione del sito, non aggirabile senza scraping ulteriore.

**Fonte dei campi per cinema:**

| Campo | PostModernissimo | The Space | UCI |
|---|---|---|---|
| title | RSC payload | API `filmTitle` | API `title`, senza «C.A.» (il grezzo resta in `Showing.display_title`) |
| poster | HTML cards + RSC details | API `posterImageSrc`; CineMap pagina film | API `poster` / `top_image` |
| description | RSC `content` valido, altrimenti `fetch_film_detail` | API `synopsisShort`; CineMap pagina film | API `description` (HTML → paragrafi) |
| genres | RSC `details.genere` | API `genres`; CineMap pagina film | API `genres` |
| director | RSC `details.regia` | API `director`; CineMap pagina film | pagina film (JSON-LD `Movie`) |
| duration | RSC `details.durata` | API `runningTime`; CineMap pagina film | pagina film (JSON-LD `Movie`) |
| language | — | API `attributes[Language]` | API `language.name` |
| screen | — | API `screenName` | API `screens` (formato chiave) |

Zenith, Nuovo Cinema Castello e Concordia (schema.org) seguono la tabella di
[connettori/README.md](connettori/README.md): la trama viene dalla pagina film quando l'homepage
ne porta solo una debole.

---

## Flusso completo di un run

```
main.run_scraper()
│
├── PostModernissimoConnector.scrape(today, week_dates)
│   ├── GET postmodernissimo.com                    [_retry_get]
│   ├── _parse_rsc_payload(html)                   [regex + JSON.parse]
│   ├── _parse_film_cards(soup)                    [BeautifulSoup]
│   └── per ogni film: _reconcile_with_detail()    [GET pagina dettaglio]
│
├── TheSpaceConnector.scrape(today, week_dates)
│   ├── POST auth/token                            [OAuth2 no-token]
│   ├── per ogni data: GET films?showingDate=...   [_retry_request]
│   ├── [se l'API fallisce] scrape_cinemap()       [JSON-LD ScreeningEvent]
│   │   └── enrich_films_with_movie_pages()        [una pagina film per slug, cache]
│   └── [se anche CineMap fallisce] CloakBrowser
│
├── UCIConnector.scrape(today, week_dates)
│   ├── per ogni data: GET Cloud Run API           [_retry_request]
│   └── per ogni slug nuovo: pagina film           [JSON-LD Movie: durata/regia]
│
├── [retry dopo 300s per connettori falliti]
│
├── _deduplicate_films(all_films)                  [match cross-fonte + alias]
│
├── per ogni film: enrich_film(film)               [source_poster→poster, poi Wikidata]
│   ├── _search_wikidata(title)                    [cache → wbsearchentities]
│   └── _fetch_entity_details(entity_id)           [EntityData JSON; niente trama]
│
├── _merge_films_by_wikidata_id(all_films)         [stessa identità Wikidata]
│
├── merge_films(all_films, previous_data, today)   [delta]
│
├── scrittura atomica → output/movies.json         [stato interno + history]
├── scrittura atomica → output/films.json          [tabella films DB-ready]
├── scrittura atomica → output/showings.json       [tabella showings DB-ready]
└── scrittura atomica → output/cinemas.json        [tabella cinemas DB-ready]
```

---

## Registro delle sale

Il registro nazionale è un **file dati versionato**, non un dizionario Python:
`scraper/data/cinemas_master.json`. Contiene le sale di tutta Italia con `slug`, nome, comune,
provincia, regione, coordinate, stato e fonte. Le 26 sale manuali restano la base
(`MANUAL_CINEMA_LOCATIONS` in `config.py`) con gli stessi slug; 4 sale sono coperte da
connettori di piattaforma verificati dal censimento; il resto è il catalogo da cui partiranno
i prossimi connettori.

| Aspetto | Scelta |
|---|---|
| File | `data/cinemas_master.json` (dato), `tools/ingest_cinemas.py` (costruzione e verifica) |
| Fonti | MiC-DGCA (elenco sale storiche attive, giugno 2026), OpenStreetMap via Overpass, le 26 sale manuali, il censimento delle piattaforme (`data/platform_census.json`) |
| Cache | `data/raw/mic-sale-storiche-2026-06.pdf` e `.csv`, `data/raw/osm-<regione>.json`, `data/raw/comuni-italiani.json` (supporto comune/provincia/CAP) |
| Stati | `covered`, `pending`, `excluded`, `seasonal` |
| Fonti della voce | `manual`, `mic`, `osm` (la promozione a `covered` non cambia la fonte) |
| Chiave stabile | `slug`: invariato per le 26 sale manuali, generato per le nuove |

La logica è divisa in tre moduli: `tools/registry_data.py` (costanti, normalizzazione e
lettura di MiC/comuni/26 sale, `PLATFORM_COVERED`), `tools/registry_sources.py` (cache
Overpass e caricamento OSM) e `tools/registry_merge.py` (fusione, deduplica, promozione delle
sale di piattaforma e `--check`). `tools/ingest_cinemas.py` è il CLI e l'unico punto
d'ingresso.

Comandi:

```text
python -m scraper.tools.ingest_cinemas --source mic
python -m scraper.tools.ingest_cinemas --source osm --region Umbria
python -m scraper.tools.ingest_cinemas --source all
python -m scraper.tools.ingest_cinemas --source all --fetch-missing
python -m scraper.tools.ingest_cinemas --check
```

`--source osm --region <regione>` scarica una sola regione e usa la cache se esiste:
`fetch_osm_region()` non chiama Overpass quando il file `data/raw/osm-<regione>.json` è
presente. `--source all --fetch-missing` è il comando per completare più cache mancanti; le
scarica una alla volta con attesa esponenziale, senza cicli infiniti. `--check` valida schema,
20 regioni, **30 coperte** (26 manuali + 4 di piattaforma), coordinate, slug, `osm_id`,
`mic_id`, la regola di deduplica, l'appartenenza del comune alla regione, il match MiC↔OSM
nella stessa città e `meta.platform_covered`; rifiuta un registro sotto le 800 sale. Le
verifiche manuali stanno in `ENTRY_OVERRIDES` con la data, le righe MiC fuori regione in
`meta.incoherent_mic`. La tabella per regione e i numeri veri sono in
[copertura.md](copertura.md); il metodo del censimento in [piattaforme.md](piattaforme.md).

**Il registro è l'unico punto in cui si dichiara chi è coperto.** `scraper/scraper/registry.py`
legge il file e tiene la tabella slug → factory dei connettori (le 26 sale manuali più le 4 di
piattaforma); `main.py` chiama `connectors_for(region, chain)` e non contiene più la lista
delle istanze. `config.CINEMA_LOCATIONS` si deriva dal registro con il dizionario manuale come
fallback (i 26 valori verificati vincono campo per campo). Aggiungere una sala significa
aggiungere una riga al registro e una factory, non toccare l'orchestrazione. Le sale di
piattaforma sono dichiarate in `PLATFORM_COVERED` (slug, connettore, data di verifica): il
reingest le rimette `covered` e `--check` fallisce se una di esse sparisce o cambia stato.

---

## Deploy

### Self-host con systemd

Il deploy è gestito da `scraper/deploy/setup.sh` che installa:
- Un **systemd timer** (`cineposto-scraper.timer`) con trigger giornaliero alle 09:00 + `Persistent=true` + `RandomizedDelaySec=10min`
- Un **systemd service** (`cineposto-scraper.service`, `Type=oneshot`) che lancia `python -m scraper.main --once`
- Un **logrotate** per `scraper.log` (config in `scraper/deploy/cineposto-scraper-logrotate`)

> Scelta architetturale (decisione L3): timer esterno + `--once` invece di `--schedule` interno con APScheduler.
> Vantaggi: ogni run è un processo isolato (no memory leak nel daemon), `systemctl status` mostra l'ultima esecuzione, log distinti per run, restart granulare con `Restart=on-failure` su una singola esecuzione invece che sull'intero scheduler.

### Fly.io (produzione attuale)

Su Fly lo scraper non usa systemd: `deploy/fly_entrypoint.py` esegue `python -m scraper.main --once` e subito dopo `python -m app.seed_from_json` ogni giorno alle 09:00 Europe/Rome, in un thread del processo che serve l'API. Il motivo è il volume: su Fly è agganciato a una macchina sola, quindi un job su una macchina separata non potrebbe scrivere i JSON che il backend legge. Gli errori del job finiscono in `fly logs` e non fermano l'API.

### ⚠️ Miglioramento noto: reimport non automatizzato

Vale per la variante self-host con systemd: su Fly il seed è già concatenato allo scrape.

Oggi `cineposto-scraper.service` lancia solo `python -m scraper.main --once` — non chiama `POST /admin/reimport` sul backend dopo la run. Risultato: alle 3:00 lo scraper aggiorna i JSON, ma il **database resta quello vecchio finché qualcuno non chiama manualmente l'endpoint admin** (oggi va bene per le demo, non per un servizio che deve aggiornarsi da solo ogni notte).

**Fix proposto**: aggiungere uno step (o una seconda unit systemd, `Type=oneshot`, `After=cineposto-scraper.service`) che, solo se lo scraper è terminato con successo, chiama:
```bash
curl -X POST http://localhost:8000/admin/reimport -H "X-Admin-Token: $ADMIN_TOKEN"
```
Non è un redesign, è un passo in più nella catena esistente.

### Logrotate: `copytruncate` vs `create`

La config di logrotate usa `copytruncate` (e NON `create`):

```text
/home/ubuntu/cineposto/scraper/scraper.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
    copytruncate
}
```

**Perché `copytruncate`:** il processo Python apre `scraper.log` una volta (all'avvio del service) e mantiene il file descriptor aperto per tutta la durata del run / dello scheduler. Con `create` (default) logrotate rinominerebbe il file e ne creerebbe uno nuovo — ma il processo continuerebbe a scrivere sull'inode orfano del file rinominato, che viene poi compresso e perso. `copytruncate` invece copia il contenuto in `scraper.log.1` e poi tronca il file originale in-place (stesso inode): il processo Python continua a scrivere sul file giusto senza bisogno di reload del service.

Il path nel file di config deve corrispondere a `SCRAPER_LOG` in `scraper/config.py` (`BASE_DIR / "scraper.log"`).

**Comandi utili:**

```bash
sudo systemctl list-timers cineposto-scraper.timer            # prossima esecuzione
sudo systemctl status cineposto-scraper.service               # ultima run
sudo systemctl start cineposto-scraper.service                # forza run subito (one-shot)
sudo journalctl -u cineposto-scraper.service -f --since "1 hour ago"
python3 -m scraper.main --once     # run manuale immediato (no systemd)
python3 -m ruff check scraper/ tests/ && python3 -m ruff format --check scraper/ tests/ && python3 -m pytest tests/ -q   # lint + test
```

**Variabili d'ambiente:**

| Variabile | Default | Descrizione |
|---|---|---|
| `SCRAPER_TZ` | `Europe/Rome` | Fuso orario per calcolo "oggi" |
| `SCRAPER_LOG_LEVEL` | `INFO` | Livello di log (`DEBUG`, `INFO`, `WARNING`) |
| `CLOAKBROWSER_HEADLESS` | `true` | Headless o meno per CloakBrowser |
| `CLOAKBROWSER_FINGERPRINT_SEED` | `42069` | Seed per fingerprint anti-detection |

# Backend — Architettura tecnica

> Verificato su `main` (`6b1648a`) il `2026-12-10`: rotte web di sistema per SEO e PWA
> (`routers/seo.py`), sitemap e `robots.txt` dal DB, head iniettato a runtime nel `spa_fallback`
> con cache per path e versione della run, misura spenta senza `ANALYTICS_SRC`.
> Precedente `feat/backend-nazionale` (`a9a0425`) il `2026-12-10`: migrazioni idempotenti e
> creazione delle tabelle nel lifespan, rate limit con proxy fidati (`TRUSTED_PROXIES`) e budget
> separato per le locandine, proxy locandine con cache normalizzata e tetto su disco. Filtri
> nazionali con `X-Total-Count`, cache HTTP con ETag/`304`, modello con `province` e indici su
> regione, città, provincia e `showings(date, cinema_slug)`.
> Precedente `feat/backend-nazionale` (`291882a`) il `2026-12-10`: filtri nazionali con
> `X-Total-Count`, cache HTTP con ETag/`304`, rate limit per IP con `429`, proxy locandine con
> allowlist e cache su disco. Modello con `province` e indici su regione, città, provincia e
> `showings(date, cinema_slug)`; migrazioni idempotenti `migrate_cinema_province.py` e
> `migrate_indexes.py` chiamate dal seed.
> Precedente `feat/backend-nazionale` (`f7742f7`) il `2026-12-10`: `cinemas.province` dal
> registro e indici dei filtri nazionali su regione, città, provincia e `showings(date,
> cinema_slug)`, con migrazione idempotente `migrate_indexes.py` chiamata dal seed.
> Precedente `a31ee4d` (2026-12-03): `showings` porta `display_title` e
> `display_title_normalized` (forma del titolo per sala, ricerca inclusa), con migrazione
> idempotente `migrate_display_title.py` chiamata dal seed.
> Precedente `b27b223` (2026-11-29): `showing_service` è l'unica fonte della finestra di default
> (oggi → +7 giorni) usata da `GET /showings` e da `GET /cinema/{slug}/showings`; `GET /film/{id}`
> annida il cinema in `showings[]` (`ShowingWithCinema`, senza `film`).
> Precedente: `cd3804c` (2026-11-19): tabella `dataset_meta` nel modello dati e
> freschezza pubblica presa dalla run nel seed.
> Precedente: fase-7 (`2026-10-03`) — endpoint pubblico `GET /api/v1/dataset` con
> `dataset_service`/`dataset_repo` nel rispetto del layering (12 endpoint).

Vedi setup e avvio in [backend/README.md](../../backend/README.md).
Per le decisioni di design e il quadro d'insieme vedi [panoramica.md](../panoramica.md).
Per il mapping JSON scraper → DB vedi [schema-mapping.md](schema-mapping.md).

---

## Architettura a strati

```
routers/       ← PRESENTATION: riceve HTTP, valida input con Pydantic, chiama services
services/      ← BUSINESS: orchestrazione, regole di dominio
repositories/  ← DATA ACCESS: query SQLAlchemy, nessuna logica di business
models/        ← DOMAIN: entità SQLAlchemy persistite su SQLite
schemas/       ← DTO Pydantic: validazione input/output API (distinti dai modelli ORM)
```

Regola: ogni layer chiama solo il layer immediatamente sotto. Niente skip.

---

## Modello dati (lingua: inglese — decisione L1+L2)

### Cinema (`cinemas`)
PK = **`slug`** (stringa), allineato a `cinemas.json[*].slug` dello scraper.

```
slug        PK string       "postmodernissimo"
name        string NOT NULL
city        string NOT NULL
address     string NOT NULL
region      string default "Umbria"
province    string nullable                 -- provincia del registro, es. "Perugia"
lat         float NOT NULL
lon         float NOT NULL
website     string nullable
phone       string nullable
maps_place_url string nullable             -- place URL di Google Maps, vedi «Seed»

INDEX  ix_cinemas_region, ix_cinemas_city, ix_cinemas_province
```

> **Filtri e ordinamento**: `cinema_repo.list_filtered` filtra per `region` e `province`
> (confronto `lower(trim(...))`) e per `q` come sottostringa in **nome o città**; l'ordine è
> `name, slug`, stabile tra le pagine. `count_filtered` condivide le stesse condizioni: il totale
> di `X-Total-Count` non può divergere dagli items. Gli indici su `region`, `city` e `province`
> sostengono i tre filtri; `province` è nullable nel modello (DB legacy) ma il contratto nuovo la
> porta per tutte le 30 sale.

### Film (`films`)
PK = **`id` intera autoincrement**. Dedup tramite `UNIQUE(title_normalized, year)`.

```
id                INTEGER PK AUTOINCREMENT
title             string NOT NULL
title_normalized  string NOT NULL                  -- lower, no punctuation, single spaces
original_title    string nullable
year              int nullable
runtime_minutes   int nullable
genres            string nullable                   -- CSV
director          string nullable
poster_url        string nullable
synopsis          text nullable
wikidata_id       string nullable UNIQUE            -- arricchimento Wikidata (D1)
created_at        datetime default now
removed_at        datetime nullable                 -- archiviazione (soft delete), vedi «Seed»

UNIQUE(title_normalized, year)
INDEX  ix_film_title_normalized
```

> **Perché PK intera invece di stringa**: il titolo è fragile (em-dash, apostrofi, encoding) e può essere riutilizzato per remake (`Dune 1984` vs `Dune 2021`). PK artificiale + chiave naturale UNIQUE è il pattern standard.

> **Come si incontra la chiave naturale** (`get_by_natural_key` in `film_repo.py`): il titolo si
> normalizza con `normalize_title()` — lowercase, accenti rimossi, punteggiatura → spazio e
> **`&` → `e`** (UCI scrive `AMORI & INCANTESIMI 2`, The Space `Amori e incantesimi 2`: senza
> questa regola la stessa opera cade su due righe). Un `year` NULL è **jolly solo se il candidato
> è unico**: incontra l'anno valorizzato e lo adotta (la riga si completa, non si duplica); se i
> candidati con lo stesso titolo sono più di uno — remake omonimi — non si inventa nulla.
> ⚠️ In SQL `NULL ≠ NULL`: la UNIQUE da sola non blocca i duplicati con anno NULL, è il lookup
> applicativo a garantire la dedup. I doppioni creati prima di queste regole si fondono con lo
> script di manutenzione (vedi «Manutenzione» qui sotto).

> **Invariante: un film = una riga.** L'identità si risolve con due segnali, in ordine: la chiave
> naturale `(title_normalized, year)`, poi `wikidata_id` (che ha la sua `UNIQUE`). Quando i due
> segnali discordano il seed **non esplode** (`IntegrityError`) e **non duplica**: riusa la riga del
> segnale vincente e segnala la coppia invece di fondere (vedi «Seed»). La chiave naturale di una
> riga riusata via `wikidata_id` **non cambia mai** — se cambiasse, la forma vecchia del titolo che
> ricompare senza wikidata non troverebbe più la riga e ne inserirebbe una seconda. La chiave è
> interna: la sua stabilità vale più del titolo corrente.

### Showing (`showings`)
FK su `Film` (intera) e `Cinema` (slug stringa).

```
id            INTEGER PK AUTOINCREMENT
film_id       int  FK → films.id          ON DELETE CASCADE
cinema_slug   str  FK → cinemas.slug      ON DELETE CASCADE
date          date NOT NULL
times         string NOT NULL              -- JSON array '["18:30","21:00"]'
display_title string nullable             -- forma pubblicata dalla sala; NULL = canonico
display_title_normalized string nullable -- normalize_title(display_title), per la ricerca
language      string nullable              -- "ITA"/"ENG"/"ORIG-SUB"
screen        string nullable
buy_url       string nullable              -- source_url nel JSON scraper
scraped_at    datetime default now
removed_at    datetime nullable             -- archiviazione (soft delete), vedi «Seed»

UNIQUE(film_id, cinema_slug, date)
INDEX  ix_showings_date, ix_showings_film, ix_showings_cinema, ix_showings_date_cinema
```

> **Indice composto** `ix_showings_date_cinema = (date, cinema_slug)`: copre la finestra per data
> e il filtro per sala, che sono il caso d'uso di `GET /showings` e
> `GET /cinema/{slug}/showings`. I filtri per città e regione passano dal `JOIN` con `cinemas` e
> dai suoi indici. L'ordine di pagina è `date, cinema.name, showing.id`: stabile, così
> `limit`/`offset` non duplica né salta righe.

> **Titolo per sala** (decisione 4): la forma pubblicata da una sala vive sullo spettacolo, non
> sulla scheda film, che resta canonica. Nel JSON `display_title` è opzionale e c'è solo se diverso
> dal canonico; il seed lo aggrega per `(film, cinema, data)` scegliendo la forma **più frequente**
> (a pari merito la prima), calcola `display_title_normalized` con `normalize_title()` e scrive
> `NULL` quando il campo manca. La ricerca (`film_repo.search_by_title`) somma al `LIKE` sul titolo
> canonico un `EXISTS` su `showings.display_title_normalized`, restando esclusi film e spettacoli
> archiviati. L'API lo espone da `ShowingOut` (ereditato da `ShowingDetail`/`ShowingWithCinema`).

### DatasetMeta (`dataset_meta`)
PK fissata a **`1`** (`SINGLETON_ID`): una riga sola, che descrive il dataset di oggi e non la
storia delle importazioni.

```
id            INTEGER PK            -- sempre 1
generated_at  datetime NOT NULL     -- `generated_at` di showings.json, naive UTC
seeded_at     datetime default now  -- aggiornato a ogni seed: quando il seed ha scritto
```

> **Perché UTC naive**: l'offset dello scraper (`+02:00`) non sopravvive a SQLite, quindi il seed
> converte in UTC all'ingresso e il service rimette l'offset in uscita (`_as_utc` + `isoformat`).
> Dentro il DB c'è un naive UTC e nient'altro; nessuna conversione vive nel repository.

> **Perché una riga sola**: aggregare per insert produrrebbe una storia di importazioni e chi legge
> dovrebbe indovinare «quale riga è quella buona». `dataset_meta_repo.upsert_generated_at` aggiorna
> la riga con id fisso, quindi due seed lasciano una riga con il valore più recente. `seeded_at`
> distingue «run vecchia riletta dopo giorni» da «seed appena eseguito»: per questo si valorizza a
> ogni scrittura, non solo all'insert.

### Migrazioni idempotenti (`app/maintenance/`)

Il DB contiene storico e non si ricrea dal seed, quindi niente Alembic: le modifiche di schema
sono script idempotenti. Girano in due momenti:

- **a ogni avvio**, nel lifespan (`app/main.py`) e **prima** di `Base.metadata.create_all`: un DB
  di produzione già esistente è aggiornato prima della prima richiesta, senza aspettare il seed
  delle 09:00;
- **a ogni seed**, in `seed_from_json.main` prima di importare i JSON.

Lo stesso script produce lo stesso risultato in entrambi i casi, quindi rilanciarlo non ha effetti.

| Migrazione | Cosa fa | Idempotenza |
|---|---|---|
| `migrate_cinema_province.py` | aggiunge `cinemas.province VARCHAR` se manca (`ALTER TABLE`), nullable | legge `PRAGMA table_info(cinemas)`; se la colonna c'è non tocca nulla; se la tabella non esiste la salta (la crea `Base.metadata.create_all`) |
| `migrate_indexes.py` | crea `ix_cinemas_region`, `ix_cinemas_city`, `ix_cinemas_province` e `ix_showings_date_cinema` | `CREATE INDEX IF NOT EXISTS`, con controllo `PRAGMA index_list`; la seconda esecuzione ritorna una lista vuota |

Il lifespan esegue queste due, che servono al modello letto a ogni richiesta; il seed aggiunge
anche `migrate_removed_at.py`, `migrate_maps_place_url.py` e `migrate_display_title.py`. Tutte
girano anche da sole (`python -m app.maintenance.<nome>`).

---

## Endpoint

| Metodo | Path | Descrizione |
|--------|------|-------------|
| `GET`  | `/health` | Liveness probe (fuori dal prefisso `/api/v1`) |
| `GET`  | `/api/v1/cinema?region&province&q&limit&offset` | Lista cinema filtrata (regione, provincia, nome/città) e paginata; `X-Total-Count` |
| `GET`  | `/api/v1/cinema/{slug}` | Dettaglio cinema + conteggio showings |
| `GET`  | `/api/v1/cinema/{slug}/showings?date_from&date_to` | Programmazione del cinema |
| `GET`  | `/api/v1/film/oggi` | Film con almeno uno showing oggi |
| `GET`  | `/api/v1/film/settimana` | Film in programmazione oggi → +7 giorni |
| `GET`  | `/api/v1/film/search?q=...&limit=...` | Ricerca per titolo (min 2 caratteri) |
| `GET`  | `/api/v1/film/{film_id}` | Dettaglio film + prossimi showings |
| `GET`  | `/api/v1/showings?date` o `?date_from&date_to` + `city&region&cinema_slug&limit&offset` | Spettacoli filtrati e paginati (default: oggi → +7 giorni, 500 righe); `X-Total-Count` |
| `GET`  | `/api/v1/img/poster?u=...` | Proxy locandine con allowlist, cache su disco, `Cache-Control` immutable |
| `GET`  | `/api/v1/dataset` | Riepilogo pubblico del dataset: conteggi e freschezza dei dati |
| `POST` | `/api/v1/admin/reimport` | Rilegge JSON scraper (header `X-Admin-Token` richiesto) |
| `GET`  | `/api/v1/admin/dataset-info` | Conteggi e ultima data dataset (protetto) |
| `GET`  | `/robots.txt` | `robots.txt` generato: allow del sito, no alle API, sitemap annunciata (fuori `/api/v1`) |
| `GET`  | `/sitemap.xml` | Sitemap dal DB: home, cinema e film con spettacolo oggi (fuori `/api/v1`) |
| `GET`  | `/manifest.json` | Manifest PWA da `WEB_DIST` (fuori `/api/v1`) |
| `GET`  | `/sw.js` | Service worker da `WEB_DIST` (fuori `/api/v1`) |

Tutti gli endpoint sono **sola lettura** salvo `/admin/reimport`. I dati arrivano dallo scraper, non da utenti.
Le letture pubbliche JSON sotto `/api/v1/` (escluse `/img/` e `/admin/`) portano ETag debole,
`Cache-Control` 60/300 e `304` su `If-None-Match`; le liste paginate portano `X-Total-Count`.
Il contratto autorevole (URL, query params, forma delle risposte, codici HTTP) è [api.md](api.md).

### Web: SEO, sitemap e PWA

`app/routers/seo.py` serve le quattro rotte web di sistema. `robots.txt` e `sitemap.xml` passano
da `app/services/seo_service.py`, che orchestra i repository (`cinema_repo`, `film_repo`) e i
modelli: la sitemap elenca la home, i cinema del DB e i film con uno spettacolo oggi, con
`lastmod` dalla run importata (`dataset_service`) e senza duplicati. Nessuna query nel router.

I meta delle pagine pubbliche non sono un file statico: `spa_fallback` (`app/main.py`) legge
`index.html` da `WEB_DIST`, chiama `seo_service.head_for_path` e inietta il blocco `<head>` prima
di `</head>`, sostituendo il `<title>` generico dell'export. La cache in memoria è per path +
versione della run + identità di `index.html` (mtime e dimensione) + base pubblica/analisi, con
LRU di 256 voci; l'ETag è debole, `Cache-Control` è `public, max-age=60` e `If-None-Match`
produce `304`. Solo l'HTML della SPA viene trasformato: i file statici e `/_expo/*` restano
identici. Questo ETag HTML è separato dal middleware ETag JSON, che marca solo `/api/v1/`.

Il router `seo` è registrato **prima** del catch-all della SPA: una rotta registrata dopo non
verrebbe mai raggiunta. `PUBLIC_BASE_URL` (default `https://cineposto.fly.dev`) costruisce
canonical, `og:url`, sitemap e robots; `ANALYTICS_SRC` vuota lascia l'analisi spenta, un URL
`https://` aggiunge un solo `<script async>`. L'`og:image` delle schede film è la locandina
servita dal nostro dominio tramite `/api/v1/img/poster?u=...`, con `/og.png` come ripiego quando
il poster manca o non è https: l'anteprima social non manda l'IP del lettore al CDN della sala.
Senza `WEB_DIST` il catch-all non esiste: è la configurazione con Caddy davanti, che serve
l'export senza iniezione.

---

## Middleware: cache HTTP e rate limit

La composizione vive in `app/main.py` (`create_app`). Con `add_middleware` **l'ultimo aggiunto è
il più esterno**; dal più interno al più esterno l'ordine è:

```
ETag (http_cache_middleware) → GZip → rate limit → CORS
```

- **ETag** (`http_cache_middleware`): consuma il body solo per le risposte marcabili — `GET`
  pubblico sotto `/api/v1/`, status `200`, `Content-Type` JSON, prefissi `/api/v1/img/` e
  `/api/v1/admin/` esclusi. L'ETag è **debole** (`W/"<sha256 del corpo>"`); `Cache-Control` è
  `public, max-age=60, stale-while-revalidate=300`. Se `If-None-Match` coincide (confronto debole,
  lista separata da virgole o `*`), risponde `304` con ETag e Cache-Control e senza
  `Content-Length`. L'hash è calcolato sul JSON **non compresso**, perché l'ETag sta dentro GZip.
- **GZip**: compressione sopra i 1024 byte. Non altera l'ETag: l'hash è del corpo originale.
- **Rate limit** (`app/middleware/ratelimit.py`): finestra scorrevole in memoria, per processo, con
  **due budget separati**. La chiave è l'IP del client, ricavato in due modalità. *(1) Peer fidato e
  scan di `X-Forwarded-For`*: conta il peer diretto (`request.client.host`) finché non è un proxy
  nostro; con `TRUSTED_PROXIES` (CSV di IP/CIDR, **default vuoto = nessuno fidato**), se il peer è
  in elenco si legge `X-Forwarded-For` e si prende da destra il primo hop **non** fidato.
  *(2) Header esplicito per deployment*: se `CLIENT_IP_HEADER` è valorizzato (es. `fly-client-ip`) e
  il peer è fidato, l'IP del client viene da quell'header; serve su Fly, dove il proxy raggiunge la
  VM su IPv4 privato e l'ultimo `X-Forwarded-For` è l'IP pubblico dell'app (uno solo per tutti),
  mentre `Fly-Client-IP` è sovrascritto dal proxy e il client non può sceglierlo. Header assente o
  non un IP → fallback sullo scan di `X-Forwarded-For`. Con peer non fidato ogni header è
  spoofabile e viene ignorato. Budget API `120`/minuto (`rate_limit_requests`); proxy locandine
  `60`/minuto per IP (`poster_rate_limit_requests`), separato perché una pagina con 20 poster non
  consuma il budget dei dati. Esenti solo `/health` e i preflight `OPTIONS`. Oltre il limite
  risponde `429` JSON con `Retry-After` in secondi interi (`>= 1`); il limiter si azzera al riavvio
  e vive per processo (accettato dal brief B8).
- **CORS**: il più esterno, così gli header CORS arrivano anche su `304` e `429`. Espone a
  JavaScript `ETag`, `Retry-After` e `X-Total-Count`.

Configurazione (`app/config.py`, `Settings`): `http_cache_max_age_seconds=60`,
`http_cache_stale_while_revalidate_seconds=300`, `rate_limit_requests=120`,
`rate_limit_window_seconds=60`, `trusted_proxies=""` (CSV di IP/CIDR),
`client_ip_header=""` (header del client impostato dal proxy, letto solo da peer fidato),
`poster_rate_limit_requests=60`. Le costanti di pagina sono di modulo, non `Settings`, perché
fanno da default nei `Query()` valutati all'import: `CINEMAS_DEFAULT_LIMIT=200`,
`CINEMAS_MAX_LIMIT=500`, `SHOWINGS_DEFAULT_LIMIT=500`, `SHOWINGS_MAX_LIMIT=1000`.

---

## Proxy locandine

`GET /api/v1/img/poster?u=<url>` (`app/routers/images.py` + `app/services/poster_proxy.py`)
restituisce i byte dell'immagine, non un redirect. L'URL in ingresso è input esterno: le difese
sono nel service.

- **Allowlist**: gli host dei `Film.poster_url` non nulli nel DB (`allowed_hosts_from_db`, una
  query sola) più gli host in `POSTER_ALLOWED_HOSTS` (CSV, minuscolo). Host fuori allowlist o URL
  fuori regola → `403`.
- **SSRF**: solo `https`, senza credenziali, porta 443 o assente. Prima della connessione si
  risolvono tutti gli indirizzi dell'host e si rifiuta se **uno** è privato, loopback, link-local,
  reserved, multicast o unspecified. Resta un limite noto il **DNS rebinding**: la risoluzione e
  il connect sono due passi distinti; servirebbe un transport con IP fissato.
- **Redirect**: mai seguiti (`follow_redirects=False`); un `3xx` è un poster mancante, così una
  risposta malevola non porta il backend su un host fuori allowlist.
- **Timeout e dimensione**: `asyncio.timeout` avvolge **risoluzione DNS**, richiesta e stream; il
  tetto è sul totale (`poster_timeout_seconds=5`), non sulla singola operazione, quindi un resolver
  lento diventa un poster mancante entro il tetto. Il thread della risoluzione però non è
  cancellabile: `getaddrinfo` gira in `asyncio.to_thread` e `asyncio.timeout` annulla solo l'await,
  quindi la garanzia è sulla **richiesta** (che torna entro il tetto), non sul thread del resolver,
  che si libera quando il resolver risponde, anche dopo la scadenza. Lettura in streaming con tetto
  `poster_max_bytes=5 MB`, oltre il quale la richiesta fallisce e nulla viene salvato.
- **Media type**: solo `image/jpeg`, `image/png`, `image/webp`, `image/gif`, `image/avif`,
  `image/svg+xml`; l'estensione del file di cache è accoppiata al tipo.
- **Cache su disco**: nome `sha256(url senza #fragment).<ext>`, così due URL che differiscono solo
  per il fragment condividono un file mentre `?v=` distingue; scrittura atomica (file temporaneo +
  `os.replace`). Un hit viene letto **prima** di DNS e HTTP: un poster già scaricato non esce in
  rete. La cartella è `poster_cache_dir` se valorizzata, altrimenti derivata dal DB SQLite:
  `/data/poster_cache` in produzione (`sqlite:////data/cineposto.db`) e `backend/data/poster_cache`
  in dev (`sqlite:///./cineposto.db`). Il tetto è `poster_cache_max_bytes=64 MB`: prima di scrivere
  si cancellano i file più vecchi per mtime finché il nuovo corpo ci sta; un singolo corpo oltre il
  tetto non viene salvato (warning nei log).
- **Errori**: `PosterHostNotAllowed` → `403` con `detail`; `PosterNotFound` → `404` con corpo
  vuoto, mai `500` (l'app ha già il fallback). Successo → `Cache-Control: public,
  max-age=2592000, immutable`, `X-Content-Type-Options: nosniff`, CSP `default-src 'none';
  sandbox`.
- **Budget proprio**: `/api/v1/img/*` è escluso dall'ETag (ha una cache propria), ma consuma
  `poster_rate_limit_requests=60` richieste/minuto per IP, separate dalle 120 delle API, così una
  pagina con 20 poster non esaurisce il budget dei dati.

---

## Seed da JSON scraper

I JSON dello scraper sono **single source of truth**. Il backend li legge e li importa nel DB.

```
scraper/output/cinemas.json  → tabella cinemas
scraper/output/films.json    → tabella films
scraper/output/showings.json → tabella showings
```

**Ordine di esecuzione obbligatorio** (vincoli FK):
1. cinemas → upsert per slug
2. films → upsert per identità a due segnali (chiave naturale, poi `wikidata_id` — tabella dei casi
   in [schema-mapping.md](schema-mapping.md) §2: mai `IntegrityError`, mai doppione quando i due
   segnali discordano); costruisci lookup `{titolo_stringa_JSON: id_intera_DB}`
3. showings → usa lookup per risolvere `film_id` intera; upsert per (film_id, cinema_slug, date),
   aggregando orari e `display_title` (più frequente, pari merito la prima; assenza → NULL)
4. dataset_meta → upsert della riga unica `id=1` con il `generated_at` di showings.json normalizzato
   in UTC naive, **nella stessa transazione degli showings**: il rollback lascia la data della run
   precedente. Il `generated_at` si valida prima di ogni scrittura: se manca, è senza offset o non
   è parsabile il seed aborta con `ValueError` e zero righe toccate
5. riconciliazione → le righe non più nei JSON dell'ultima importazione si **archiviano**
   (`removed_at`), quelle che ricompaiono si riattivano. **Mai `DELETE`**: il DB conserva lo storico.

La **freschezza pubblica** (`GET /api/v1/dataset`, campo `latest_scraped_at`) viene dal punto 4: è
l'istante della run che ha prodotto i dati oggi nel DB, non l'istante di insert delle righe. Il
service legge `dataset_meta` e usa `max(Showing.scraped_at)` solo se la tabella è vuota, con un
`warning` nei log: è un ripiego per un DB seedato prima di questa tabella, non una fonte equivalente
(vedi [schema-mapping.md](schema-mapping.md) §3.1).

La riconciliazione (finestra coperta dai JSON, guardia anti-fonte-rotta per cinema, report
`archived_*`/`reactivated_*`/`skipped_cinemas`) è descritta in [schema-mapping.md](schema-mapping.md)
§4.1. Le query pubbliche filtrano `removed_at IS NULL`: i film archiviati e i loro spettacoli non
compaiono nell'API. Interruttori in config: `seed_archive_enabled`, `seed_archive_min_ratio`.

**Guardia di identità a fine seed** (correttezza, non un'opzione): il report si arricchisce di
`identity_conflicts` — le coppie `(id_N, id_W)` in cui il payload legava allo stesso `wikidata_id`
due righe diverse — e `duplicate_titles` — le coppie di righe **attive** con lo stesso
`title_normalized` ed entrambi `year` NULL, l'unico buco residuo della `UNIQUE`. Nessuna fusione
automatica: le coppie sono già nel formato `dedup_films --merge A:B` e la fusione è una decisione
umana. A fine seed viene certificata anche l'invariante «zero coppie con lo stesso `wikidata_id`»:
garantita dal vincolo, verificata con una query.

Specifica completa in [schema-mapping.md](schema-mapping.md).

**Trigger del seed**:
- **Manualmente**: script `python -m app.seed_from_json` (al primo deploy / fix locale).
- **Ogni notte**: su Fly l'entrypoint esegue il seed subito dopo lo scrape (`deploy/fly_entrypoint.py`); nel self-host lo invoca `cron`/`systemd` o `POST /api/v1/admin/reimport`.

Nessuno scheduler interno al backend (decisione D2): lo scraping vive fuori dall'app — thread dell'entrypoint su Fly, systemd timer nel self-host (vedi `scraper/deploy/cineposto-scraper.timer`).

---

## Manutenzione: fusione dei doppioni

Il seed non cancella: con le run accumulate possono restare **due righe per lo stesso film**
(titolo scritto diversamente, anno NULL). Le righe non più in programmazione il seed le **archivia**
(`removed_at`), ma due doppioni *entrambi* vivi restano da unire a mano — lo script di manutenzione le
fonde in modo controllato:

```bash
docker compose run --rm backend python -m app.maintenance.dedup_films               # DRY-RUN + report
docker compose run --rm backend python -m app.maintenance.dedup_films --apply       # applica
docker compose run --rm backend python -m app.maintenance.dedup_films --merge 40:52 # fusione approvata a mano
```

Regole (tutte esplicite, mai «assomiglia un po'»):

- **dry-run di default**: senza `--apply` stampa solo il piano, non scrive nulla;
- **gruppi certi**: stessa chiave ricalcolata (anno uguale, oppure NULL che adotta l'anno
  valorizzato), stesso `wikidata_id`, coppia indicata con `--merge`. Conflitti evidenti (es.
  `wikidata_id` diversi) → gruppo **«da decidere»**, nessuna fusione;
- **superstite deterministico**: più showings → anno valorizzato → `wikidata_id` → più metadati →
  id più basso. I campi NULL del superstite si completano da ciò che si fonde;
- **collisioni di showings**: per `(cinema_slug, date)` vince la run con `scraped_at` più recente,
  l'altra riga viene scartata e il report elenca gli orari persi;
- **candidati solo segnalati**: titoli simili (edit distance ≤ 2, o uno è l'altro più un suffisso di
  parole) compaiono nel report ma **non si fondono**: servono `--merge`, uno per volta;
- **una transazione sola** con `--apply`, rollback su eccezione, idempotente (seconda passata =
  0 gruppi).

I titoli italiani completamente diversi per lo stesso film (es. `CARS - MOTORI RUGGENTI - 20MO
ANNIVERSARIO` vs `Cars – 20esimo anniversario`) non ricadono in nessuna regola: restano da unire a
valle, con `--merge` manuale o con un merge cross-fonte nello scraper.

Le coppie da fondere non vanno cercate a mano: il report del seed le consegna già pronte.
`identity_conflicts` e `duplicate_titles` sono stringhe `"A:B"` passabili direttamente a
`--merge`; i conflitti di identità (stesso `wikidata_id` su righe diverse) sono la priorità,
perché sono film che l'app mostra due volte.

---

## Tecnologie

| Cosa | Scelta | Motivo |
|------|--------|--------|
| Framework | FastAPI | Async, Pydantic integrato, Swagger auto |
| ORM | SQLAlchemy 2.0 sync | Sufficiente per la scala, più semplice di async |
| DB dev + prod | **SQLite** (D4) | Bassa concorrenza, lettura-pesante, zero ops |
| Migrations | **nessun tool (niente Alembic)** | Le tabelle nascono con `Base.metadata.create_all` nel lifespan; le colonne e gli indici nuovi arrivano con migrazioni idempotenti (`app/maintenance/migrate_removed_at.py`, `migrate_maps_place_url.py`, `migrate_cinema_province.py`, `migrate_display_title.py`, `migrate_indexes.py`) eseguite a ogni avvio (le due che servono al modello) e dal seed, perché il DB contiene storico e non si ricrea dal seed. In questo ciclo `migrate_cinema_province.py` aggiunge `cinemas.province` (nullable) e `migrate_indexes.py` crea gli indici dei filtri (`ix_cinemas_region`, `ix_cinemas_city`, `ix_cinemas_province`, `ix_showings_date_cinema`). Alembic va introdotto solo quando il DB non sarà più ricreabile (regola di `AGENTS.md`) |
| Arricchimento dati | **Wikidata via scraper** (D1) | Già fatto a monte, gratis, niente API key |
| Scheduling | **Esterno** (systemd timer + `--once`) (D2/L3) | Backend resta stateless rispetto allo scraping |
| Identità Cinema | **PK slug stringa** (D3) | Allineato JSON, URL parlanti |
| Identità Film | **PK intera + UNIQUE(title_normalized, year) + UNIQUE(wikidata_id)** (D3) | Robusto a remake e encoding fragile; il match applicativo fonde `&`/`e` e adotta l'anno NULL, con `wikidata_id` come secondo segnale di identità (guardia di identità del seed: mai crash, mai doppione) |
| Lingua codice/schema | **Inglese** (L1+L2) | Allineato JSON scraper, niente traduzione runtime |
| Sicurezza endpoint admin | Header `X-Admin-Token` | Sufficiente per MVP locale; in prod aggiungere HTTPS + IP allowlist |

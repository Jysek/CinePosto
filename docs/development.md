# Guida allo sviluppo

> Verificato su `main` (`dbd267f`, `2026-12-12`): migrazioni nel lifespan, proxy fidati per il rate
> limit, budget dedicato e cache con tetto per le locandine; conteggi allineati (296 backend, 735
> scraper, 260 test app, 16 deploy).
> Precedente: `1254f1f` (`2026-12-09`): registro a 30 coperte e conteggi allineati.
> Precedente: `8c2971b` (`2026-12-05`): canarino live e conteggi allineati (114 backend, 555
> scraper, 32 test app).
> Precedente: `a7878fc` (`2026-12-05`): conteggi allineati (114 backend, 471 scraper di
> cui 1 `xfail`, 32 test app).
> Precedente: `8d8323a` (`2026-12-02`): conteggi allineati (114 backend, 471 scraper di
> cui 1 `xfail`).
> Precedente: `c42a931` (`2026-11-30`): 25 sale, 415 scraper.
> Precedente: `0908be7` (`2026-11-29`): `make deploy-test` e `deploy/` in `make lint`, test
> dell'entrypoint e conteggi.
> Precedente: `0af560a` (`2026-11-29`): `make health-sources` e test dell'entrypoint.
> Precedente: `b27b223` (`2026-11-29`): app su Expo SDK 58 e prerequisito Node 22.13+ per il
> tooling dell'SDK.

> **Ambiente primario: Docker** (backend + scraper), uguale su Windows e macOS.
> Scorciatoie in `make help`; setup passo-passo su Windows in
> [development-windows.md](development-windows.md).
>
> Questa pagina descrive i comandi **nativi** (venv + npm), utili come fallback e su macOS.
>
> **Messaggi di console ASCII.** Ciò che `make` e gli script stampano resta ASCII: la console di
> Windows (CP850) non decodifica l'UTF-8 e i caratteri tipografici (`—`, `→`) uscirebbero corrotti
> (`â€”`). Il controllo è `make check-console`, che fallisce se una riga non-commento di `Makefile`,
> `dev.cmd` o `scripts/*.sh` contiene caratteri non ASCII. I file restano UTF-8: la regola riguarda
> solo ciò che finisce a schermo.

## Prerequisiti

- Python 3.12+
- Node.js 22.13+ (solo per app React Native)

---

## Scraper

### Setup

```bash
cd scraper
pip install -e ".[dev]"    # installa scraper + dipendenze dev (pytest, ruff, responses)
```

### Lint + test (comando canonico)

```bash
python3 -m ruff check scraper/ tests/ && python3 -m ruff format --check scraper/ tests/ && python3 -m pytest tests/ -q
```

### Test con coverage

```bash
python3 -m pytest tests/ --cov --cov-report=term-missing
```

### Esecuzione manuale

```bash
python3 -m scraper.main --once      # run singolo (è quello che usa systemd in produzione — L3)
python3 -m scraper.main --schedule  # SOLO DEV: loop APScheduler ogni 24h (richiede extra [dev])
python3 healthcheck.py              # ping alle 8 fonti
```

### Canarino live delle fonti

```bash
make canary    # equivale a: docker compose run --rm scraper python -m scraper.canary
```

Esegue una GET per URL unico delle 26 sale e stampa una riga per fonte con l'esito
(`sano`, `struttura rotta`, `mute da N giorni`, `non valutabile`), il dettaglio della
struttura (status HTTP e presenza del marcatore) e del silenzio (giorni dall'ultimo
spettacolo nella history). Esce `1` solo se almeno una fonte ha la struttura rotta
oppure se una sala `settimanale` è muta oltre `SOURCE_SILENCE_DAYS` (14 giorni);
`non valutabile` e history corta escono `0`. Non scrive nulla: legge solo pagine e
snapshot.

Su Fly il comando gira dalla macchina di produzione e legge il volume:

```bash
fly ssh console -C "python -m scraper.canary"
```

La history di default è `output/history/` (su Fly `/data/output/history`); `--history-dir`
permette di puntare a un'altra directory, utile per i test o per una copia locale.

### Modifiche ai metadati o alle costanti cinema

Se cambi:
- `scraper/scraper/config.py` → `CINEMA_LOCATIONS` (nomi/indirizzi/coordinate)
- `scraper/scraper/metadata.py` → estrazione Wikidata (nuovi campi, nuove property)

...ricordati di **invalidare la cache Wikidata** prima di rilanciare, altrimenti riusa i vecchi risultati senza i nuovi campi:

```bash
rm scraper/.wikidata_cache.json
python3 -m scraper.main --once
```

Poi rigenera i JSON e reseed backend:

```bash
cd ../backend && source venv/bin/activate
rm cineposto.db
python -m app.seed_from_json
```

### Variabili d'ambiente

| Variabile | Default | Descrizione |
|---|---|---|
| `SCRAPER_TZ` | `Europe/Rome` | Fuso orario per calcolo "oggi" — importante se server è in UTC |
| `SCRAPER_LOG_LEVEL` | `INFO` | Livello di log (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `CLOAKBROWSER_HEADLESS` | `true` | CloakBrowser in modalità headless |
| `CLOAKBROWSER_FINGERPRINT_SEED` | `42069` | Seed fingerprint anti-detection |

---

## Backend

### Setup

```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Seed del DB (una volta al primo avvio)

```bash
# Legge i JSON prodotti dallo scraper e popola cineposto.db
python -m app.seed_from_json
```

Da rilanciare **ogni volta che lo scraper aggiorna i JSON** (o via endpoint
admin `POST /api/v1/admin/reimport` col token in `X-Admin-Token`).

Il report stampato da `make seed` (identico al campo `imported` di `POST /api/v1/admin/reimport`)
è `{cinemas, films, showings, archived_films, reactivated_films, archived_showings,
reactivated_showings, skipped_cinemas, identity_conflicts, duplicate_titles}`. Le ultime due chiavi
sono coppie `"A:B"` pronte per `python -m app.maintenance.dedup_films --merge A:B` (conflitti di
identità fra due righe e titoli duplicati con anno NULL): il seed **segnala**, non fonde mai da
solo.

### Manutenzione: fondere i film duplicati

Quando le run accumulate lasciano due righe per lo stesso film (titolo scritto diversamente,
anno NULL), si usa lo script di manutenzione — **dry-run di default**, `--apply` per scrivere,
`--merge A:B` per una fusione approvata a mano:

```bash
docker compose run --rm backend python -m app.maintenance.dedup_films               # DRY-RUN + report
docker compose run --rm backend python -m app.maintenance.dedup_films --apply       # applica
docker compose run --rm backend python -m app.maintenance.dedup_films --merge 40:52 # fusione esplicita
```

Si usa **dopo** aver notato doppioni nell'app o nel DB, mai a orari fissi: le regole di fusione,
il report e le garanzie (una transazione, rollback, idempotenza) sono in
[backend/architecture.md](backend/architecture.md) § Manutenzione.

### Avvio server

```bash
uvicorn app.main:app --reload --port 8000
```

Swagger UI: `http://localhost:8000/docs`.

### Test

```bash
python -m pytest tests/ -q       # 296 test
python -m pytest tests/ -v       # verbose
```

Setup dei test:
- `conftest.py` — SQLite in-memory + `StaticPool` + override di `get_db`
- `test_config.py` — 5 test sulla configurazione (token admin, path, CORS)
- `test_cinema_maps_place_url.py` — 7 test sul link Google Maps delle sale (`maps_place_url`)
- `test_repositories.py` — 25 unit test sui repository (normalizzazione titoli, upsert, search)
- `test_routers.py` — 31 end-to-end via TestClient FastAPI (dettaglio, ricerca, range degli spettacoli, conteggi per sala del dataset)
- `test_maintenance_dedup.py` — 10 test sullo script di fusione dei film duplicati
- `test_seed_archive.py` — 8 test sull'archiviazione dei residui del seed (soft delete)
- `test_seed_dataset_meta.py` — 7 test sulla meta del dataset (`generated_at` in UTC, riga unica)
- `test_seed_identity.py` — 8 test sulla guardia di identità del seed (un film = una riga: riuso via `wikidata_id`, conflitti segnalati)
- `test_maintenance_migrate_removed_at.py` — 4 test sulla migrazione idempotente delle colonne `removed_at`

### Variabili d'ambiente (`.env`)

| Variabile | Default | Descrizione |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./cineposto.db` | Path DB. In dev SQLite locale, in prod idem (D4) |
| `SCRAPER_OUTPUT_DIR` | `../scraper/output` | Cartella JSON scraper (risolto a path assoluto) |
| `CORS_ORIGINS` | *(dev defaults)* | JSON array; se vuoto usa `localhost:8081/19006/3000` |
| `ENV` | `development` | `development` → SQL echo + `create_all` in lifespan |
| `LOG_LEVEL` | `INFO` | |
| `SEED_ARCHIVE_ENABLED` | `true` | Il seed archivia i residui non più nei JSON (`removed_at`), mai cancellati. `false` = solo upsert |
| `SEED_ARCHIVE_MIN_RATIO` | `0.5` | Guardia anti-fonte-rotta: sotto questo ratio importati/già nel DB l'archiviazione per quel cinema si salta |
| `ADMIN_TOKEN` | *(auto-generato)* | Se vuoto o `"change-me-before-deploy"`, il backend genera un token random e lo stampa una volta al boot |
| `TRUSTED_PROXIES` | *(vuoto)* | CSV di IP/CIDR dei proxy nostri. Solo se il peer diretto è in elenco il rate limit legge `X-Forwarded-For` (ultimo hop non fidato) o l'header indicato da `CLIENT_IP_HEADER`; vuoto = nessuno fidato, vale il peer diretto. In produzione: `172.16.0.0/12` dietro Caddy (rete bridge Docker) e `172.16.0.0/12` su Fly (il proxy raggiunge la VM su IPv4 privato, non sulla rete 6PN) |
| `CLIENT_IP_HEADER` | *(vuoto)* | Header in cui il proxy di deployment scrive l'IP del client, letto **solo** se il peer diretto è in `TRUSTED_PROXIES`; vuoto = mai letto, si usa `X-Forwarded-For`. Su Fly vale `fly-client-ip`: lì il proxy sovrascrive `Fly-Client-IP`, mentre l'ultimo `X-Forwarded-For` è l'IP pubblico dell'app (condiviso). Header assente o non un IP → si torna allo scan di `X-Forwarded-For` |
| `POSTER_RATE_LIMIT_REQUESTS` | `60` | Budget del proxy locandine: richieste/minuto per IP nella stessa finestra del rate limit. Separato dalle 120 delle API, così una pagina con 20 poster non consuma il budget dei dati |
| `POSTER_CACHE_MAX_BYTES` | `67108864` (64 MB) | Tetto della cache su disco delle locandine: prima di scrivere si cancellano i file più vecchi (mtime); un file singolo oltre il tetto non viene salvato |
| `POSTER_ALLOWED_HOSTS` | *(vuoto)* | CSV di host extra ammessi dal proxy locandine, oltre a quelli dei `poster_url` nel DB. Opzionale; vuoto = solo host del DB |
| `POSTER_CACHE_DIR` | *(derivata dal DB)* | Cartella della cache locandine. Opzionale; se assente è `poster_cache` accanto al file SQLite (`/data/poster_cache` in Docker, `backend/data/poster_cache` in dev) |

---

## App (React Native)

App integrata e collegata al backend (React Navigation, **Expo SDK 58**). **NON usare
`create-expo-app`** — il progetto è già inizializzato e per il nativo serve un
**development build** (`expo prebuild` + EAS), non Expo Go.

```bash
cd app
npm install
# IP LAN del Mac (macOS): ipconfig getifaddr en0
EXPO_PUBLIC_API_BASE="http://<IP-LAN>:8000/api/v1" npx expo start
```

- **Web**: apri `http://localhost:8081` (o premi `w`).
- **Telefono**: Expo Go → scansiona il QR (telefono e backend sulla stessa Wi-Fi).
- **Build web statica**: `npx expo export --platform web` → `dist/`.
- **Test dei componenti**: `npm test` (Jest + React Native Testing Library) - 260 test su
  griglia, ricerca, `CinemaBadge`, `CinemaFilterSheet` e HTML della mappa.
- **Smoke E2E**: `npx expo export --platform web` e poi `npx playwright test` — 68 test
  sull'export web (project `mobile` 390×844 e `desktop` 1280×800; 66 eseguiti + 2 skip). La
  prima volta serve `npx playwright install chromium`. Il backend **non** serve: le fixture
  (`app/e2e/fixtures/api.json`) intercettano `/api/v1/**`.

Serve Node.js 22+ per il tooling dell'app (Expo, Jest, Playwright).

Il backend dev'essere in esecuzione su `0.0.0.0:8000` con il DB seedato. Setup
completo in [docs/app/overview.md](app/overview.md).

---

## Deploy scraper su Linux

```bash
./scraper/deploy/setup.sh   # installa systemd timer + service oneshot + logrotate

sudo systemctl list-timers cineposto-scraper.timer       # prossima esecuzione schedulata
sudo systemctl status cineposto-scraper.service          # ultima run
sudo systemctl start cineposto-scraper.service           # forza run manuale subito
sudo journalctl -u cineposto-scraper.service -f --since "1 hour ago"
```

## Job del mattino di produzione

```bash
make deploy-test        # 16 test di deploy e asset web, nei container
```

L'entrypoint vive in `deploy/fly_entrypoint.py`: avvia il thread dello scraping e serve l'API
nella thread principale (niente `exec`, che ucciderebbe il thread). I test non toccano la rete
né i siti dei cinema; col Python locale si lanciano dalla radice con
`python -m pytest deploy/tests -q`.

## Diagnostica di produzione

```bash
make health-sources      # conteggi per sala dal dataset pubblico di produzione
make health              # il backend locale risponde?
```

`make health-sources` legge `https://cineposto.fly.dev/api/v1/dataset` e stampa una riga per
sala, mute comprese: legge gli stessi dati della sentinella schedulata
(`.github/workflows/prod-health.yml`), ma il verdetto (stale, tutte le sale a 0) è della
sentinella; il comando serve anche quando GitHub spegne i workflow dopo 60
giorni di inattività. Il significato dei campi e la tolleranza a un deploy senza `sources`
sono in [deploy.md](deploy.md) e [backend/api.md §4.10](backend/api.md).

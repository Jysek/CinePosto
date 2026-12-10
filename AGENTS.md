# AGENTS.md — CinePosto

Istruzioni di progetto per l'agente (Pi). Integra le regole globali in `~/.pi/agent/AGENTS.md`:
quelle valgono sempre, queste sono specifiche di CinePosto.

## Cos'è

Aggregatore della programmazione dei cinema dell'Umbria: uno scraper Python raccoglie
i palinsesti, un backend FastAPI li serve via REST, un'app React Native (Expo) li mostra
su web e mobile. Nessuna registrazione utente.

Monorepo a quattro pezzi indipendenti collegati da contratti espliciti (**file JSON** tra
scraper e backend, **API REST** tra backend e app):

```
scraper/   pipeline Python 3.12 → JSON in scraper/output/
backend/   FastAPI + SQLAlchemy + SQLite (seed dai JSON)
app/       Expo SDK 58 / React Native 0.88 (web + iOS + Android dalla stessa codebase)
docs/      documentazione tecnica (in italiano)
```

## Comandi canonici

L'ambiente primario è **Docker** (funziona uguale su Windows e macOS, e non richiede Python locale):

| Cosa | Comando |
|---|---|
| Avvia tutto (Docker + backend + app) | `make dev` |
| Avvia il backend | `make up` |
| Test backend (286) | `make test` |
| Test scraper (728) | `make test-scraper` |
| Test app (161) | `cd app; npm test` |
| Test deploy e asset web (13) | `make deploy-test` |
| Lint | `make lint` |
| Messaggi di console ASCII | `make check-console` |
| Seed DB dai JSON | `make seed` |
| Sale mute in produzione (dataset) | `make health-sources` |
| Scraping live (con parsimonia) | `make scrape` |
| Aiuto completo | `make help` |

Ogni target stampa il comando `docker compose` equivalente: il Makefile è una scorciatoia.
Setup completo (Docker, telefono, firewall, IP di rete) in
[`docs/development-windows.md`](docs/development-windows.md).

Senza Docker (fallback, richiede Python 3.12 locale), dal componente giusto:

| Cosa | Comando |
|---|---|
| Test scraper | `python3 -m pytest tests/ -q` (728 test) |
| Lint scraper | `python3 -m ruff check scraper/ tests/` e `python3 -m ruff format --check scraper/ tests/` |
| Run scraper (una volta) | `python3 -m scraper.main --once` |
| Test backend | `python -m pytest tests/ -q` (286 test) |
| Test deploy e asset web | `python -m pytest deploy/tests -q` (13 test) |
| Seed DB dai JSON | `python -m app.seed_from_json` |
| Avvio backend | `uvicorn app.main:app --reload --port 8000` |
| App: web | `npx expo start --web` |
| App: export statico | `npx expo export --platform web` |
| Test app | `cd app; npm test` |
| Smoke E2E app | `npx expo export --platform web` poi `npx playwright test` |

## Regole di architettura

**Backend — layering stretto** (Sommerville §6.3): `routers/` → `services/` → `repositories/`
→ `models/`. Un layer chiama **solo** quello sotto. Mai query nel router, mai SQL nel service.

**Scraper — un connettore per cinema** (pattern Strategy): ogni cinema implementa
`BaseConnector` (`cinema_name`, `cinema_slug`, `scrape`). `scrape()` **non solleva** per
errori di rete/parsing: li raccoglie in `ScrapeResult.errors`, così una fonte rotta non
blocca le altre. Le costanti del cinema vivono in `scraper/scraper/config.py`.

**App** — i dati dei cinema arrivano dall'API, non da costanti hardcoded: aggiungere un
cinema non deve richiedere un rebuild dell'app.

**Contratti** — se cambi la forma dei JSON prodotti dallo scraper, aggiorna il seed del
backend e `validate_output.py` nello stesso commit.

## Convenzioni

- Lingua: **italiano** nei messaggi di commit, nei commenti e nella documentazione.
- Commit: `<tipo>: <descrizione>` oppure `<tipo>(<scope>): <descrizione>` con scope
  `scraper` / `backend` / `app` / `docs` / `ci`. Tipi: `feat`, `fix`, `refactor`, `docs`,
  `test`, `chore`, `perf`. Atomic: una modifica logica per commit.
- Nomi: `camelCase` per variabili/funzioni (Python: `snake_case`), `PascalCase` per classi
  e componenti, `UPPER_SNAKE_CASE` per le costanti, `normalize_title()` / `films_today()`
  per le funzioni pure.
- Funzioni sotto le ~50 righe, un solo compito, return anticipati.
- Niente magic number: soglie, timeout e limiti vanno in `config.py` (o costanti nominate).
- Codice commentato in italiano **spiegando il perché**, non il cosa.

## Confini — cosa non si tocca mai

Il progetto è interamente mio, quindi non ci sono confini di giurisdizione. Restano i confini di
sicurezza e di rispetto verso le fonti:

- `.env`, `.env.prod` e ogni loro variante: contengono segreti, si modificano solo a mano e mai
  da un agente.
- `data/**` e `backend/data/*`: dati e database di produzione.
- `docs/iss/**`, `docs/presentazione-14-luglio.*`, `docs/esposizione-discorsi.*`: materiale
  d'esame del 14 luglio 2026. Archivio storico, non si modifica (al massimo una nota in testa se
  diverge dalla realtà).
- `NOTICE`: dichiara i vincoli etici dello scraping. Si modifica solo su richiesta esplicita.
- `.github/workflows/ci.yml`: si modifica solo se fa parte del task in corso.
- **Scraping live** (`make scrape`): si esegue solo su richiesta esplicita, mai "per controllare",
  mai in loop. È una promessa fatta ai cinema.

## Definition of done

Una modifica non è finita finché:

1. `ruff check` e `ruff format --check` passano su scraper e backend (`make lint`);
2. i test del componente passano (`make test` / `make test-scraper` / `make deploy-test`), e i test nuovi
   **descrivono il comportamento** (`test_returns_empty_list_when_no_showings`, non `test1`);
3. per l'app passano `npx expo-doctor` e l'export web (`make check-app-web`);
4. la CI (`.github/workflows/ci.yml`) resta verde;
5. se cambia un contratto (JSON o API), sono aggiornati **nello stesso commit** il consumatore,
   `validate_output.py` e i documenti;
6. **`docs/` è aggiornato**: un lettore che apre solo `docs/index.md` capisce cosa fa oggi il
   progetto, e in coda a `docs/stato-e-diario.md` c'è la riga di questa sessione;
7. nessun segreto, nessun `.env`, nessun `.db`, nessuna cache finisce nel commit;
8. **ogni componente nuovo o modificato ha un test automatico** che ne copre il comportamento
   osservabile, e quel test diventa rosso se il comportamento si rompe (vedi §Test obbligatorio);
9. **ogni bug corretto ha un test di regressione** che lo avrebbe intercettato: il test si scrive
   prima del fix, si vede rosso, poi verde (`AGENTS.md` §Regola di blocco);
10. **nessun bug P0 o P1 resta aperto** al momento del commit o del passaggio di sprint.

Un lavoro con i documenti disallineati **non è finito**, anche se test e CI sono verdi.

## Regola di blocco

Un bug reale ferma la fila. Non si "passa oltre e si torna dopo".

| Livello | Definizione | Effetto |
|---|---|---|
| **P0** | rompe dati, privacy, sicurezza o pubblicazione (perdita di spettacoli, dato personale esposto, endpoint che risponde 500, testo legale falso) | blocca il commit, il task, lo sprint e il lancio |
| **P1** | rompe una funzione dichiarata (una sala non si vede, il filtro ignora un parametro, un test verde copre un ramo mai eseguito) | blocca il passaggio al task e allo sprint successivo |
| **P2** | difetto cosmetico, debito, incoerenza di documentazione senza effetto sull'utente | non blocca, ma entra in `docs/problemi-aperti.md` con `file:riga` e prova |

Regole operative:

1. Chi trova un bug lo scrive con la prova (comando, esito, `file:riga`) **prima** di correggerlo.
2. Un P0/P1 si chiude solo con: fix, test di regressione che senza il fix fallisce, gate verde.
3. Un P1 non si declassa a P2 per far passare lo sprint. Si declassa solo se si dimostra che la
   funzione non era dichiarata: e allora si corregge anche il documento che la dichiarava.
4. Il passaggio a sprint o ciclo successivo richiede: gate verde, zero P0/P1 aperti, referto di
   review senza `BLOCK`.
5. Un test che si indebolisce per far passare una modifica è un P1, non una scorciatoia.

## Test obbligatorio per componente

**Regola**: nessun file nuovo in `backend/app/`, `scraper/scraper/` o `app/src/` entra senza il
test che lo copre. Un componente presentazionale può essere coperto dal test della schermata che
lo usa, se quel test asserisce il suo effetto osservabile (testo, stato, chiamata).

| Componente | Dove vive | Test obbligatorio | Gate |
|---|---|---|---|
| Connettore di una sala o piattaforma | `scraper/scraper/connectors/*.py` | `scraper/tests/test_<nome>.py` + fixture in `scraper/tests/fixtures/` | `make test-scraper` |
| Normalizzazione, dedup, alias, titoli | `scraper/scraper/normalizer.py`, `title_aliases.py` | `test_normalizer.py`, `test_title_aliases.py`, `test_display_title.py` | `make test-scraper` |
| Metadati Wikidata, delta, descrizioni | `scraper/scraper/metadata.py`, `delta.py` | `test_metadata.py`, `test_merge_wikidata.py`, `test_delta.py` | `make test-scraper` |
| Modelli e contratto JSON | `scraper/scraper/models.py` | `test_models.py`, `validate_output.py` | `make test-scraper` |
| Registro, runner, HTTP, rate limit | `registry.py`, `main.py`, `http.py` | `test_registry*.py`, `test_main_exit.py`, `test_http.py`, `test_rate_limit.py` | `make test-scraper` |
| Canarino e sorveglianza fonti | `canary.py` | `test_canary.py`, `test_source_canary.py`, `test_healthcheck.py` | `make test-scraper` |
| Modelli del database | `backend/app/models/*.py` | `test_seed_*.py`, `test_repositories*.py` | `make test` |
| Repository (query) | `backend/app/repositories/*.py` | `test_repositories*.py` | `make test` |
| Service (regole di dominio) | `backend/app/services/*.py` | test del router che lo usa, o test dedicato del service | `make test` |
| Router (HTTP) | `backend/app/routers/*.py` | `test_routers*.py` | `make test` |
| Schemi e DTO | `backend/app/schemas/*.py` | coperti dai test dei router; ogni campo nuovo ha un'asserzione | `make test` |
| Migrazione idempotente | `backend/app/maintenance/*.py` | `test_maintenance_*.py`, eseguita due volte di fila | `make test` |
| Seed dai JSON | `backend/app/seed_from_json.py` | `test_seed_*.py` | `make test` |
| Job notturno | `deploy/fly_entrypoint.py` | `deploy/tests/test_fly_entrypoint.py` | `make deploy-test` |
| Asset web (manifest, service worker, icone, OG) | `deploy/web/` | `deploy/tests/test_web_assets.py` | `make deploy-test` |
| Schermata | `app/src/screens/*.js` | `app/src/screens/__tests__/<Nome>.test.js` | `cd app; npm test` |
| Componente UI | `app/src/components/*.js` | `app/src/components/__tests__/<Nome>.test.js` | `cd app; npm test` |
| Utility, costanti, client API | `app/src/utils/`, `app/src/constants/`, `app/src/api/` | `__tests__/` accanto al file | `cd app; npm test` |
| Flusso utente completo | più schermate | `app/e2e/*.spec.js` | `npx playwright test` |

Il test deve descrivere il comportamento, non il nome della funzione: `test_returns_empty_list_when_no_showings`,
non `test1`. Un test che passa con qualunque implementazione (asserzione tautologica, `toBeTruthy`
su un valore costante) non conta come copertura.

**Debito noto al `2026-12-10`** (non si aumenta, si chiude): `app/src/screens/` ha test per
`LegalScreen`, `LocationTab`, `MovieDetailScreen` e `FilmsTab` (manca `SearchTab`);
`app/src/components/` per `AppFooter`, `CinemaBadge`, `CinemaFilterSheet`, `CityPickerSheet` e
`mapHtml` (gli altri no); `app/src/api/api.js` ha `api.test.js`; i service del backend sono
coperti dai test dei router, e `seo_service` ha test dedicati.
Regola transitoria: **ogni modifica a un file di questo elenco porta con sé il test del
comportamento toccato**, e il ciclo `v1-qualita-lancio` chiude il resto. Un file nuovo senza test
è sempre rosso, senza eccezioni.

## Qualità strutturale: scalabile, manutenibile, affidabile

Sono requisiti, non aspirazioni. Ogni punto ha un modo per verificarlo.

**Scalabile** — il lavoro cresce con i dati, non con il catalogo:

- nessuna entità che cresce (cinema, film, sale, piattaforme) scritta come lista nel codice: sta
  in un file dati o in un registro;
- ogni query ha un filtro e un limite: nessun endpoint restituisce il catalogo intero senza tetto;
- il tempo di una run dipende da quante fonti si decidono di visitare, non da quante ne esistono;
- aggiungere una sala non richiede di toccare il codice di orchestrazione.

**Manutenibile** — una regola, un posto:

- un file, un compito; oltre 400 righe si spezza, 800 è il tetto invalicabile;
- nessuna regola duplicata (una finestra temporale, una soglia, un formato di data vivono in un
  posto solo e gli altri lo importano);
- i contratti (JSON, API) sono scritti una volta e aggiornati nello stesso commit di chi li cambia;
- nessun `catch` vuoto, nessun errore inghiottito: si logga con il contesto o si propaga.

**Affidabile** — degrada, non esplode:

- ogni I/O ha un timeout, ogni job è rieseguibile senza effetti doppi (idempotenza);
- una fonte rotta produce un conteggio e un errore visibile, non un'eccezione che ferma tutto;
- uno stato incerto si mostra incerto (dati vecchi, sala muta, servizio non raggiungibile);
- il fallimento è rumoroso per chi mantiene (`[job]`, log con contesto) e silenzioso per chi usa
  (messaggio comprensibile, nessuno stack trace a schermo).

Quando una di queste proprietà non è rispettata, non è "debito": è un difetto, e si tratta come
tale nella §Regola di blocco.

## Scraper: vincoli non negoziabili

Il progetto fa scraping etico e lo dichiara in `NOTICE`:

- rispetto di `robots.txt`, rate limiting, una run al giorno (09:00 su timer systemd);
- **User-Agent identificabile** con repository e contatto reale — oggi
  `CinePosto/1.0 (+https://github.com/Jysek/CinePosto; 55837328+Jysek@users.noreply.github.com)`;
- i dati raccolti sono informazioni pubbliche di programmazione, uso non commerciale,
  poster e sinossi linkati e non ridistribuiti;
- se una sala chiede di essere rimossa, la si rimuove.

In sviluppo **non** lanciare lo scraping live a ripetizione: usa i JSON committati come
fixture e lascia il live a run esplicite e motivate.

## Sicurezza e segreti

- `.env` non è versionato; i segreti stanno lì e solo lì (`.env.example` documenta le chiavi).
- `ADMIN_TOKEN` protegge `POST /api/v1/admin/reimport`: mai un valore banale, mai in chiaro nei log.
- `CORS_ORIGINS` deve restare una lista esplicita di origin, non `*`.
- Validazione dell'input al confine (routers, lettura JSON).

## Documentazione

La documentazione sta in `docs/` ed è **la fonte di verità di cosa il progetto è oggi**.
È versionata nel repository: si aggiorna con un commit, come il codice. `docs/index.md` è
l'unico ingresso.

Ruoli, senza duplicazioni:

- `AGENTS.md` (questo file) = regole e vincoli. Non ripete il contenuto tecnico.
- `docs/` = documentazione completa del progetto. Racconta lo stato di oggi, non la storia.
- `README.md` = vetrina breve per chi arriva: cosa fa il progetto e come si avvia. Non è la
  documentazione.

Regole di manutenzione:

1. **Stesso commit**: chi cambia il comportamento aggiorna `docs/` nello stesso commit. Codice e
   documento viaggiano insieme.
2. **Refactor interno senza cambio di comportamento**: non riscrive i capitoli, aggiunge solo la
   riga di diario.
3. **Un problema risolto si cancella** da `docs/problemi-aperti.md`. Non si annota "risolto il…",
   non si lascia la voce barrata: la riga sparisce.
4. **Codice o feature rimossi**: il capitolo che li descrive si riscrive o si elimina. Mai
   documentazione che descrive codice inesistente.
5. **Niente cronologia dentro i capitoli**: nessun "prima era così". Lo stato è quello di oggi; la
   storia sta solo in `docs/stato-e-diario.md`.
6. **Intestazione di verifica**: ogni documento vivo dichiara in testa
   `> Verificato su <commit> (<data>).` Se un capitolo è vecchio rispetto a `main`, va riletto
   prima di fidarsene.

| Cosa hai toccato | Dove aggiorni in `docs/` |
|---|---|
| Connettore scraper, normalizzazione titoli, `config.py` | `scraper/architecture.md` + `scraper/copertura.md` + `scraper/connettori/<sala>.md` |
| Forma dei JSON prodotti dallo scraper | `backend/schema-mapping.md` + seed del backend + `validate_output.py` (stesso commit) |
| `routers/`, `services/`, `repositories/`, `models/` | `backend/architecture.md` + `backend/api.md` |
| Endpoint nuovo, cambiato o rimosso | `backend/api.md` (+ `panoramica.md` se cambia il flusso dei dati) |
| Tabella o modello del DB | `backend/schema-mapping.md` + `backend/architecture.md` |
| Schermata, navigazione o client API dell'app | `app/overview.md` |
| Comandi `make`, Docker, variabili d'ambiente | `development.md` + `development-windows.md` + §Comandi canonici di questo file |
| Deploy, Caddy, timer systemd, backup | `deploy.md` |
| Problema nuovo trovato | voce in `problemi-aperti.md` con prova (`file:riga`, comando, esito) e data |
| Problema risolto | **cancella** la voce da `problemi-aperti.md` |
| Feature conclusa, blocco, decisione presa | una riga in coda a `stato-e-diario.md` (append-only) |
| Nuovo file o cartella dentro `docs/` | `docs/index.md` |
| Qualsiasi sessione che tocca codice | **obbligatoria** la riga in `stato-e-diario.md` |

Il materiale d'esame (`docs/iss/**`, `docs/presentazione-14-luglio.*`,
`docs/esposizione-discorsi.*`) è archivio: non si aggiorna e non entra nella tabella qui sopra.

**La doc segue il codice, non il contrario.** Se una pagina di `docs/` contraddice il codice, vince
il codice e la pagina si corregge. Non piegare mai l'implementazione per far tornare i conti con
una pagina vecchia.

## Consegna — git

- **Trunk**: `main`. I branch di lavoro sono brevi, con nome `<tipo>/<scope>-<slug>`
  (esempio: `chore/app-sdk-58`), e confluiscono in `main` appena pronti.
- **Commit**: atomici, una modifica logica per commit, messaggio in italiano
  `<tipo>: <descrizione>` con scope `scraper` / `backend` / `app` / `docs` / `ci`.
- **Push**: consentito su `origin` (repository personale). Sul remote `upstream` (repository di
  gruppo di origine) **non si pusha mai**.
- **CI**: deve essere verde prima del push. È una rete di sicurezza, non un passaggio formale.
- **Pull request**: facoltative. Progetto personale: il merge diretto in `main` è sufficiente.
- **Mai `--force`**, mai `amend` su un commit già pubblicato.

## Cosa non fare

- Non aggiornare le dipendenze "per pulizia" mentre si lavora a una feature.
- Non introdurre Alembic finché il DB è ricreabile dal seed.
- Non aggiungere un cinema senza voce nel registro di copertura e test del connettore.
- Non modificare file del materiale d'esame.
- Non fare `git push --force` sul repo pubblico.

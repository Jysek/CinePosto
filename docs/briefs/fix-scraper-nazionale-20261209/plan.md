# Piano — P0/P1 della review scraper nazionale

## How to resume

- Stato di partenza: `git status --porcelain` deve essere vuoto; è il primo comando, sempre.
- Gate scraper senza Docker (Docker spento, fallback documentato): `cd scraper` poi
  `python -m pytest tests/ -q`, `python -m ruff check scraper/ tests/`,
  `python -m ruff format --check scraper/ tests/`; dalla radice `make check-console`.
- Baseline `2026-12-09`: 689 test scraper verdi (junit 689/0/0). I test nuovi alzano il
  totale: non si scrivono conteggi hardcoded nella documentazione.
- Ripresa: `grep '| Stato: TODO' docs/briefs/fix-scraper-nazionale-20261209/plan.md` e si
  parte dal primo TODO la cui condizione è vera; `N/A` non si esegue.
- Blocco 0 = questo piano committato. Nessun figlio parte prima che quel commit esista.
- Prima di scrivere: skill `ponytail` livello `full`; il minimo che risolve i quattro finding,
  nessun refactor oltre.
- Trappole: i test del budget usano un orologio finto su `main_module.time`; i test delle run
  isolano `RUN_DIR` e i quattro JSON in `tmp_path` e non devono scrivere nel repo.
- Primo blocco: commit di contratto+piano, poi onda 1 (lane A1, B, C).

## Brief

> Ciclo `fix-scraper-nazionale-20261209`, base `main` @ `1ad474a` (2026-12-09).
> Fonte: `docs/reviews/v1-scraper-nazionale-20261209.md`.

### Obiettivo

Applicare i quattro finding P0/P1 della review (`main.py:342-355`, `thespace.py:178`,
`main.py:283-284`, `platform_census.py:193-247`) e lasciare i tredici P2 fuori dal ciclo.

### Vincoli

- Solo P0/P1: niente P2, niente refactor non richiesto, nessun cambio di contratto JSON.
- Etica dello scraping invariata: User-Agent del progetto, rate limit per host, nessuna run
  live in questo ciclo.
- I test descrivono il comportamento e falliscono se il comportamento si rompe.
- `docs/` aggiornato nello stesso ciclo: `architecture.md` per il comportamento nuovo e una
  riga di diario in coda a `stato-e-diario.md`.

### Decisioni chiuse

| # | Domanda | Risposta |
|---|---|---|
| D1 | Che exit code ha una run filtrata che produce film? | `1`: non è una run completa; i dati restano in `.run/partial/` e il job di produzione, che legge solo l'exit code, non seeda. |
| D2 | Dove finiscono i quattro JSON di una run filtrata? | `output/.run/partial/`; i quattro JSON finali restano intatti (fix P0 della review). |
| D3 | La run filtrata tocca `history/` e `errors.json`? | No: niente snapshot e niente `errors.json`; gli errori restano nei log e nel `movies.json` parziale. La cache per-sala si aggiorna come sempre. |
| D4 | Selezione vuota? | `main()` esce `1` prima di chiamare `run_scraper`, quindi prima di creare `output/.run/` e i JSON. |
| D5 | Che stato lascia una run filtrata? | `state.json` con `complete=false` e `reason="partial"`: una run completa dello stesso giorno può riprendere i checkpoint delle sale già fatte. |
| D6 | Come si comporta il retry dei connettori falliti col budget? | Attende al massimo il residuo (`min(RETRY_DELAY, deadline - monotonic())`); a residuo `<= 0` salta il retry e chiude con `budget_exhausted`. |

### Criteri di successo

- P0: test con 2 sale su 30 -> i quattro JSON finali byte-identici a prima, i quattro parziali
  in `.run/partial/`, exit 1. Selezione vuota -> exit 1 e nessun file creato.
- P1 budget: orologio finto, budget 10s, connettore che solleva -> tempo simulato `<= 10s`,
  una sola chiamata di `scrape()`.
- P1 The Space: `RATE_LIMITER.wait` registra `/showings/cinemas` fra gli URL spaziati.
- P1 censimento: `fetch_sample` su 200/403/errore di rete, User-Agent del progetto, 403 non
  ritentato, pacing 1 req/s.
- Gate: `pytest` scraper tutto verde, `ruff check`/`format --check`, `make check-console`.

### Fuori perimetro

- I tredici P2 della review (restano nel referto, non in questo piano).
- Run live (`make scrape`), backend, app, contatori e intestazioni stantie dei documenti.

## Passi

- 1. Committare contratto e piano (blocco 0) | files: docs/briefs/fix-scraper-nazionale-20261209/plan.md | done: `git log -1 --name-only` mostra il piano e `git status --porcelain` è vuoto | Stato: TODO
- 2. Lane A1: in `run_scraper` aggiungere `partial` (default `False`); con `partial=True` scrivere i quattro JSON in `RUN_DIR/partial/` dopo aver svuotato la cartella, saltare `save_snapshot`/`write_errors` e chiudere lo stato con `complete=False, reason="partial"`; in `main()` lista connettori vuota -> log di errore ed exit 1 prima di `run_scraper`, e `partial=bool(only_region or only_chain)` passato alla run; `ScrapeSummary.partial` e `run_exit_code` che torna 1 per una run filtrata (dopo il caso budget); aggiornare il test CLI dei filtri al nuovo contratto | files: scraper/scraper/main.py, scraper/tests/test_main_cli.py | done: `cd scraper; python -m pytest tests/test_main_cli.py tests/test_main_exit.py tests/test_run_checkpoint.py -q` verde e nessun test scrive nei JSON reali | Stato: TODO
- 3. Lane B: in `_resolve_cinema_id` sostituire `session.get` con `retry_request("get", THE_SPACE_CINEMAS_URL, session, label="THESPACE")` e aggiornare il docstring (non è più «senza retry»); aggiungere il test che intercetta `scraper.http.RATE_LIMITER.wait` e verifica `/showings/cinemas` fra gli URL spaziati | files: scraper/scraper/connectors/thespace.py, scraper/tests/test_thespace.py | done: `cd scraper; python -m pytest tests/test_thespace.py tests/test_thespace_multi.py -q` verde | Stato: DONE
- 4. Lane C: test offline di `fetch_sample` con session iniettata e `responses`: tre campioni (200, 403, errore di rete), HTML salvato solo per il 200, User-Agent del progetto su ogni richiesta, 403 non ritentato (una sola GET), pacing 1 req/s con orologio finto | files: scraper/tests/test_platform_census.py | done: `cd scraper; python -m pytest tests/test_platform_census.py -q` verde; rompere il pacing o il 403 non ritentato fa fallire il test | Stato: TODO
- 5. Lane A2 (dopo A1): test P0 nel fixture isolato — sentinelle nei quattro JSON finali, run con 2 sale su 30 via `main(["--once", "--only-chain", ...])`, exit 1, finali byte-identici, quattro parziali in `.run/partial/`; selezione vuota -> exit 1 e nessun file; test del tetto budget con orologio finto, budget 10s e connettore che solleva | files: scraper/tests/test_run_checkpoint.py | done: `cd scraper; python -m pytest tests/test_run_checkpoint.py -q` verde; senza la fix P0 e senza il cap del budget i test nuovi falliscono | Stato: TODO
- 6. Aggiornare la documentazione del comportamento: run filtrate (cartella parziale, exit 1, stato `partial`), retry del budget, venue The Space dentro `retry_request`, riga di diario in coda con commit e gate | files: docs/scraper/architecture.md, docs/stato-e-diario.md | done: `architecture.md` descrive i tre comportamenti nuovi e `stato-e-diario.md` ha la riga del ciclo | Stato: TODO
- 7. Gate finale e commit atomici dei confini: main+P0, The Space, censimento, test A2, docs; aggiornare ogni `Stato:` nello stesso commit; verificare che `git diff --stat` corrisponda ai file dichiarati | files: docs/briefs/fix-scraper-nazionale-20261209/plan.md | done: pytest scraper verde, ruff check/format verdi, `make check-console` OK, albero pulito | Stato: TODO

## Lanes

- **Lane A1** (onda 1): `scraper/scraper/main.py`, `scraper/tests/test_main_cli.py`.
- **Lane B** (onda 1): `scraper/scraper/connectors/thespace.py`, `scraper/tests/test_thespace.py`.
- **Lane C** (onda 1): `scraper/tests/test_platform_census.py`.
- **Lane A2** (onda 2, dopo A1): `scraper/tests/test_run_checkpoint.py`.
- **shared** (padre, dopo A1/A2): `docs/scraper/architecture.md`, `docs/stato-e-diario.md`,
  `docs/briefs/fix-scraper-nazionale-20261209/plan.md` (stati).

Modalità lane: albero condiviso con file disgiunti; git è vietato ai figli, committa il padre a
confini logici. Stile: `ponytail full`.

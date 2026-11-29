# Plan — P0-B: operatività del run notturno

Contratto: [`plan-brief.md`](plan-brief.md) (obiettivo, fatti, decisioni chiuse, tappi, criteri
di successo, esclusioni). Le decisioni sono approvate.

## How to resume

- Blocco 0 già committato su `main` (questo piano e il contratto). Il primo passo è il branch
  `feat/ops-observability`; nessun figlio parte prima.
- Gate: `make lint`, `make test`, `make test-scraper`, `make check-console`. Docker Desktop
  acceso. Il test dell'entrypoint gira fuori dai container:
  `python -m pytest deploy/tests -q` (venv nativo); se manca pytest, si usa la simulazione
  scritta nel passo 2.
- Trappole: (1) `run()` deve restituire il codice, non ingoiarlo; (2) il seed non deve mai partire
  da un output parziale; (3) il workflow schedulato gira solo su `main`, quindi si valida la YAML
  e si prova il comando a mano prima del merge; (4) nessuna run live e nessun deploy in questo
  ciclo.
- Ripresa a freddo: `git status --porcelain`, poi
  `grep '| Stato: TODO' docs/briefs/p0-operability/plan.md` (col pipe) e si parte dal primo TODO
  la cui condizione è vera.
- Push del branch a fine ciclo; merge su `main` e deploy a cura del padre. Review: `reviewer` +
  `reviewer-contract`; P0/P1 si correggono, i P2 si annotano nella chiusura.

## Passi

- 0. Branch `feat/ops-observability` dal `main` con il contratto già committato | files: — | done: branch attivo, `git status --porcelain` vuoto, i piani sono in storia (`git log --oneline -- docs/briefs/p0-operability`) | Stato: DONE
- 1. Esito della run scraper | files: `scraper/scraper/main.py`, `scraper/tests/test_main_exit.py` | done: `run_scraper` restituisce i film attivi; `run_exit_code(0) == 1`, `run_exit_code(3) == 0`; `__main__` esce col codice; `make test-scraper` verde | Stato: DONE
- 2. Job che non seeda un fallimento | files: `deploy/fly_entrypoint.py`, `deploy/tests/test_fly_entrypoint.py` | done: `run()` restituisce il codice; `scrape_and_seed(run_cmd=..., sleep_fn=...)` ritenta una volta a 10 min e seeda solo su scrape 0; verdi i due test (recupero al retry, nessun seed dopo due fallimenti) | Stato: DONE
- 3. Conteggi per sala nel dataset | files: `backend/app/repositories/showing_repo.py`, `backend/app/schemas/dataset.py`, `backend/app/services/dataset_service.py` | done: `GET /dataset` espone `sources[]` con slug, nome e showings, incluse le sale a 0, da una sola query aggregata | Stato: DONE
- 4. Test del dataset | files: `backend/tests/test_routers.py` | done: verdi i test — due sale, una a 0 presente in `sources`; conteggi corretti; `admin/dataset-info` coerente | Stato: DONE
- 5. Sentinella schedulata e diagnostica manuale | files: `.github/workflows/prod-health.yml`, `Makefile` | done: YAML valida; il comando `curl` + Python è provato a mano su produzione; `make health-sources` compare in `make help` | Stato: DONE
- 6. Aggiorna i documenti | files: `docs/deploy.md`, `docs/backend/api.md`, `docs/development.md`, `docs/development-windows.md`, `AGENTS.md`, `docs/stato-e-diario.md` | done: retry, sentinella, `sources[]` e comando `make health-sources` documentati anche in §Comandi canonici; diario in coda | Stato: DONE
- 7. Allinea i conteggi dei test | files: `AGENTS.md`, `README.md`, `docs/panoramica.md`, `Makefile`, `docs/development-windows.md`, `docs/stato-e-diario.md` | done: ogni numero dichiarato è uguale a `pytest -q` misurato su backend e scraper | Stato: DONE
- 8. Gate, review e push | files: — | done: `make lint`, `make test`, `make test-scraper`, `make check-console` verdi su albero pulito; `reviewer` e `reviewer-contract` senza P0/P1 aperti; branch pushato su `origin` | Stato: TODO

## Lanes

| Lane | Passi | File | Dipende da |
|---|---|---|---|
| Unica (padre, `single`) | 1-8 | scraper, deploy, backend, workflow, Makefile, docs, conteggi | 0 |

Nessuna lane parallela: job scraper e entrypoint sono accoppiati, il dataset backend è piccolo e
la documentazione dipende da entrambi. `shared`: `docs/stato-e-diario.md`, i file dei conteggi, il
commit finale.

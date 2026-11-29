# Brief — P0-B: operatività del run notturno

**Classe**: L · **Branch**: `feat/ops-observability` · **Data**: 2026-11-29
**Gate**: approvazione del piano (già data). Nessun altro stop.

**Obiettivo.** Un run notturno fallito non può più passare in silenzio, e una sala che restituisce
zero dati è visibile. Zero nuovi account: la sentinella è un workflow GitHub schedulato che legge
`/api/v1/dataset`.

## Fatti verificati (non ipotesi)

| Fatto | Prova |
|---|---|
| `run()` non restituisce il return code del sottoprocesso | `deploy/fly_entrypoint.py:34-39` |
| Il retry di 10 minuti è in pratica irraggiungibile e comunque rilancia alle 03:00 del giorno dopo | `deploy/fly_entrypoint.py:44-52` |
| Il seed gira anche se lo scrape è fallito | `deploy/fly_entrypoint.py:47-49` |
| Lo scraper esce sempre 0, anche con zero film attivi | `scraper/scraper/main.py:458-471` |
| `/dataset` espone solo i totali, non i conteggi per sala | `backend/app/schemas/dataset.py`, `dataset_service.py` |
| L'healthcheck esiste ma non è schedulato né ha un target `make` | `scraper/healthcheck.py`; `Makefile` |
| Il deploy descrive il job senza retry né sentinella | `docs/deploy.md` §Scraping notturno |

## Decisioni chiuse

1. Nessun webhook nel codice: un workflow GitHub schedulato legge `/api/v1/dataset`, fallisce su
   `is_stale`, su `showings == 0` o se **tutte** le sale sono a 0, e stampa i conteggi per sala.
   GitHub manda già l'email sul fallimento.
2. Il job ritenta una volta dopo 10 minuti; il seed gira **solo** se lo scrape è riuscito.
3. Lo scraper esce 1 solo se la run è inutilizzabile: **0 film attivi** oppure **0 fonti
   fresche** (tutti i connettori a vuoto, anche se cache e delta riempiono il merge). Gli errori
   per singola fonte restano non fatali.
4. `/dataset` aggiunge `sources[]` con tutte le sale, comprese quelle a 0.
5. La sentinella tollera un deploy vecchio senza `sources` (`.get("sources", [])`).
6. The Space non si tocca qui: decisione separata.

## Tappi ai buchi di queste scelte

| Buco | Tappo | Dove |
|---|---|---|
| Workflow eseguito prima del deploy di `sources` | lettura con `.get("sources", [])`, i totali funzionano comunque | `prod-health.yml` |
| Workflow schedulato disabilitato dopo 60 giorni di inattività | comando manuale `make health-sources` documentato | `Makefile`, `deploy.md` |
| Scrape fallito con cache piena: la run sembrerebbe «usabile» | se nessun connettore ha prodotto film, la run esce 1 anche se cache e delta riempiono il merge: il seed non parte e il DB resta vecchio | `scraper/main.py`, `deploy.md` |
| Seed fallito dopo uno scrape riuscito | il job logga l'esito; se il DB resta vecchio, la sentinella scatta a 36 h | `fly_entrypoint.py` |
| Tutte le sale chiuse per un giorno: 0 film attivi | exit 1 con log esplicito; caso raro, l'operatore vede il motivo | `scraper/main.py` |
| `os.execvp` uccide il thread del job prima del primo run | niente `exec`: `uvicorn.run` nella thread principale, thread del job vivo; test che lo verifica | `fly_entrypoint.py`, `deploy/tests` |
| Test dell'entrypoint fuori da ogni gate | `make deploy-test`, `deploy/` in `make lint` e un passo dedicato in CI | `Makefile`, `ci.yml` |

## Criteri di successo

1. Simulazione: scrape 1 → nessun seed, log `[job]`, un retry dopo 10 min; secondo 1 → stop fino
   al giorno dopo (test su `scrape_and_seed` con un runner finto). Con tutti i connettori a vuoto
   ma cache piena la run esce 1 e il seed non parte.
2. `/dataset` su un DB con 2 sale (una con spettacoli, una senza): `sources` ha 2 voci, la seconda
   a 0.
3. Workflow con YAML valida; il comando `curl` + Python provato a mano su produzione; nessun
   segreto. Un payload con tutte le sale a 0 fa fallire il passo.
4. `make lint`, `make test`, `make test-scraper`, `make deploy-test`, `make check-console` verdi.
5. Docs aggiornate e conteggi dichiarati uguali a quelli misurati.

## Esclusioni

- Licenza CloakBrowser e connettore alternativo per The Space.
- Alert istantanei (webhook/Slack), monitoraggio uptime esterno, healthcheck live in CI.
- Modifiche all'app, al seed e alle migrazioni.

Stile: full

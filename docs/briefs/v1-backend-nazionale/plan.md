# Piano - Backend alla scala nazionale

> Verificato su main (`d82b111`) il `2026-12-08`. Classe L, stile full.
> Contratto e decisioni: [plan-brief.md](plan-brief.md). Origine: richiesta utente del `2026-12-08`.

## How to resume

1. **Entry point**: `/exec docs/briefs/v1-backend-nazionale/plan.md auto`. Tre lane disgiunte;
   il passo 1 (contratto `province`) va fatto prima di tutto.
2. **Stato**: `grep '| Stato: TODO' docs/briefs/v1-backend-nazionale/plan.md`.
3. **Gate**: `make lint`, `make test` (133 test di partenza, più i nuovi). `make deploy-test` solo
   se si tocca `deploy/`: in questo ciclo non si tocca. `make test-scraper` va lanciato **solo**
   dal passo 1, perché quel passo modifica `scraper/`.
4. **Trappole**: Docker deve essere acceso (`docker compose ps`); su Windows il primo avvio
   dell'immagine backend può richiedere qualche minuto. Il DB locale è ricreabile con
   `make seed`; non si committa `backend/data/*.db`.
5. **Limiti**: nessuna fonte esterna eccetto il proxy locandine, che nei test è sempre mockato.
   Nessuna chiamata reale a un cinema o a un host di immagini durante i test.
6. **Primo blocco**: passo 1.

## Regole di blocco

Un bug reale ferma il ciclo. Un passo si chiude `DONE` solo con gate verde e nessun P0/P1 aperto;
un bug trovato durante il lavoro si corregge **prima** di passare al passo successivo, con un test
di regressione che senza il fix fallisce. Ogni componente nuovo o modificato ha il suo test
automatico: senza test il passo è rosso. Regole complete e tabella per area: `AGENTS.md`
§Regola di blocco e §Test obbligatorio per componente.

## Passi

- 0. Committare brief e piano | files: `docs/briefs/v1-backend-nazionale/plan-brief.md`, `docs/briefs/v1-backend-nazionale/plan.md` | done: `git log -1 --name-only` elenca i due file | Stato: DONE
- 1. Aggiungere `province` al contratto in un solo commit: output scraper, `validate_output.py`, colonna del modello, migrazione idempotente, seed | files: `scraper/scraper/models.py`, `scraper/scraper/config.py`, `scraper/validate_output.py`, `backend/app/models/cinema.py`, `backend/app/maintenance/migrate_cinema_province.py`, `backend/app/seed_from_json.py`, `backend/app/schemas/cinema.py` | done: `make test-scraper` e `make test` verdi, e una run di seed locale produce `province` valorizzata per le 26 sale | Stato: DONE
- 2. Indici su `cinemas.region`, `cinemas.city`, `cinemas.province`, e indice composto `showings(date, cinema_slug)` | files: `backend/app/models/cinema.py`, `backend/app/models/showing.py`, `backend/app/maintenance/migrate_indexes.py` | done: `make test` verde e un test verifica che l'indice esista (`PRAGMA index_list`) | Stato: DONE
- 3. Filtri nel repository dei cinema: regione, provincia, ricerca per nome/città, ordinamento stabile | files: `backend/app/repositories/cinema_repo.py`, `backend/tests/test_repositories_filters.py` | done: test con tre cinema di regioni diverse restituisce solo i filtrati | Stato: DONE
- 4. Filtri e limite nel repository degli spettacoli: città, regione, cinema, `limit`, `offset`, conteggio totale | files: `backend/app/repositories/showing_repo.py`, `backend/tests/test_repositories_filters.py` | done: il conteggio totale non dipende da `limit` | Stato: DONE
- 5. Esporre i filtri nei router `cinema` e `showings`, con `X-Total-Count` e validazione dei parametri | files: `backend/app/routers/cinema.py`, `backend/app/routers/showings.py`, `backend/app/services/cinema_service.py`, `backend/app/services/showing_service.py`, `backend/tests/test_routers_filters.py` | done: `GET /api/v1/showings?city=Perugia` restituisce solo Perugia e l'header `X-Total-Count` | Stato: DONE
- 6. `ETag` e `Cache-Control` sugli endpoint di lettura, con `304` su `If-None-Match` | files: `backend/app/main.py`, `backend/app/config.py`, `backend/tests/test_http_cache.py` | done: due chiamate identiche, la seconda con `If-None-Match`, risponde `304` | Stato: DONE
- 7. Rate limit per IP in memoria: 120 al minuto, `429` con `Retry-After`, esente `/health` e il proxy immagini | files: `backend/app/main.py`, `backend/app/middleware/__init__.py` (nuovo), `backend/app/middleware/ratelimit.py` (nuovo), `backend/app/config.py`, `backend/tests/test_ratelimit.py` | done: 121 richieste dallo stesso IP producono un `429` e il test non è lento (finestra simulata) | Stato: DONE
- 8. Modulo del proxy immagini: allowlist, blocco IP privati, niente redirect fuori allowlist, timeout, limite dimensione, cache su disco | files: `backend/app/services/poster_proxy.py` (nuovo), `backend/tests/test_poster_proxy.py` | done: test con transport finto: host ammesso → bytes, host non ammesso → 403, seconda chiamata → cache | Stato: DONE
- 9. Router `GET /api/v1/img/poster` con allowlist costruita dai `poster_url` del DB più `POSTER_ALLOWED_HOSTS` | files: `backend/app/routers/images.py` (nuovo), `backend/app/main.py`, `backend/app/config.py` | done: `curl "/api/v1/img/poster?u=https://example.org/x.jpg"` risponde `403` con l'allowlist vuota | Stato: DONE
- 10. Misura del payload: Roma e Milano, 8 giorni, con il limite di default | files: `docs/backend/api.md` | done: il documento riporta dimensione misurata e numero di righe per città | Stato: DONE
- 11. Aggiornare `docs/backend/api.md` e `docs/backend/architecture.md` con filtri, header, proxy, rate limit | files: `docs/backend/api.md`, `docs/backend/architecture.md` | done: ogni parametro nuovo è documentato con esempio di risposta | Stato: TODO
- 12. Diario e gate finale | files: `docs/stato-e-diario.md` | done: `make lint` e `make test` verdi, diario aggiornato | Stato: TODO

## Criteri di giudizio

- **Contratto JSON**: il passo 1 è atomico. Se si tocca `scraper/scraper/models.py` senza
  aggiornare `validate_output.py` e il seed, il passo è rosso anche se i test passano.
- **Proxy**: host non in allowlist = `403`, mai un redirect. Se un poster non è raggiungibile il
  client ha già il fallback: `404` silenzioso, nessun errore 500.
- **Rate limit**: le eccezioni sono `/health` e `/api/v1/img/*`. Un `429` non deve colpire
  l'app in condizioni normali: 120/minuto è sopra il fabbisogno di una home.
- **Città senza cinema**: lista vuota con `X-Total-Count: 0`, non `404`.

## Lanes

- **lane-db** — passi 1, 2, 3, 4, 5.
  File: `backend/app/models/`, `backend/app/maintenance/migrate_cinema_province.py`,
  `backend/app/maintenance/migrate_indexes.py`, `backend/app/repositories/`,
  `backend/app/services/cinema_service.py`, `backend/app/services/showing_service.py`,
  `backend/app/routers/cinema.py`, `backend/app/routers/showings.py`,
  `backend/app/schemas/cinema.py`, `backend/app/seed_from_json.py`,
  `backend/tests/test_repositories_filters.py`, `backend/tests/test_routers_filters.py`,
  più i tre file scraper del passo 1.
- **lane-http** — passi 6, 7.
  File: `backend/app/main.py`, `backend/app/middleware/ratelimit.py`, `backend/app/config.py`,
  `backend/tests/test_http_cache.py`, `backend/tests/test_ratelimit.py`.
- **lane-immagini** — passi 8, 9.
  File: `backend/app/services/poster_proxy.py`, `backend/app/routers/images.py`,
  `backend/tests/test_poster_proxy.py`.
- **lane-docs** — passi 10, 11.
  File: `docs/backend/api.md`, `docs/backend/architecture.md`.
- **shared** — `backend/app/main.py` e `backend/app/config.py` (possiede lane-http; lane-immagini
  chiede le righe, non le scrive), `backend/app/schemas/cinema.py` (lane-db). Nessuna lane tocca
  `backend/tests/conftest.py`.

## Prompt equivalente

```text
Esegui docs/briefs/v1-backend-nazionale/plan.md. Leggi il brief: le decisioni sono chiuse.
Il passo 1 è atomico e tocca anche scraper/: aggiorna output, validate_output.py e seed nello
stesso commit, poi lancia make test-scraper UNA volta.
Nei test il proxy immagini è sempre mockato: nessuna richiesta reale a host di locandine.
Niente coordinate in ingresso al backend: la posizione si risolve nell'app.
Gate: make lint, make test. Non toccare deploy/ (make deploy-test è N/A).
Non committare backend/data/*.db né cache.
Aggiorna docs/backend/api.md con esempi veri e docs/stato-e-diario.md.
```

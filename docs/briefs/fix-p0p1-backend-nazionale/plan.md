# Piano — P0/P1 del review backend nazionale

Contratto: [`plan-brief.md`](plan-brief.md). Le decisioni sono chiuse: il piano
non si rinegozia, si esegue.

## How to resume

- Gate del repo: `make lint`, `make test` (Docker), `cd app; npm test`, poi
  `npx expo export --platform web` dalla cartella `app`.
- Si riparte da `grep -n '| Stato: TODO' docs/briefs/fix-p0p1-backend-nazionale/plan.md`
  e dal **primo TODO la cui condizione è vera** (`N/A` non è un blocco).
- Blocco 0 già committato: contratto + piano. I figli partono solo dopo il
  blocco 1 (le settings), che è del padre.
- Trappole: il gate backend gira nell'immagine Docker (Python 3.12, SQLite
  ≥ 3.35: `DROP COLUMN` è disponibile); `make check-app-web` richiede il backend
  avviato, quindi per l'app il gate è `npm test` + export statico.
- Un figlio fallito si rilancia più stretto, dall'ultimo commit, mai da un
  albero mezzo modificato.
- Commit a fine onda con path espliciti, mai `git add -A`.

---

- 0. Committa contratto e piano | files: docs/briefs/fix-p0p1-backend-nazionale/plan-brief.md, docs/briefs/fix-p0p1-backend-nazionale/plan.md | done: `git show --stat HEAD` elenca i due file | Stato: DONE
- 1. Tre settings nuove e parsing dei proxy fidati | files: backend/app/config.py, backend/tests/test_config.py | done: `docker compose run --rm backend python -m pytest tests/test_config.py -q` verde; CSV vuoto → nessuna rete; `172.16.0.0/12, fdaa::/16` → due reti; una voce non valida solleva `ValueError` con la voce nel messaggio | Stato: DONE
- 2. Migrazioni all'avvio e stato dei due limiter | files: backend/app/main.py, backend/tests/test_lifespan_migrations.py | done: file SQLite con schema vecchio (senza `cinemas.province`) + `TestClient` → `GET /api/v1/cinema` 200 con `province: null`; togliendo le due chiamate dal lifespan il test diventa rosso (500); `app.state.poster_rate_limiter` e `app.state.trusted_proxies` esistono dopo lo startup | Stato: DONE
- 3. Chiave del limiter dall'ultimo hop non fidato e budget locandine separato | files: backend/app/middleware/ratelimit.py, backend/tests/test_ratelimit.py | done: con peer fidato due `X-Forwarded-For` diversi → due chiavi; con peer non fidato → la stessa chiave, uguale al peer; budget API esaurito, le locandine passano; 61ª locandina in un minuto → 429 | Stato: DONE
- 4. Proxy locandine: hash normalizzato, tetto cache con eviction, DNS dentro il timeout | files: backend/app/services/poster_proxy.py, backend/app/routers/images.py, backend/tests/test_poster_proxy.py, backend/tests/test_images_router.py | done: due URL che differiscono solo per il `#fragment` → un solo file; con tetto 1 KB e tre immagini da 1 KB la directory non supera 1 KB; `_resolve_addresses` che dorme 5 s con `timeout=0.05` → `PosterNotFound` in meno di 0,5 s | Stato: DONE
- 5. Guard del comando standalone di migrazione | files: backend/app/maintenance/migrate_cinema_province.py, backend/tests/test_maintenance_migrate_cinema_province.py | done: su un DB legacy `python -m app.maintenance.migrate_cinema_province` esce 0, stampa `OK: migrazione applicata` e la colonna compare | Stato: DONE
- 6. App: paginazione trasparente degli spettacoli | files: app/src/api/api.js, app/src/api/__tests__/api.test.js | done: 2 pagine finte (500 + 400, totale 900) → 900 righe, l'elemento in posizione 850 c'è, la seconda richiesta porta `offset=500`; header assente → una sola richiesta, prima pagina; `cd app; npm test` verde | Stato: DONE
- 7. Deploy: indirizzi dei proxy fidati | files: compose.prod.yaml, fly.toml | done: `compose.prod.yaml` passa `TRUSTED_PROXIES` con default `172.16.0.0/12` e un commento che spiega perché; `fly.toml` imposta `172.16.0.0/12` + `CLIENT_IP_HEADER=fly-client-ip` (criterio superato dal blocco 13: la prima versione diceva `fdaa::/16`, ma il proxy Fly arriva su IPv4 privato) | Stato: DONE
- 8. Documenti allineati al comportamento nuovo | files: docs/backend/architecture.md, docs/backend/api.md, docs/development.md, docs/deploy.md, docs/stato-e-diario.md | done: nessuna pagina dice più che le locandine sono esenti dal rate limit; le tre variabili nuove sono nella tabella di `development.md`; `stato-e-diario.md` ha la riga della sessione | Stato: DONE
- 9. Conteggio dei test allineato | files: Makefile, AGENTS.md, README.md, docs/development-windows.md, docs/panoramica.md | done: il numero letto dal gate (non indovinato) sostituisce `226` in ogni occorrenza viva; `grep -rn "226 backend\|(226)\|226 test"` non trova più i file vivi (resta solo lo storico in `stato-e-diario.md` e nel review) | Stato: DONE
- 10. Gate finale (ultimo: dopo i blocchi 11-13) | files: — | done: `make lint`, `make test`, `cd app; npm test` e `npx expo export --platform web` verdi; `git status --porcelain` vuoto | Stato: DONE
- 11. IP del client su Fly: header esplicito per deployment | files: backend/app/config.py, backend/app/main.py, backend/app/middleware/ratelimit.py, backend/tests/test_ratelimit.py, backend/tests/test_config.py, backend/tests/test_lifespan_migrations.py | done: `CLIENT_IP_HEADER` (default vuoto) letto solo da peer fidato; con peer `172.16.26.18` due `Fly-Client-IP` diversi → due chiavi; header invalido o assente → fallback sullo scan XFF; peer non fidato → header ignorato | Stato: DONE
- 12. P2 del referto nel proxy locandine | files: backend/app/services/poster_proxy.py, backend/tests/test_poster_proxy.py | done: il docstring non promette più che il thread DNS si liberi entro il tetto; i `.tmp` orfani più vecchi di un'ora vengono rimossi a ogni scrittura; un `OSError` di scrittura lascia servire i byte (test che diventa rosso se l'errore viene propagato) | Stato: DONE
- 13. Deploy e documenti allineati al client IP | files: fly.toml, backend/.env.example, docs/development.md, docs/deploy.md, docs/backend/architecture.md, docs/backend/api.md | done: `grep fdaa fly.toml` vuoto; le quattro variabili nuove sono in `.env.example`; architettura e api descrivono le due modalità (XFF con ultimo hop; header esplicito per deployment) e il client che pagina | Stato: DONE

---

## Lanes

Onda 0 (padre, prima di ogni figlio): blocco 0 e blocco 1.
`shared`: `backend/app/config.py` (blocco 1), `docs/briefs/**` (blocco 0).

**Onda 1** — sei lane, file disgiunti, tutte dopo il blocco 1:

- `lane-main`: `backend/app/main.py`, `backend/tests/test_lifespan_migrations.py` (nuovo)
- `lane-limiter`: `backend/app/middleware/ratelimit.py`, `backend/tests/test_ratelimit.py`
- `lane-poster`: `backend/app/services/poster_proxy.py`, `backend/app/routers/images.py`, `backend/tests/test_poster_proxy.py`, `backend/tests/test_images_router.py` (aggiunto in corso: spy con firma chiusa)
- `lane-migrate`: `backend/app/maintenance/migrate_cinema_province.py`, `backend/tests/test_maintenance_migrate_cinema_province.py`
- `lane-app`: `app/src/api/api.js`, `app/src/api/__tests__/api.test.js` (nuovo)
- `lane-deploy`: `compose.prod.yaml`, `fly.toml`

Barriera: gate backend + gate app, poi commit per componente (`fix(backend)`, `fix(app)`,
`fix(deploy)`), non un commit unico dell'onda: i confini logici di `AGENTS.md` vincono sul
dettaglio procedurale.

**Onda 2** — dopo il gate, il numero dei test è noto:

- `lane-docs`: `docs/backend/architecture.md`, `docs/backend/api.md`, `docs/development.md`, `docs/stato-e-diario.md`
- `lane-conteggi`: `Makefile`, `AGENTS.md`, `README.md`, `docs/development-windows.md`, `docs/panoramica.md`

`shared` fra le due: nessuno (file disgiunti; `docs/development.md` è della docs).

**Onda 3**: gate finale e review a contesto fresco (`reviewer`, `reviewer-contract`).

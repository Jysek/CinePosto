# Review — Backend alla scala nazionale

- **Verdetto**: `BLOCK`
- **Oggetto**: diff `4d1451f...HEAD` limitato al perimetro del piano — 34 file, +2949/-61 (`backend/`, contratto `province` in `scraper/`, `docs/backend/`)
- **Gate**: `verde` — `make lint` exit 0, `make test` exit 0 (226 passed in 4,87 s)
- **Base**: `4d1451f` (ultimo commit prima del ciclo), branch `feat/backend-nazionale`

```
$ make lint
All checks passed!
64 files already formatted
All checks passed!
110 files already formatted
All checks passed!
2 files already formatted

$ make test
........................................................................ [ 31%]
........................................................................ [ 63%]
........................................................................ [ 95%]
..........                                                               [100%]
226 passed, 1 warning in 4.87s
```

## Finding

- P0 | backend/app/main.py:76 | su un DB di produzione esistente (`DATABASE_URL=sqlite:////data/cineposto.db`, volume persistente) la colonna `cinemas.province` non esiste: `create_all` non altera tabelle esistenti e l'`ALTER TABLE` gira solo nel seed (`backend/app/seed_from_json.py:464`), che l'entrypoint esegue alle 09:00 (`deploy/fly_entrypoint.py:96`), non all'avvio; dopo `fly deploy` ogni endpoint che carica `Cinema` risponde `500 no such column: cinemas.province` fino al primo seed riuscito, e `docs/deploy.md` §Aggiornare non prescrive il seed | fix: nel `lifespan`, prima di `create_all`, chiamare `ensure_cinema_province_column_on_engine(engine)` e `ensure_indexes_on_engine(engine)` | done: test che apre un file SQLite con schema vecchio, avvia `TestClient` e verifica `GET /api/v1/cinema` → 200 con `province: null` (senza il fix: 500)
- P0 | backend/app/middleware/ratelimit.py:91 | la chiave è `request.client.host` e nessun hop inoltrato è fidato: `compose.prod.yaml:28` lancia uvicorn senza `--forwarded-allow-ips` (default `127.0.0.1`) e `Caddyfile:18` fa `reverse_proxy backend:8000` dalla rete bridge, quindi tutti gli utenti condividono un solo secchio da 120/min; a ~30-40 caricamenti/minuto complessivi l'app riceve `429` pur essendo nel traffico normale, e non esiste un setting per rimediare | fix: `Settings.trusted_proxies` e chiave dall'ultimo hop non fidato di `X-Forwarded-For`, altrimenti `client.host` | done: con peer fidato due `X-Forwarded-For` diversi producono due chiavi; con peer non fidato producono la stessa chiave uguale al peer
- P1 | app/src/screens/SearchTab.js:66 | la ricerca chiede la settimana intera (`getShowings({date_from,date_to})`) ma il nuovo default `limit=500` (`backend/app/routers/showings.py:33`) tronca la risposta: la finestra misura 1040 righe (`docs/backend/api.md:745`) e `cinemaNames` perde in silenzio i cinema oltre la riga 500; `app/src/api/api.js:61-65` non legge `X-Total-Count`, quindi il troncamento non è rilevabile dal client | fix: in `getShowings` esporre gli header e paginare con `offset` finché `offset < X-Total-Count` | done: test con 2 pagine finte (600 righe, totale 900) in cui un film a indice 850 mostra i suoi cinema
- P1 | backend/app/services/poster_proxy.py:249 | la chiave di cache è `sha256(url)` sull'URL grezzo: `#fragment` (mai inviato al server) e `?v=random` producono un file nuovo a ogni chiamata, e la cache non ha tetto né eviction; su `/data` (volume da 1 GB condiviso col DB, `fly.toml:9`) il riempimento porta il seed a fallire in scrittura, mentre i poster continuano a rispondere perché l'`OSError` è solo loggato (`poster_proxy.py:161`) | fix: normalizzare l'URL prima dell'hash (drop fragment) e non scrivere oltre `poster_cache_max_bytes` | done: due URL che differiscono solo per il fragment producono un solo file; con cap 1 KB e tre immagini da 1 KB la directory non supera 1 KB
- P1 | backend/app/middleware/ratelimit.py:26 | l'unico endpoint che esce in rete è esente dal limiter: un client anonimo genera richieste in uscita illimitate (5 s di timeout, 5 MB l'una, una risoluzione DNS ciascuna) senza mai incassare `429`, ed è l'amplificatore del riempimento disco qui sopra; l'esenzione è voluta dal piano (`plan.md:51`) ma senza secchio proprio è un abuso aperto | fix: dare al proxy un budget suo (es. 60/min per IP) invece dell'esenzione totale, e aggiornare il piano | done: 61 richieste a `/api/v1/img/poster` dallo stesso IP in un minuto → la 61ª è `429`
- P1 | backend/app/services/poster_proxy.py:211 | la risoluzione DNS (`asyncio.to_thread`) sta fuori dal `asyncio.timeout` aperto a riga 128 e non ha tetto: un resolver lento occupa un thread del pool anyio condiviso con tutti gli endpoint sync, e con richieste illimitate (punto precedente) bastano poche decine di richieste concorrenti per mettere in coda l'intera API | fix: avvolgere la risoluzione nello stesso `asyncio.timeout(timeout)` della richiesta | done: test con `_resolve_addresses` che dorme 5 s e `timeout=0.05` → `PosterNotFound` in meno di 0,5 s
- P1 | backend/app/maintenance/migrate_cinema_province.py:44 | il docstring e `main()` dichiarano `python -m app.maintenance.migrate_cinema_province` come uso standalone, ma manca il guard `if __name__ == "__main__": main()` presente in `migrate_indexes.py:96`, `migrate_removed_at.py:72` e `migrate_display_title.py:72`: il comando documentato importa il modulo ed esce 0 senza applicare nulla | fix: aggiungere il guard in coda al file | done: su un DB legacy senza colonna, il comando stampa `OK: migrazione applicata` e la colonna compare
- P2 | backend/app/routers/images.py:46 | `get_poster` è `async def` ma esegue una query SQLAlchemy sincrona (full scan dei `poster_url`) sul thread dell'event loop e prima del controllo di cache; gli altri router sono `def` proprio per delegare al threadpool | fix: `await run_in_threadpool(...)` e allowlist dopo il controllo di cache o memoizzata | done: con `allowed_hosts_from_db` bloccata su un `Event`, `GET /health` concorrente risponde prima che la richiesta poster sia rilasciata
- P2 | backend/app/middleware/ratelimit.py:94 | sul deploy Fly il limiter copre anche `/_expo/*` e il fallback SPA (`backend/app/main.py:182-192`), asset senza `Cache-Control`: il budget di una home non è 3 richieste come dice il piano (`plan.md:52`) | fix: applicare il limiter ai soli path `/api/` | done: 200 `GET /_expo/x.js` non consumano budget, 200 `GET /api/v1/...` sì
- P2 | backend/app/main.py:32 | `_is_cacheable_read` esige `GET`, quindi `HEAD` non riceve `ETag` né `Cache-Control` anche se Starlette lo instrada sulla stessa route | fix: accettare `("GET", "HEAD")` | done: `client.head("/api/v1/cinema")` espone lo stesso `etag` del `GET`
- P2 | backend/app/repositories/cinema_repo.py:32 | i filtri usano `lower(trim(colonna))`, quindi gli indici su `region`/`province` creati dal passo 2 non possono essere usati, e `docs/backend/architecture.md:66` dichiara il contrario; il rischio «indici mancanti» del brief chiedeva `EXPLAIN` documentato, oggi assente | fix: indici di espressione `lower(trim(...))` oppure correggere la frase del documento | done: `EXPLAIN QUERY PLAN` con `region=` riporta `USING INDEX`, con test che lo asserisce
- P2 | backend/tests/test_routers_filters.py:247 | il test dell'offset asserisce solo `len(body)==2` e il totale: se il router smettesse di propagare `offset` (mostrando la pagina zero) resterebbe verde | fix: asserire le righe esatte come fa il test gemello dei cinema (`:136`) | done: sostituendo `offset=offset` con `offset=0` in `showings.py:58` il test diventa rosso
- P2 | backend/tests/test_routers_filters.py:197 | il criterio «città senza cinema = lista vuota con `X-Total-Count: 0`, non 404» è testato solo su `/showings`; `docs/backend/api.md:260` lo promette anche su `/cinema` senza test | fix: `GET /api/v1/cinema?province=Milano` con catalogo popolato | done: `200`, `[]`, `X-Total-Count: 0`
- P2 | backend/app/config.py:22 | il commento cita «500 righe x ~870 B misurate in produzione ~= 435 KB», ma la misura documentata è su DB locale e vale 845 B/riga (`docs/backend/api.md:729-746`): due versioni della stessa prova di B3 | fix: allineare commento e §4.12 (stessi byte, righe e contesto) | done: i due numeri coincidono
- P2 | backend/app/config.py:83 | il commento cita «brief B9», ma `plan-brief.md` elenca B1-B8 e il proxy è la B5 (`plan-brief.md:25`) | fix: correggere la citazione | done: la citazione punta a una riga esistente del brief
- P2 | backend/app/maintenance/migrate_cinema_province.py:54 | il messaggio di uscita dice «la colonna province esiste gia'» (colonna `province`), refuso che confonde chi lo legge in un deploy | fix: `province` | done: il testo del messaggio nomina la colonna reale
- P2 | backend/app/repositories/showing_repo.py:60 | `list_by_date_range` e `list_by_date` (`:45`) non hanno più chiamanti di produzione (il service passa da `list_page`): restano a sembrare il percorso pubblico | fix: rimuoverli col test che li copre | done: `grep -rn "list_by_date_range" backend/app` vuoto e `make test` verde
- P2 | docs/briefs/v1-backend-nazionale/plan.md:42 | il passo 11 è `DONE` con «ogni parametro nuovo è documentato con esempio di risposta», ma `region`, `cinema_slug` e `offset` compaiono solo nelle tabelle dei parametri (`docs/backend/api.md:200-204`, `473-476`) senza esempio | fix: un esempio per i tre parametri | done: ogni parametro nuovo ha una richiesta e una risposta nel documento
- P2 (contraddizione brief-vs-codice) | docs/briefs/v1-backend-nazionale/plan-brief.md:51 vs backend/app/services/poster_proxy.py:12 | il brief promette «nessuna richiesta verso IP privati», il codice dichiara che un DNS rebinding tra risoluzione e connect «resta un limite noto»: il criterio di accettazione è assoluto, l'implementazione garantisce solo che il primo indirizzo risolto fosse pubblico | nessun fix di codice: allineare il brief al limite dichiarato, o fissare il transport all'IP validato

## Angoli senza finding

- Redirect, schema, porta e credenziali del proxy: `follow_redirects=False`, solo `https`, porta `None|443`, credenziali rifiutate (`poster_proxy.py:130`, `:180-185`); l'allowlist è controllata prima della cache, quindi un hit non la aggira.
- Limite del payload del proxy: letto in streaming con tetto, nessun buffer del corpo intero prima del controllo (`poster_proxy.py:145-149`).
- ETag/304: confronto debole conforme a RFC 9110, 304 con `ETag` e `Cache-Control` e senza `Content-Length`, esclusi admin e img (`main.py:112-136`).
- Contratto `province`: completo su output (30/30 sale), `validate_output.py`, modello, migrazione, seed, schema e documenti; le risposte preesistenti restano additive.
- `X-Total-Count`: condizioni condivise tra items e count, stesso join, indipendente da `limit`/`offset`; `date_from > date_to` → 422 anche con `date` e filtri.

Applica: `/ship applica i P0/P1 di docs/reviews/v1-backend-nazionale-2026-12-10.md`

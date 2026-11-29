# Plan — P0-A: aggregazione API e app

Contratto: [`plan-brief.md`](plan-brief.md) (obiettivo, fatti, decisioni chiuse, tappi, criteri
di successo, esclusioni). Le decisioni sono approvate.

## How to resume

- Blocco 0 già committato su `main` (questo piano e il contratto). Il primo passo è il branch
  `feat/api-aggregation`; nessun figlio parte prima.
- Gate: `make lint`, `make test`, `npx expo export --platform web`, `make check-console`.
  Docker Desktop acceso. Per l'e2e: `make up && make seed`.
- Trappole: (1) `SwipeableHero` legge `cinemaNames`, la nuova Home deve continuare a produrlo;
  (2) nel dettaglio film filtra `data.showings` alla finestra `getNext7Days()`, altrimenti il
  selettore date non evidenzia nulla; (3) non toccare `app/src/api/api.js`, `getShowings` passa
  già qualunque parametro; (4) `FilmDetail.showings` è una forward reference: aggiornare
  `FilmDetail.model_rebuild()` in `schemas/__init__.py` e il relativo commento.
- Ripresa a freddo: `git status --porcelain`, poi
  `grep '| Stato: TODO' docs/briefs/p0-api-aggregation/plan.md` (col pipe) e si parte dal primo
  TODO la cui condizione è vera.
- Nessun deploy, nessuna run live, nessuna modifica a scraper o deploy in questo ciclo.
- Push del branch a fine ciclo; merge su `main` a cura del padre. Review: `reviewer` +
  `reviewer-contract`; P0/P1 si correggono, i P2 si annotano nella chiusura.

## Passi

- 0. Branch `feat/api-aggregation` dal `main` con il contratto già committato | files: — | done: branch attivo, `git status --porcelain` vuoto, i piani sono in storia (`git log --oneline -- docs/briefs/p0-api-aggregation`) | Stato: TODO
- 1. Schema `ShowingWithCinema` e dettaglio film | files: `backend/app/schemas/showing.py`, `backend/app/schemas/film.py`, `backend/app/schemas/__init__.py`, `backend/app/routers/film.py` | done: `GET /film/{id}` espone `showings[].cinema.slug`; import di `ShowingWithCinema` dal container; `make test` verde | Stato: TODO
- 2. Range di `/showings` con un service | files: `backend/app/services/showing_service.py`, `backend/app/routers/showings.py`, `backend/app/routers/cinema.py` | done: `date` vince; range default oggi..+7; `date_from > date_to` → 422; il cinema router usa lo stesso service; `make test` verde | Stato: TODO
- 3. Test del contratto | files: `backend/tests/test_routers.py` | done: verdi i test — range = unione delle programmazioni per cinema nella stessa finestra; dettaglio con `cinema`; `date` singola invariata; range invertito 422 | Stato: TODO
- 4. Home in una chiamata, con la sala muta visibile | files: `app/src/screens/FilmsTab.js` | done: 3 GET (`dataset`, `cinema`, `showings?date=`); stessi film e filtro; `cinemaNames` valorizzato; `(nessun orario)` sulle sale a zero | Stato: TODO
- 5. Cerca in due chiamate | files: `app/src/screens/SearchTab.js` | done: 2 GET (`search` + `showings` range); stessi nomi cinema per film | Stato: TODO
- 6. Dettaglio in una chiamata | files: `app/src/screens/MovieDetailScreen.js` | done: 1 GET (`/film/{id}`); stessi gruppi/orari e salto alla prima data utile; nessun `getCinemaShowings` nel file | Stato: TODO
- 7. Aggiorna i documenti | files: `docs/backend/api.md`, `docs/app/overview.md`, `docs/stato-e-diario.md` | done: §4.6 e §4.8 documentano cinema e range; §8 «Quando caricare cosa» non parla più di una richiesta per cinema; tabella client e diario aggiornati | Stato: TODO
- 8. Allinea i conteggi dei test | files: `AGENTS.md`, `README.md`, `docs/panoramica.md`, `Makefile`, `docs/development-windows.md`, `docs/stato-e-diario.md` | done: ogni numero dichiarato è uguale a `pytest -q` misurato | Stato: TODO
- 9. Gate, review e push | files: — | done: `make lint`, `make test`, `npx expo export --platform web`, `make check-console` verdi su albero pulito; `reviewer` e `reviewer-contract` senza P0/P1 aperti; branch pushato su `origin` | Stato: TODO

## Lanes

| Lane | Passi | File | Dipende da |
|---|---|---|---|
| B — backend | 1, 2, 3 | `backend/app/schemas/showing.py`, `backend/app/schemas/film.py`, `backend/app/schemas/__init__.py`, `backend/app/routers/film.py`, `backend/app/services/showing_service.py` (nuovo), `backend/app/routers/showings.py`, `backend/app/routers/cinema.py`, `backend/tests/test_routers.py` | 0 |
| A — app | 4, 5, 6 | `app/src/screens/FilmsTab.js`, `app/src/screens/SearchTab.js`, `app/src/screens/MovieDetailScreen.js` | 0 (contratto del brief) |
| D — docs | 7 | `docs/backend/api.md`, `docs/app/overview.md`, `docs/stato-e-diario.md` | B (per gli esempi di risposta) |
| I — integrazione | 8, 9 | conteggi e verifica e2e | A, B, D |

Shared, un solo padrone (il padre): `docs/stato-e-diario.md`, i file dei conteggi, il commit
finale. Nessun figlio tocca un file di un'altra lane.

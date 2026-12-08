# Brief — P0-A: aggregazione API e app

**Classe**: L · **Branch**: `feat/api-aggregation` · **Data**: 2026-11-29
**Gate**: approvazione del piano (già data). Nessun altro stop.

**Obiettivo.** Eliminare il fan-out del client: la Home smette di fare una richiesta per cinema,
la ricerca smette di scaricare la settimana di tutte le sale per ogni query, il dettaglio film
smette di interrogare tutti i cinema per trovare i propri orari. Risultato: Home 3 GET, Cerca
2 GET, Dettaglio 1 GET, comportamento a schermo invariato. In più una sala che oggi non ha orari
non sparisce: nel filtro compare `(nessun orario)`.

## Fatti verificati (non ipotesi)

| Fatto | Prova |
|---|---|
| La Home fa 1 + 1 + N richieste per data | `app/src/screens/FilmsTab.js:64-81` — `Promise.all` su tutti i cinema |
| La ricerca rifà la stessa raffica a ogni query | `app/src/screens/SearchTab.js:53-68` |
| Il dettaglio film fa 1 + 1 + N | `app/src/screens/MovieDetailScreen.js:65-80` |
| `GET /showings?date=` esiste già e annida film e cinema | `backend/app/routers/showings.py`; `schemas/showing.py` (`ShowingDetail`) |
| Il repo ha già il range con eager loading | `showing_repo.list_by_date_range` |
| Il dettaglio film carica già il cinema | `showing_repo.list_by_film` (`joinedload(Showing.cinema)`) |
| `FilmDetail.showings` è `ShowingOut`, senza cinema | `backend/app/schemas/film.py` |
| Il client passa già qualunque parametro | `app/src/api/api.js` (`getShowings` → `buildQuery`) |
| L'hero legge `cinemaNames` | `app/src/components/SwipeableHero.js:96` |

## Decisioni chiuse

1. `GET /showings` mantiene `date` e aggiunge `date_from`/`date_to`. Se c'è `date`, vince. Default
   del range: oggi..+7 giorni. `date_from > date_to` → 422.
2. `FilmDetail.showings` passa a `ShowingWithCinema`: `cinema: CinemaOut` annidato, niente `film`
   (il padre lo ha già).
3. La ricerca usa `GET /showings?date_from&date_to` e fa match per `film.id`; `FilmOut` resta
   invariato.
4. La Home mantiene `GET /cinema` per il modal filtro: le sale senza film nella data restano
   selezionabili.
5. I default del range vivono in un nuovo `showing_service`; anche `/cinema/{slug}/showings` ci
   passa, così il file toccato non aggiunge un altro buco di layering.
6. Nel modal filtro una sala senza spettacoli nella data scelta mostra `(nessun orario)`, in
   grigio, e resta selezionabile. È la parte «The Space non sparisce» del P0.
7. Nessuna cache, ETag o paginazione in questo ciclo.

## Tappi ai buchi di queste scelte

| Buco | Tappo | Dove |
|---|---|---|
| `date` e range insieme: due verità | `date` vince e la regola è scritta in `api.md`; il range vive nel service | `showing_service.py`, `api.md` |
| Film programmato oltre i 7 giorni: il tab non si evidenzia | il dettaglio filtra `data.showings` alla finestra `getNext7Days()`, come faceva il fan-out | `MovieDetailScreen.js` |
| `/showings` giù: prima una sala poteva fallire in silenzio, ora fallisce la Home | resta lo stato di errore globale con «Riprova»; il caso «sala muta» è il label, non un errore | `FilmsTab.js` |
| Sala a zero per una fonte rotta | `(nessun orario)` nel filtro; la diagnosi per operatore arriva in P0-B | `FilmsTab.js` |
| Range ampio per la ricerca: payload più grande | 8 giorni, ~200 righe, gzip già attivo; nessuna paginazione | backend |

## Criteri di successo

1. Richieste per schermata: Home 3, Cerca 2, Dettaglio 1 (verifica dal codice e con Playwright
   sull'export web).
2. Stessi film, cinema, orari, date e filtro del seed attuale.
3. Test backend nuovi: range = unione delle programmazioni per cinema nella stessa finestra;
   dettaglio con `showings[].cinema`; `date` singola invariata; range invertito 422.
4. `make lint`, `make test`, `npx expo export --platform web` e `make check-console` verdi.
5. Docs allineate nello stesso ciclo e conteggi dei test dichiarati uguali a quelli misurati.

## Esclusioni

- The Space (licenza o alternativa): decisione separata.
- `/dataset` con i conteggi per sala: ciclo P0-B.
- Cache offline, preferiti, TypeScript, migrazioni.
- Scraper e deploy: non si toccano.

Stile: full

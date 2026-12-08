# Brief — Verifica 360° fonti vs app: programmazione, metadati e schede, solo diagnosi

> Verificato su `main` (`f4543ad`) il `2026-12-02`. Classe `L`, stile `full`.
> Contesto: [`docs/panoramica.md`](../../panoramica.md),
> [`docs/scraper/copertura.md`](../../scraper/copertura.md),
> [`docs/scraper/architecture.md`](../../scraper/architecture.md),
> [`docs/backend/schema-mapping.md`](../../backend/schema-mapping.md),
> [`docs/backend/api.md`](../../backend/api.md), [`docs/app/overview.md`](../../app/overview.md).
> Piano di esecuzione: [`plan.md`](plan.md).

## Obiettivo

Per tutte e 26 le sale del registro, sulle 8 date `D..D+7` (`D` = giorno dell'audit):

1. ogni coppia **(film, data, orario)** pubblicata dal sito compare in produzione con la stessa
   data e lo stesso orario, e ogni voce in produzione ha riscontro nel sito;
2. ogni film ha **metadati giusti e coerenti**: titolo, trama, durata, regia, generi, anno,
   titolo originale, poster;
3. ogni spettacolo conserva **sala, lingua e attributi** (3D, VOS, ...) quando la fonte li
   pubblica;
4. nessun **doppione**: né la stessa scheda film, né lo stesso spettacolo ripetuto;
5. la **scheda di ogni sala** (nome, indirizzo, sito, telefono) coincide con quanto il cinema
   dichiara;
6. la **web app di produzione** mostra le stesse cose dell'API: matrice 26×7, dettagli film,
   ricerca e filtri.

Il risultato è un referto con prove riproducibili. **Nessun fix**: le correzioni sono il ciclo
successivo.

## Eredità del ciclo precedente

Le decisioni **1-21** di
[`../verifica-siti-vs-app/plan-brief.md`](../verifica-siti-vs-app/plan-brief.md) restano valide
tranne dove questa le sostituisce: verità = sito ufficiale (CineMap solo ripiego dichiarato),
app = produzione `https://cineposto.fly.dev`, orari esatti in `Europe/Rome`, match titoli
conservativo senza `fuzzy_match`, mezzanotte sulla data etichettata dal sito, etica delle
richieste, materiali in `%TEMP%`, referto con prova.

La **decisione 17 (correzioni) non si applica**: qui non si tocca codice, config, JSON o DB.

## Decisioni nuove (chiuse il 2026-12-02)

22. **Finestra**: **8 date** `D..D+7` per siti e API (sostituisce la decisione 3 del brief
    precedente). La UI resta a **7 date** (`D..D+6`). I dati di `D+7` si confrontano e si
    riportano come **informativi**, mai come difetto della UI.
23. **Campi**: tutto ciò che l'app mostra o espone.
    - film: titolo, trama, durata, regia, generi, anno, titolo originale, poster;
    - spettacolo: data, orario, sala, lingua, attributi;
    - sala: nome, indirizzo, sito, telefono.
    Un campo **non pubblicato dal sito** è «non pubblicato», non un difetto. Una trama con parole
    diverse ma lo stesso film è **P2 informativo**; se descrive un altro film è **P1**.
24. **Due run complete** (A e B) degli stessi URL, con la lane UI in mezzo. Un delta è finding
    solo se compare in **entrambe**; A-only = *drift*, B-only = *comparsa tardiva*. Se
    l'intervallo è inferiore a 30 minuti, il referto dichiara il controllo drift «debole».
25. **Superfici**: siti ufficiali + API di produzione + web app di produzione. L'app nativa non
    viene pilotata: condivide la codebase con il web.
26. **Zero fix**: nessun file di codice, config, JSON o DB. I difetti confermati vanno nel
    referto e in `problemi-aperti.md`; le voci risolte si cancellano.
27. **Avvio**: l'audit può partire a qualunque ora. Se parte **dopo le 14:00**, `D0` è «non
    valutabile» (i siti hanno già rimosso la giornata); se parte prima, `D0` si giudica solo
    sugli orari futuri ed è «parziale». **Nessun nuovo scrape**: la produzione resta quella
    dell'ultima run.
28. **Scheda sala**: si confronta solo con ciò che il sito del cinema dichiara; assenza =
    «non pubblicato».
29. **Referto**: `docs/reviews/verifica-360-fonti-app-<D>.md`, con intestazione
    `> Verificato su <sha> (<data>).`; matrice 26×8 sito/API, matrice 26×7 UI, tabella metadati
    per film, tabella poster, tabella doppioni, tabella schede sala, finding P0/P1/P2 con prova
    (`file:riga` oppure URL + esito).
30. **Materiali**: `%TEMP%\cineposto-verifica-360\<D>\` (run A in `A\`, run B in `B\`, UI in
    `ui\`). Nel repo entrano solo il referto e la documentazione.

## Fatti verificati il 2026-12-02 (22:1x Europe/Rome)

- `main` = `f4543ad`, albero pulito.
- `GET /health` = `{"status":"ok"}`; `GET /api/v1/dataset`: `latest_scraped_at` =
  `2026-12-02T20:03:41Z`, `age_hours` = 2.07, `is_stale` = `false`, **1042 spettacoli**,
  **26 cinema**.
- `GET /api/v1/showings?date_from=2026-12-02&date_to=2026-12-09`: **754 righe**.
- Finestra UI: `getNext7Days()` in `app/src/utils/dates.js` = 7 date; lo scraper ne produce 8.
- Campi reali: `scraper/scraper/models.py` (`Film`: `description`, `genres`, `duration`,
  `director`, `original_title`, `year`, `poster`; `Showing`: `screen`, `language`,
  `session_attributes`). `app/src/screens/MovieDetailScreen.js` mostra trama, durata, regia,
  generi, poster, lingua e sala.
- Endpoint: `/api/v1/{cinema, cinema/{slug}, cinema/{slug}/showings, film/{id}, film/search,
  showings, dataset, health}`.
- Playwright MCP configurato (`@playwright/mcp`); ripiego `npx playwright` in `%TEMP%`.
- Referto precedente `docs/reviews/verifica-siti-vs-app-2026-12-02.md`: 22/26 sale identiche,
  fix poster Monicelli e fusione 13/52 già fatti, Esperia HOME/Hexe ancora aperto, titoli
  cosmetici P2.
- Gate del repo: `make check-console`, ruff check/format backend+scraper+deploy, pytest backend
  (114), scraper (471, 1 `xfail`), deploy (7), `npx expo export --platform web`,
  `npx expo-doctor`.
- Sale mute oggi: Astra San Giustino, Don Bosco, Ed Lewis, Sant'Angelo (0 spettacoli).

## Vincoli

- Nessuna dipendenza nuova, nessun cambio al contratto JSON o API.
- Nessun file di codice, config, JSON committato o DB toccato.
- Non si committano snapshot, screenshot, script di audit o `scraper/output/_prod_*.json`.
- Italiano in commenti, commit, referto.
- Documentazione: solo referto + `problemi-aperti.md` + `stato-e-diario.md`.
- Rispetto delle fonti: una GET per pagina per run (API: una per data), 1 req/s per host, massimo
  3 tentativi, User-Agent del progetto, nessun `make scrape`, seed o deploy.

## Criteri di successo

1. La matrice **26×8** sito/API è completa: ogni cella ha conteggi e verdetto.
2. La matrice **26×7** della UI è completa: ogni cella ha i titoli visti e il confronto con l'API.
3. Ogni film della finestra ha un verdetto **per campo** (giusto, diverso, non pubblicato).
4. Ogni candidato doppione è «confermato» o «falso positivo» con motivo.
5. Ogni delta è classificato con le due run: finding solo se presente in A e in B.
6. Zero righe non giudicate: ogni voce è «ok», «informativa» o un finding con prova.
7. Zero fix: i difetti nuovi stanno in `problemi-aperti.md` con prova e data.
8. `main = origin/main`, riga di diario, nessun segreto o materiale di audit nel commit.

## Esclusioni

- Sale non integrate, arene e rassegne estive.
- App nativa su device/emulatore.
- Correzioni, refactor, aggiornamento dipendenze, modifiche alla CI.
- Nuovo scrape, seed, reimport o deploy in produzione.
- Campi che nessuna fonte pubblica (restano «non valutabili»).
- Link di acquisto, trailer e contenuti promozionali non presenti nel contratto.

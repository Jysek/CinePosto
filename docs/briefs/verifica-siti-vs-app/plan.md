# Piano — Verifica siti delle sale vs app: programmazione, locandine, doppioni

> Verificato su `main` (`191972d`) il `2026-12-02`. Classe `L`, stile `full`.
> Contratto e decisioni: [plan-brief.md](plan-brief.md). Origine: richiesta utente del
> 2026-12-02 («verifica con Playwright se film, orari, immagini e doppioni dei siti dei cinema
> sono giusti e tutti nell'app»).

## How to resume

- Entry point: `/exec docs/briefs/verifica-siti-vs-app/plan.md auto` (le 5 lane fonti e la lane UI
  sono disgiunte; il padre fa preflight, diff, poster, doppioni, referto, fix e chiusura).
- Stato: `Select-String -Path docs\briefs\verifica-siti-vs-app\plan.md -Pattern 'Stato: TODO'`.
  Si parte dal primo `TODO` con condizione vera; `N/A` non è un blocco.
- Gate: `make lint`, `make test`, `make test-scraper`, `make deploy-test`, `make check-console`;
  `make check-app-web` solo se cambia l'app. Docker spento: da `scraper/` e `backend/`
  `python -m pytest tests/ -q` e `python -m ruff check ...`.
- Ambiente: PowerShell, non bash; usare `curl.exe`, non `curl` (alias di `Invoke-WebRequest`).
  Scrivere JSON con `-Encoding utf8`. Docker può essere spento; l'audit non lo richiede.
- Browser: Playwright MCP; se manca, `npx playwright` in `%TEMP%`, mai nel repo.
- Accesso: produzione `https://cineposto.fly.dev`; The Space risponde `403` da datacenter → CineMap
  marcato «indiretto». Siti: 1 GET per pagina, 1 req/s per host, 3 tentativi, UA
  `PROJECT_USER_AGENT` (`scraper/scraper/config.py:512`). Mai `make scrape`.
- Primo blocco: passo 1 (preflight + snapshot API), poi le lane in parallelo.

## Fatti di partenza (2026-12-02)

- Produzione: 26 cinema, 994 spettacoli, `is_stale=false`, run `2026-12-02T17:42Z`.
- Finestra (oggi..+6): 687 righe `showings`, 53 film distinti, 1 senza poster (`film/62`).
- Sospetto doppione `film/13` «La notte delle fragole» / `film/52` «LA NOTTE FRAGOLE».
- Mute: Astra San Giustino, Don Bosco, Ed Lewis, Sant'Angelo. Astra Gubbio: 1 spettacolo.
- Sessione serale: la giornata odierna è «parziale» se il preflight parte dopo le 14:00.

## Metodo di estrazione per sala

| Sala (slug) | Pagina da leggere | Estrazione indipendente | Note |
|---|---|---|---|
| `postmodernissimo` | `https://www.postmodernissimo.com/` (+ `/settimana`) | Playwright: testo visibile + screenshot; RSC solo per conferma | non usare il parser del connettore come verità |
| `the-space-corciano` | API `showings/cinemas/{id}/films?showingDate=` (venue 1027) + pagina `/cinema/corciano/al-cinema` | JSON grezzo; fallback JSON-LD CineMap | 7 date; `403` da datacenter |
| `the-space-terni` | come sopra, venue 1006 | come sopra | 7 date |
| `uci-perugia` | `https://myuci---uci-backend-production-nfluwp7wga-oc.a.run.app/api/theatres/uci-cinemas-perugia/programming/{date}` | JSON grezzo (`screens[].<formato>[].performances[]`) | 7 date; il path pubblico su `ucicinemas.it` dà 404 |
| `cinema-zenith` | `https://cinemazenith.it/` (fallback `/programmazione-settimana/`) | JSON-LD `ScreeningEvent` (`startDate`, `workPresented.name`) | parser locale, non `schema_org.py` |
| `nuovo-cinema-castello` | `https://www.nuovocinemacastello.it/` | JSON-LD `ScreeningEvent` | idem |
| `cinema-teatro-concordia` | `https://www.cineconcordia.it/` | microdata `[itemprop=startDate]` + `workPresented` | idem |
| `cinema-metropolis` | homepage + ogni `/films/<slug>/` linkata | microdata `startDate` + titolo | ~10 richieste |
| `cinema-esperia` | `https://www.cinemaesperiabastia.it/` | microdata `ScreeningEvent` | |
| `cinema-nido-dell-aquila` | `https://www.cinemanidodellaquila.it/` | microdata `ScreeningEvent` | |
| `cinema-caporali` | `https://www.nuovocinemacaporali.it/` | microdata `ScreeningEvent` | |
| `cinema-melies` | `https://www.cinegatti.it/sale/cinema-melies/` | microdata `ScreeningEvent` | piattaforma CineGatti |
| `sant-angelo-cinematografo` | `https://www.cinegatti.it/sale/cinema-sant-angelo/` | microdata `ScreeningEvent` | può essere vuota: va dimostrato |
| `nuovo-cinema-carpine` | `https://www.cinegatti.it/sale/nuovo-cinema-carpine/` | microdata `ScreeningEvent` | «IN ALLESTIMENTO»: 0 orari è coerente |
| `multisala-politeama-clarici` | `https://www.cinemaclarici.it/backend/movies.json` | JSON ufficiale, chiave `Politeama` | una GET, due sale |
| `multisala-supercinema-clarici` | come sopra | chiave `Supercinema` | |
| `cinema-astra-gubbio` | `https://www.cinemaastra.com/` (+ `/movies/`) | HTML WordPress | nessun dato strutturato |
| `cinema-sala-frau` | `https://cinemasalafrau.it/category/in-programmazione/` + pagine film | HTML WordPress | senza `www` |
| `cinema-sala-pegasus` | `https://www.cinemasalapegasus.it/` | HTML Visual Composer (titoli + righe giorno/orario) | |
| `cinema-monicelli` | `https://www.cinemanarni.com/` | HTML: tabella orari in homepage | PDF mensile solo se la tabella non copre la finestra |
| `multisala-corso` | `https://www.cinetusciavillage.it/mco` | HTML CineTuscia | `ferretticinema.it` è un iframe |
| `politeama-lucioli` | `https://www.cinemapoliteamaterni.it/` + schede film | HTML: indice + `.turn` `GIO 26/11/2026 20:45` | |
| `cinema-don-bosco` | `https://www.educareallavitabuona.it/` → CineMap | Google Sites senza dati strutturati; CineMap JSON-LD | ripiego dichiarato, omonimi da evitare |
| `cinema-ridotto-assisi` | `https://www.16noniassisi.it/programmazione/` | JSON-LD `ScreeningEvent` | |
| `cinema-teatro-astra-san-giustino` | `https://www.astrazioni.net/programmazione/` | HTML WordPress (view `view-eventi-astra`) | se vuota, la sala è muta per davvero |
| `cinema-ed-lewis` | nessun sito; `https://comune.montone.pg.it/eventi` | HTML eventi comunali, prima pagina | il programma esce sui social: limite dichiarato |

Regole comuni: una GET per pagina (API: una per data), `timeout` 20 s, massimo 3 tentativi,
`sleep` 1 s per host, snapshot grezzo **prima** del parsing. Data non pubblicata = «non
pubblicata», non si inventano orari. `extraction` ∈ `jsonld | microdata | api | rendered |
cinemap | html | none`.

## Schema della tupla (contratto fra le lane)

```json
{
  "cinema_slug": "postmodernissimo",
  "source_url": "https://www.postmodernissimo.com/",
  "fetched_at": "2026-12-03T08:10:00+01:00",
  "extraction": "rendered",
  "film_title": "Fjord",
  "date": "2026-12-03",
  "time": "16:15"
}
```

`date` è la data etichettata dal sito; `time` è `HH:MM` in `Europe/Rome`. Una tupla per orario.

## Passi

- 0. Committa brief e piano | files: docs/briefs/verifica-siti-vs-app/plan-brief.md,docs/briefs/verifica-siti-vs-app/plan.md | done: commit atomico su `main`, albero pulito | Stato: DONE
- 1. Preflight e snapshot app: `/health`, `/dataset`, `/cinema`, `/showings?date_from=D&date_to=D+6`; calcolo di D, freschezza, giornata parziale; tuple e inventario film | files: `%TEMP%\cineposto-verifica\<D>\preflight.json,app.json,app_tuples.json,films.json` | done: `health=ok`; `latest_scraped_at` e `age_hours` scritti; D e `date_to=D+6`; `films.json` ha esattamente i `film.id` distinti di `app_tuples.json`; se ora > 14:00 o `is_stale`, il preflight dichiara la giornata «parziale» | Stato: DONE
- 2. Fonte PostModernissimo: homepage + settimana, testo visibile e screenshot | files: `%TEMP%\cineposto-verifica\<D>\fonti\postmodernissimo\*`,`fonti-1.json` | done: una tupla per ogni (film, data, orario) visibile nelle date pubblicate; `extraction=rendered`; screenshot salvato; nessun uso del parser del connettore | Stato: TODO
- 3. Fonte The Space Corciano e Terni: API per venue × 7 date, fallback CineMap | files: `%TEMP%\cineposto-verifica\<D>\fonti\the-space-*\*`,`fonti-1.json` | done: 2/2 venue con tuple per ogni data pubblicata o `403` documentato + CineMap marcato `cinemap`; una richiesta per data | Stato: TODO
- 4. Fonte UCI Perugia: API Cloud Run × 7 date | files: `%TEMP%\cineposto-verifica\<D>\fonti\uci-perugia\*`,`fonti-1.json` | done: 7 date lette, tuple con formato/sala conservati, `extraction=api` | Stato: TODO
- 5. Fonte Zenith, Castello, Concordia: JSON-LD e microdata | files: `%TEMP%\cineposto-verifica\<D>\fonti\cinema-zenith\*,fonti\nuovo-cinema-castello\*,fonti\cinema-teatro-concordia\*`,`fonti-2.json` | done: 3/3 sale con tuple; date non pubblicate elencate; ogni tupla ha `source_url` e `fetched_at` | Stato: TODO
- 6. Fonte Metropolis: homepage + pagine `/films/<slug>/` | files: `%TEMP%\cineposto-verifica\<D>\fonti\cinema-metropolis\*`,`fonti-2.json` | done: una richiesta per film linkato; tuple per ogni data pubblicata; `extraction=microdata` | Stato: TODO
- 7. Fonte Esperia, Nido dell'Aquila, Caporali: microdata `ScreeningEvent` | files: `%TEMP%\cineposto-verifica\<D>\fonti\cinema-esperia\*,fonti\cinema-nido-dell-aquila\*,fonti\cinema-caporali\*`,`fonti-3.json` | done: 3/3 sale con tuple o 0 orari dimostrato sul grezzo | Stato: TODO
- 8. Fonte CineGatti: Méliès, Sant'Angelo, Carpine | files: `%TEMP%\cineposto-verifica\<D>\fonti\cinema-melies\*,fonti\sant-angelo-cinematografo\*,fonti\nuovo-cinema-carpine\*`,`fonti-3.json` | done: 3/3 lette; per Sant'Angelo e Carpine la frase di sala chiusa/allestimento è citata dal grezzo | Stato: TODO
- 9. Fonte Clarici: `movies.json` per Politeama e Supercinema | files: `%TEMP%\cineposto-verifica\<D>\fonti\multisala-*-clarici\*`,`fonti-4.json` | done: una GET, tuple separate per le due chiavi di sala, `extraction=api` | Stato: TODO
- 10. Fonte Astra Gubbio, Sala Frau, Pegasus: HTML | files: `%TEMP%\cineposto-verifica\<D>\fonti\cinema-astra-gubbio\*,fonti\cinema-sala-frau\*,fonti\cinema-sala-pegasus\*`,`fonti-4.json` | done: 3/3 lette; per Frau la categoria `in-programmazione` è citata con la sua data; nessun orario dedotto da prezzi | Stato: TODO
- 11. Fonte Monicelli, Corso, Lucioli: HTML e tabelle | files: `%TEMP%\cineposto-verifica\<D>\fonti\cinema-monicelli\*,fonti\multisala-corso\*,fonti\politeama-lucioli\*`,`fonti-4.json` | done: 3/3 lette; Lucioli con una richiesta per scheda film linkata; date etichettate dal sito | Stato: TODO
- 12. Fonte Don Bosco, Ridotto, Astra San Giustino, Ed Lewis: ripiego CineMap, JSON-LD e verifica delle mute | files: `%TEMP%\cineposto-verifica\<D>\fonti\cinema-don-bosco\*,fonti\cinema-ridotto-assisi\*,fonti\cinema-teatro-astra-san-giustino\*,fonti\cinema-ed-lewis\*`,`fonti-5.json` | done: per ognuna delle 4 sale il grezzo dimostra «0 orari pubblicati» oppure produce tuple; Don Bosco marcato `cinemap`, Ed Lewis `html`/`none` con il limite scritto | Stato: TODO
- 13. Merge delle fonti e diff per (sala, data): insiemi di orari, classificazione di ogni delta, verifica manuale sui grezzi | files: `%TEMP%\cineposto-verifica\<D>\fonti.json,diff.md,findings.json` | done: 26 sale × 7 date con conteggi sito/app; ogni delta è `ok`, `informativo` o finding con prova; nessuna riga non giudicata | Stato: DONE
- 14. Doppioni: schede film e spettacoli ripetuti; dry-run `python -m app.maintenance.dedup_films` se il DB locale è disponibile | files: `%TEMP%\cineposto-verifica\<D>\doppioni.md`,findings.json | done: ogni coppia candidata (chiave+anno, `wikidata_id`, somiglianza, orario ripetuto) è «confermata» o «falso positivo» con motivo e prova; il caso 13/52 è chiuso | Stato: DONE
- 15. Poster HTTP: per ogni film della finestra, status, `content-type`, byte e dimensioni | files: `%TEMP%\cineposto-verifica\<D>\posters.json`,findings.json | done: 53/53 URL con esito; elenco dei mancanti e dei non-immagine; nessun URL esterno non-poster richiesto più di una volta | Stato: DONE
- 16. Foglio contatti e giudizio visivo delle locandine | files: `%TEMP%\cineposto-verifica\<D>\posters-sheet.html,ui\posters.png,posters-visual.md` | done: ogni film ha un verdetto «ok / sbagliato / da rivedere» con motivo; zero film non giudicati | Stato: DONE
- 17. UI matrice, data D+0: 26 filtri cinema contro l'API, card della `MovieGrid`, console | files: `%TEMP%\cineposto-verifica\<D>\ui\ui.json,ui\<D+0>.png` | done: 26 celle registrate con i titoli visibili; ogni cella coincide con l'API o è un finding; un errore console nuovo è annotato | Stato: DONE
- 18. UI matrice, data D+1 | files: `%TEMP%\cineposto-verifica\<D>\ui\ui.json,ui\<D+1>.png` | done: come il passo 17 per D+1 | Stato: DONE
- 19. UI matrice, data D+2 | files: `%TEMP%\cineposto-verifica\<D>\ui\ui.json,ui\<D+2>.png` | done: come il passo 17 per D+2 | Stato: DONE
- 20. UI matrice, data D+3 | files: `%TEMP%\cineposto-verifica\<D>\ui\ui.json,ui\<D+3>.png` | done: come il passo 17 per D+3 | Stato: DONE
- 21. UI matrice, data D+4 | files: `%TEMP%\cineposto-verifica\<D>\ui\ui.json,ui\<D+4>.png` | done: come il passo 17 per D+4 | Stato: DONE
- 22. UI matrice, data D+5 | files: `%TEMP%\cineposto-verifica\<D>\ui\ui.json,ui\<D+5>.png` | done: come il passo 17 per D+5 | Stato: DONE
- 23. UI matrice, data D+6 | files: `%TEMP%\cineposto-verifica\<D>\ui\ui.json,ui\<D+6>.png` | done: come il passo 17 per D+6 | Stato: DONE
- 24. UI dettagli film 1/4: i film dell'inventario in ordine di `id`, primo quarto | files: `%TEMP%\cineposto-verifica\<D>\ui\ui.json,ui\detail-<id>.png` | done: per ogni film del blocco titolo giusto, poster presente con `naturalWidth > 0` e URL uguale all'API, orari della data selezionata uguali all'API | Stato: DONE
- 25. UI dettagli film 2/4 | files: `%TEMP%\cineposto-verifica\<D>\ui\ui.json,ui\detail-<id>.png` | done: come il passo 24 | Stato: DONE
- 26. UI dettagli film 3/4 | files: `%TEMP%\cineposto-verifica\<D>\ui\ui.json,ui\detail-<id>.png` | done: come il passo 24 | Stato: DONE
- 27. UI dettagli film 4/4 | files: `%TEMP%\cineposto-verifica\<D>\ui\ui.json,ui\detail-<id>.png` | done: come il passo 24 | Stato: DONE
- 28. UI ricerca e console: tre titoli (multi-sala, con apostrofo/accento, urlato) | files: `%TEMP%\cineposto-verifica\<D>\ui\search.json,ui\search-*.png` | done: 3/3 ricerche trovano il film giusto; nessun errore console nuovo | Stato: DONE
- 29. Fix dei soli finding P0/P1 confermati, uno per commit logico | files: scraper/scraper/connectors/<sala>.py,scraper/tests/test_<sala>.py,scraper/scraper/title_aliases.py,scraper/tests/test_title_aliases.py (o il file backend indicato dal finding in `findings.json`) | done: per ogni fix, test rosso sul codice vecchio e verde sul nuovo; re-diff offline della sola sala/data colpita senza il delta; `findings.json` aggiornato con il commit. Se non ci sono finding P0/P1: `N/A` con la frase nel referto | Stato: DONE
- 30. Referto | files: docs/reviews/verifica-siti-vs-app-<D>.md | done: verdetto, metodo (ora, `latest_scraped_at`, fonti indirette), tabella delle 26 sale, matrice 26×7, tabella poster, tabella doppioni, finding P0/P1/P2 con prova e `file:riga`, limiti dichiarati; commit atomico del solo referto | Stato: DONE
- 31. Chiusura: problemi aperti, diario, documenti dell'area toccata, gate, push | files: docs/problemi-aperti.md,docs/stato-e-diario.md + i documenti dell'area dei fix | done: voci risolte cancellate e voci nuove con prova; riga di diario; `make lint`, `make test`, `make test-scraper`, `make deploy-test`, `make check-console` verdi (+ `make check-app-web` se tocco l'app); nessun segreto/snapshot nel commit; `main = origin/main` | Stato: TODO

## Criteri di giudizio

| Classe | Significato | Gravità | Dove si scrive |
|---|---|---|---|
| `mancante` | (film, data, orario) futuro sul sito e assente in app | P1; P0 se manca un'intera sala o un'intera data | `diff.md` → `findings.json` → referto |
| `extra` | voce in app che il sito non pubblica per quella data | P1 se la data è pubblicata dal sito; altrimenti «non valutabile» | idem |
| `orario` | stesso film e data, insieme di orari diverso | P1 | idem |
| `titolo` | stesso film riconoscibile, forma diversa/troncata | P2; P1 se il film è un altro | idem |
| `fuso` | due film del sito in una sola scheda | P1 | idem |
| `sdoppiato` | un film del sito in due schede | P1 | `doppioni.md` → referto |
| `sala` | voci attribuite alla sala sbagliata | P0 | `diff.md` → referto |
| `data` | orario sotto la data sbagliata (mezzanotte) | P1 | idem |
| `informativo` | orario passato sparito dal sito, o data non pubblicata | nessuna | `diff.md` |
| `poster-mancante` | `poster_url` assente ma la sorgente non ne pubblica | P2; P1 se la sorgente lo pubblica | `posters.json` → referto |
| `poster-rotto` | URL 4xx/5xx, non-immagine o 0 byte | P1 | idem |
| `poster-sbagliato` | immagine di un altro film | P1 | `posters-visual.md` → referto |
| `doppione-spettacolo` | stessa `(sala, data, orario)` due volte | P1 | `doppioni.md` → referto |
| `sala-muta` | il sito pubblica e l'app non ha nulla | P0 | `diff.md` → referto |

Un `extra` su una data che il sito non pubblica è «non valutabile», non un difetto. Una sala muta
sul sito e in app è coerente: si cita come tale, non come finding.

## Lanes

- **fonti-1** — passi 2, 3, 4. PostModernissimo, The Space ×2, UCI. Scrive solo in
  `%TEMP%\cineposto-verifica\<D>\fonti\...` e `fonti-1.json`.
- **fonti-2** — passi 5, 6. Zenith, Castello, Concordia, Metropolis. Stessa directory, file
  disgiunti, `fonti-2.json`.
- **fonti-3** — passi 7, 8. Esperia, Nido, Caporali, CineGatti ×3. `fonti-3.json`.
- **fonti-4** — passi 9, 10, 11. Clarici ×2, Astra Gubbio, Frau, Pegasus, Monicelli, Corso,
  Lucioli. `fonti-4.json`.
- **fonti-5** — passo 12. Don Bosco, Ridotto, Astra San Giustino, Ed Lewis. `fonti-5.json`.
- **ui** — passi 17-28. Matrice 26×7, dettagli film, ricerca. Scrive solo in
  `%TEMP%\cineposto-verifica\<D>\ui\`.
- **padre** — passi 1, 13, 14, 15, 16, 29, 30, 31: preflight, merge e diff, doppioni, poster,
  referto, fix, chiusura, commit.
- **shared** — nessun file di repo conteso durante le lane. Il contratto è lo schema della tupla e
  la directory `%TEMP%\cineposto-verifica\<D>\`, creati dal padre prima di lanciare le lane.
  `docs/`, `scraper/` e `backend/` sono del padre: nessuna lane li tocca. Il caso 13/52 di
  `doppioni.md` è del padre, non della lane UI.

## Cosa non si committa

`%TEMP%\cineposto-verifica\<D>\` per intero, `scraper/output/_prod_*.json`, screenshot, script di
audit, `.env`, DB. Nel repo entrano solo piano, brief, referto, fix e documenti aggiornati.

## Prompt equivalente

```text
Esegui docs/briefs/verifica-siti-vs-app/plan.md dal primo passo con Stato: TODO.
Leggi prima plan-brief.md e la sezione How to resume. D = oggi in Europe/Rome.
Non eseguire make scrape, seed o deploy. Non committare %TEMP%, screenshot o scraper/output/_prod_*.
Una GET per pagina, 1/s per host, massimo 3 tentativi, UA del progetto.
The Space: se 403 da datacenter, CineMap marcato "indiretto". Fonte muta: "non valutabile".
Le lane scrivono solo in %TEMP%\cineposto-verifica\<D>\; docs/, scraper/ e backend/ sono del padre.
Prima il passo 1, poi le lane; il diff (13) aspetta tutte le fonti.
```

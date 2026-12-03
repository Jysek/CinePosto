# Piano — Verifica 360° fonti vs app (solo diagnosi)

> Verificato su `main` (`f4543ad`) il `2026-12-02`. Classe `L`, stile `full`.
> Contratto e decisioni: [plan-brief.md](plan-brief.md). Origine: richiesta utente del
> 2026-12-02 («naviga ogni sito con Playwright, salva i dati e confrontali con i nostri a 360°,
> per trovare i problemi, non risolverli»).

## How to resume

- Entry point: `/exec docs/briefs/verifica-360-fonti-app/plan.md auto` (6 lane fonti + 1 lane UI
  su file disgiunti; il padre fa preflight, merge, metadati, poster, schede, referto, chiusura).
- Stato: `Select-String -Path docs\briefs\verifica-360-fonti-app\plan.md -Pattern 'Stato: TODO'`.
  Si parte dal primo `TODO` con condizione vera; `N/A` non è un blocco.
- Gate: ciclo **solo documentazione** → `N/A`. Se un file di codice cambia (non deve), fermarsi:
  `make lint`, `make test`, `make test-scraper`, `make deploy-test`, `make check-console`,
  `make check-app-web`.
- Ambiente: PowerShell, non bash; `curl.exe`, non `curl` (alias di `Invoke-WebRequest`); JSON in
  UTF-8. Docker non serve. Browser: Playwright MCP; se manca, `npx playwright` in `%TEMP%`.
- Accesso: produzione `https://cineposto.fly.dev`. The Space da datacenter risponde `403` →
  CineMap marcato «indiretto». Una GET per pagina per run (API: una per data), 1 req/s per host,
  3 tentativi, UA `PROJECT_USER_AGENT` (`scraper/scraper/config.py:512`). Mai `make scrape`.
- Dopo le 14:00 `D0` è «non valutabile»; prima, «parziale» sugli orari futuri.
- Primo blocco: passo 1, poi le lane A (2-7), la lane UI (8-17), il preflight B (18), le lane B
  (19-24), il merge (25) e la chiusura (26-31).

## Fatti di partenza (2026-12-02)

- Produzione: 26 cinema, 1042 spettacoli totali, 754 nella finestra `2026-12-02..2026-12-09`,
  `latest_scraped_at` = `2026-12-02T20:03:41Z`, `is_stale` = `false`.
- Finestra UI: 7 date (`getNext7Days`, oggi..+6). Lo scraper produce 8 date: `D+7` è
  informativo, non un difetto della UI.
- Campi: `Film` (titolo, trama, generi, durata, regia, titolo originale, anno, poster,
  `wikidata_id`), `Showing` (data, orario, sala, lingua, attributi), `Cinema` (nome, indirizzo,
  sito, telefono, mappa).
- Referto precedente: 22/26 sale identiche, fix poster e doppione fatti, Esperia HOME/Hexe
  aperto, titoli cosmetici P2.
- Sale mute oggi: Astra San Giustino, Don Bosco, Ed Lewis, Sant'Angelo.

## Metodo di estrazione per sala

| Sala (slug) | Pagina da leggere | Estrazione indipendente | Note |
|---|---|---|---|
| `postmodernissimo` | `https://www.postmodernissimo.com/` (+ `/settimana`) | Playwright: testo visibile + screenshot; RSC solo per conferma | non usare il parser del connettore come verità |
| `the-space-corciano` | API `showings/cinemas/{id}/films?showingDate=` (venue 1027) + pagina `/cinema/corciano/al-cinema` | JSON grezzo; fallback JSON-LD CineMap | 8 date; `403` da datacenter |
| `the-space-terni` | come sopra, venue 1006 | come sopra | 8 date |
| `uci-perugia` | `https://myuci---uci-backend-production-nfluwp7wga-oc.a.run.app/api/theatres/uci-cinemas-perugia/programming/{date}` | JSON grezzo (`screens[].<formato>[].performances[]`) | 8 date; il path pubblico su `ucicinemas.it` dà 404 |
| `cinema-zenith` | `https://cinemazenith.it/` (fallback `/programmazione-settimana/`) | JSON-LD `ScreeningEvent` (`startDate`, `workPresented.name`) | parser locale, non `schema_org.py` |
| `nuovo-cinema-castello` | `https://www.nuovocinemacastello.it/` | JSON-LD `ScreeningEvent` | idem |
| `cinema-teatro-concordia` | `https://www.cineconcordia.it/` | microdata `[itemprop=startDate]` + `workPresented` | idem |
| `cinema-metropolis` | homepage + ogni `/films/<slug>/` linkata | microdata `startDate` + titolo + trama | una GET per film linkato |
| `cinema-esperia` | `https://www.cinemaesperiabastia.it/` | microdata `ScreeningEvent` | |
| `cinema-nido-dell-aquila` | `https://www.cinemanidodellaquila.it/` | microdata `ScreeningEvent` | |
| `cinema-caporali` | `https://www.nuovocinemacaporali.it/` | microdata `ScreeningEvent` | |
| `cinema-melies` | `https://www.cinegatti.it/sale/cinema-melies/` | microdata `ScreeningEvent` | piattaforma CineGatti |
| `sant-angelo-cinematografo` | `https://www.cinegatti.it/sale/cinema-sant-angelo/` | microdata `ScreeningEvent` | può essere vuota: va dimostrato |
| `nuovo-cinema-carpine` | `https://www.cinegatti.it/sale/nuovo-cinema-carpine/` | microdata `ScreeningEvent` | 0 orari è coerente se il grezzo lo dice |
| `multisala-politeama-clarici` | `https://www.cinemaclarici.it/backend/movies.json` | JSON ufficiale, chiave `Politeama` | una GET, due sale |
| `multisala-supercinema-clarici` | come sopra | chiave `Supercinema` | |
| `cinema-astra-gubbio` | `https://www.cinemaastra.com/` (+ `/movies/`) | HTML WordPress | nessun dato strutturato |
| `cinema-sala-frau` | `https://cinemasalafrau.it/category/in-programmazione/` + pagine film | HTML WordPress | senza `www` |
| `cinema-sala-pegasus` | `https://www.cinemasalapegasus.it/` | HTML Visual Composer (titoli + righe giorno/orario) | |
| `cinema-monicelli` | `https://www.cinemanarni.com/` | HTML: tabella orari in homepage + trama/poster | PDF mensile solo se la tabella non copre la finestra |
| `multisala-corso` | `https://www.cinetusciavillage.it/mco` | HTML CineTuscia | `ferretticinema.it` è un iframe |
| `politeama-lucioli` | `https://www.cinemapoliteamaterni.it/` + schede film | HTML: indice + `.turn` `GIO 26/11/2026 20:45` | una GET per scheda film linkata |
| `cinema-don-bosco` | `https://www.educareallavitabuona.it/` → CineMap | Google Sites senza dati strutturati; CineMap JSON-LD | ripiego dichiarato, omonimi da evitare |
| `cinema-ridotto-assisi` | `https://www.16noniassisi.it/programmazione/` | JSON-LD `ScreeningEvent` | |
| `cinema-teatro-astra-san-giustino` | `https://www.astrazioni.net/programmazione/` | HTML WordPress (view `view-eventi-astra`) | se vuota, la sala è muta per davvero |
| `cinema-ed-lewis` | nessun sito; `https://comune.montone.pg.it/eventi` | HTML eventi comunali, prima pagina | il programma esce sui social: limite dichiarato |

Regole comuni: una GET per pagina per run (API: una per data), `timeout` 20 s, massimo 3
tentativi, `sleep` 1 s per host, snapshot grezzo **prima** del parsing. Data non pubblicata =
«non pubblicata», non si inventano orari. `extraction` ∈ `jsonld | microdata | api | rendered |
cinemap | html | none`. Un campo assente dal grezzo resta `null` e va dichiarato «non pubblicato».

## Contratto delle lane

Un record per orario, in JSON Lines:

```json
{"run":"A","cinema_slug":"postmodernissimo","source_url":"https://www.postmodernissimo.com/","fetched_at":"2026-12-03T10:00:00+01:00","extraction":"rendered","film_title":"Fjord","date":"2026-12-03","time":"16:15","screen":null,"language":"VO","session_attributes":["VOS"]}
```

Un record per film e sala, nello stesso file `films.jsonl`:

```json
{"run":"A","cinema_slug":"postmodernissimo","source_url":"https://www.postmodernissimo.com/","fetched_at":"2026-12-03T10:00:00+01:00","film_title":"Fjord","description":"...","duration":"91 min","director":"...","genres":["Drammatico"],"year":2026,"original_title":"...","poster":"https://..."}
```

Un record per sala, in `sale.jsonl`:

```json
{"cinema_slug":"cinema-sala-frau","source_url":"https://cinemasalafrau.it/","name":"Cinema Sala Frau","address":"...","website":"...","phone":"...","published":["address","website"]}
```

`date` è la data etichettata dal sito; `time` è `HH:MM` in `Europe/Rome`. Una tupla per orario.
`run` vale `A` o `B`. Un campo non pubblicato è assente o `null`, mai dedotto.

## Passi

- 0. Committa contratto e piano | files: docs/briefs/verifica-360-fonti-app/plan-brief.md,docs/briefs/verifica-360-fonti-app/plan.md | done: commit atomico su `main`, albero pulito | Stato: DONE
- 1. Preflight A: `/health`, `/dataset`, `/cinema`, `/showings?date_from=D&date_to=D+7`, `/film/{id}` per ogni film distinto; calcolo di D, freschezza, giornata parziale; inventario film e cinema | files: `%TEMP%\cineposto-verifica-360\<D>\A\preflight.json,app_showings.json,app_films.json,app_cinemas.json` | done: `health=ok`; `latest_scraped_at`, `age_hours`, `is_stale` scritti; D e D+7 dichiarati; 26 cinema e conteggio showings; `app_films.json` ha esattamente i film distinti di `app_showings.json`; se ora > 14:00 il preflight dichiara D0 «non valutabile», altrimenti «parziale» | Stato: DONE
- 2. Lane fonti-1 run A: PostModernissimo, The Space Corciano e Terni, UCI Perugia | files: `%TEMP%\cineposto-verifica-360\<D>\A\fonti\postmodernissimo\*,fonti\the-space-corciano\*,fonti\the-space-terni\*,fonti\uci-perugia\*,fonti-1-A.json` | done: 4/4 sale con tuple per ogni data pubblicata e `films.jsonl`; 8 date tentate; snapshot grezzo prima del parsing; The Space `403` documentato e CineMap marcato `cinemap`; UCI 8 date lette; nessun parser del connettore usato come verità | Stato: DONE
- 3. Lane fonti-2 run A: Zenith, Castello, Concordia, Metropolis | files: `%TEMP%\cineposto-verifica-360\<D>\A\fonti\cinema-zenith\*,fonti\nuovo-cinema-castello\*,fonti\cinema-teatro-concordia\*,fonti\cinema-metropolis\*,fonti-2-A.json` | done: 4/4 sale con tuple o 0 orari dimostrato dal grezzo; Metropolis una GET per pagina film linkata; ogni record ha `source_url` e `fetched_at` | Stato: DONE
- 4. Lane fonti-3 run A: Esperia, Nido dell'Aquila, Caporali, Méliès, Sant'Angelo, Carpine | files: `%TEMP%\cineposto-verifica-360\<D>\A\fonti\cinema-esperia\*,fonti\cinema-nido-dell-aquila\*,fonti\cinema-caporali\*,fonti\cinema-melies\*,fonti\sant-angelo-cinematografo\*,fonti\nuovo-cinema-carpine\*,fonti-3-A.json` | done: 6/6 sale lette; per Sant'Angelo e Carpine la frase di sala chiusa/allestimento è citata dal grezzo; zero orari dedotti | Stato: DONE
- 5. Lane fonti-4 run A: Clarici Politeama e Supercinema, Astra Gubbio, Sala Frau, Pegasus | files: `%TEMP%\cineposto-verifica-360\<D>\A\fonti\multisala-politeama-clarici\*,fonti\multisala-supercinema-clarici\*,fonti\cinema-astra-gubbio\*,fonti\cinema-sala-frau\*,fonti\cinema-sala-pegasus\*,fonti-4-A.json` | done: 5/5 sale; Clarici una GET e tuple separate per le due chiavi; per Frau la categoria `in-programmazione` è citata con la sua data; nessun orario dedotto da prezzi | Stato: DONE
- 6. Lane fonti-5 run A: Monicelli, Multisala Corso, Politeama Lucioli | files: `%TEMP%\cineposto-verifica-360\<D>\A\fonti\cinema-monicelli\*,fonti\multisala-corso\*,fonti\politeama-lucioli\*,fonti-5-A.json` | done: 3/3 sale; Lucioli una GET per scheda film linkata; date etichettate dal sito; trama e poster estratti quando pubblicati | Stato: DONE
- 7. Lane fonti-6 run A: Don Bosco, Ridotto Assisi, Astra San Giustino, Ed Lewis | files: `%TEMP%\cineposto-verifica-360\<D>\A\fonti\cinema-don-bosco\*,fonti\cinema-ridotto-assisi\*,fonti\cinema-teatro-astra-san-giustino\*,fonti\cinema-ed-lewis\*,fonti-6-A.json` | done: per ognuna delle 4 sale il grezzo dimostra «0 orari pubblicati» oppure produce tuple; Don Bosco marcato `cinemap`, Ed Lewis `html`/`none` con il limite scritto | Stato: DONE
- 8. UI matrice 26×7, data D+0: filtro per ciascun cinema, card della griglia, console e richieste fallite | files: `%TEMP%\cineposto-verifica-360\<D>\ui\ui.json,ui\D0.png` | done: 26/26 celle registrate con i titoli visibili; ogni cella coincide con l'API di quella data o è un finding; zero errori console nuovi | Stato: DONE
- 9. UI matrice, data D+1 | files: `%TEMP%\cineposto-verifica-360\<D>\ui\ui.json,ui\D1.png` | done: come il passo 8 per D+1 | Stato: DONE
- 10. UI matrice, data D+2 | files: `%TEMP%\cineposto-verifica-360\<D>\ui\ui.json,ui\D2.png` | done: come il passo 8 per D+2 | Stato: DONE
- 11. UI matrice, data D+3 | files: `%TEMP%\cineposto-verifica-360\<D>\ui\ui.json,ui\D3.png` | done: come il passo 8 per D+3 | Stato: DONE
- 12. UI matrice, data D+4 | files: `%TEMP%\cineposto-verifica-360\<D>\ui\ui.json,ui\D4.png` | done: come il passo 8 per D+4 | Stato: DONE
- 13. UI matrice, data D+5 | files: `%TEMP%\cineposto-verifica-360\<D>\ui\ui.json,ui\D5.png` | done: come il passo 8 per D+5 | Stato: DONE
- 14. UI matrice, data D+6 | files: `%TEMP%\cineposto-verifica-360\<D>\ui\ui.json,ui\D6.png` | done: come il passo 8 per D+6 | Stato: DONE
- 15. UI dettagli film 1/2: film dell'inventario in ordine di `id`, prima metà | files: `%TEMP%\cineposto-verifica-360\<D>\ui\ui.json,ui\detail-<id>.png` | done: ogni film del blocco mostra titolo giusto, poster con `naturalWidth > 0` e URL uguale all'API, trama/durata/regia/generi come l'API, orari della data selezionata uguali all'API | Stato: DONE
- 16. UI dettagli film 2/2 | files: `%TEMP%\cineposto-verifica-360\<D>\ui\ui.json,ui\detail-<id>.png` | done: come il passo 15 | Stato: DONE
- 17. UI ricerca e filtri: tre titoli (multi-sala, con apostrofo/accento, urlato), una ricerca senza risultati, filtro «Tutti» e un cinema senza film nella data | files: `%TEMP%\cineposto-verifica-360\<D>\ui\search.json,ui\search-*.png` | done: 3/3 ricerche trovano il film giusto; la ricerca vuota e il cinema senza film mostrano lo stato vuoto corretto; zero errori console nuovi | Stato: DONE
- 18. Preflight B: rilettura di `/health`, `/dataset` e `/showings` per confermare che l'API non è cambiata; intervallo A-B | files: `%TEMP%\cineposto-verifica-360\<D>\B\preflight.json,app_showings.json` | done: `latest_scraped_at` invariato rispetto ad A; intervallo scritto in minuti; se `latest_scraped_at` cambia, stop e riavvio dell'audit con il nuovo oggetto | Stato: TODO
- 19. Lane fonti-1 run B: stessi URL della run A | files: `%TEMP%\cineposto-verifica-360\<D>\B\fonti\postmodernissimo\*,fonti\the-space-*\*,fonti\uci-perugia\*,fonti-1-B.json` | done: 4/4 sale, 8 date; record con `run=B`; stessi URL e stesso metodo di A | Stato: TODO
- 20. Lane fonti-2 run B | files: `%TEMP%\cineposto-verifica-360\<D>\B\fonti\cinema-zenith\*,fonti\nuovo-cinema-castello\*,fonti\cinema-teatro-concordia\*,fonti\cinema-metropolis\*,fonti-2-B.json` | done: 4/4 sale, record con `run=B` | Stato: TODO
- 21. Lane fonti-3 run B | files: `%TEMP%\cineposto-verifica-360\<D>\B\fonti\cinema-esperia\*,fonti\cinema-nido-dell-aquila\*,fonti\cinema-caporali\*,fonti\cinema-melies\*,fonti\sant-angelo-cinematografo\*,fonti\nuovo-cinema-carpine\*,fonti-3-B.json` | done: 6/6 sale, record con `run=B` | Stato: TODO
- 22. Lane fonti-4 run B | files: `%TEMP%\cineposto-verifica-360\<D>\B\fonti\multisala-*-clarici\*,fonti\cinema-astra-gubbio\*,fonti\cinema-sala-frau\*,fonti\cinema-sala-pegasus\*,fonti-4-B.json` | done: 5/5 sale, record con `run=B` | Stato: TODO
- 23. Lane fonti-5 run B | files: `%TEMP%\cineposto-verifica-360\<D>\B\fonti\cinema-monicelli\*,fonti\multisala-corso\*,fonti\politeama-lucioli\*,fonti-5-B.json` | done: 3/3 sale, record con `run=B` | Stato: TODO
- 24. Lane fonti-6 run B | files: `%TEMP%\cineposto-verifica-360\<D>\B\fonti\cinema-don-bosco\*,fonti\cinema-ridotto-assisi\*,fonti\cinema-teatro-astra-san-giustino\*,fonti\cinema-ed-lewis\*,fonti-6-B.json` | done: 4/4 sale, record con `run=B` | Stato: TODO
- 25. Merge delle due run e diff sito/API per (sala, data): insiemi di orari, classificazione di ogni delta, confronto con A e B | files: `%TEMP%\cineposto-verifica-360\<D>\A\fonti.json,B\fonti.json,diff.json,diff.md,findings.json` | done: 208 celle (26×8) con conteggi sito/API; ogni delta è `ok`, `informativo` o finding con prova; finding solo se presente in A e in B; i delta A-only e B-only sono elencati come drift/comparsa | Stato: TODO
- 26. Diff dei metadati film contro la fonte che li pubblica: titolo, trama, durata, regia, generi, anno, titolo originale | files: `%TEMP%\cineposto-verifica-360\<D>\metadata.json,findings.json` | done: ogni coppia film×campo ha un verdetto (giusto, diverso, non pubblicato); i conflitti tra fonti sono elencati; una trama di un altro film è P1 | Stato: TODO
- 27. Poster HTTP e giudizio visivo: status, `content-type`, byte, dimensioni; foglio contatti unico | files: `%TEMP%\cineposto-verifica-360\<D>\posters.json,posters-sheet.html,ui\posters.png,posters-visual.md` | done: 100% degli URL con esito; ogni film ha verdetto ok/sbagliato/da rivedere con motivo; nessun URL richiesto più di una volta | Stato: TODO
- 28. Doppioni: schede film (chiave+anno, `wikidata_id`, giudizio manuale), spettacoli ripetuti, orari ripetuti dentro `times` | files: `%TEMP%\cineposto-verifica-360\<D>\doppioni.json,doppioni.md` | done: ogni coppia candidata è «confermata» o «falso positivo» con motivo e prova; zero doppioni non giudicati | Stato: TODO
- 29. Schede sala: nome, indirizzo, sito, telefono contro quanto il sito del cinema dichiara | files: `%TEMP%\cineposto-verifica-360\<D>\sale.json,sale.md` | done: 26/26 schede con citazione dal sito o «non pubblicato»; ogni divergenza ha URL e testo a confronto | Stato: TODO
- 30. Referto: verdetto, metodo (ora, `latest_scraped_at`, fonti indirette, intervallo A-B), matrice 26×8, matrice 26×7, metadati, poster, doppioni, schede, finding con prova, limiti | files: docs/reviews/verifica-360-fonti-app-<D>.md | done: tutte le sezioni presenti; ogni finding ha prova `file:riga` o URL + esito; commit atomico del solo referto | Stato: TODO
- 31. Chiusura: voci nuove in `problemi-aperti.md`, voci risolte cancellate, riga di diario, controllo segreti, push | files: docs/problemi-aperti.md,docs/stato-e-diario.md | done: ogni difetto nuovo ha prova e data; le voci risolte sono sparite; riga di diario; gate dichiarati `N/A` perché nessun file di codice è cambiato; nessun segreto o materiale di audit nel commit; `main = origin/main` | Stato: TODO

## Criteri di giudizio

| Classe | Significato | Gravità | Dove si scrive |
|---|---|---|---|
| `mancante` | (film, data, orario) futuro sul sito e assente in app, in A e in B | P1; P0 se manca un'intera sala o un'intera data | `diff.md` → `findings.json` → referto |
| `extra` | voce in app che il sito non pubblica per quella data, in A e in B | P1 se la data è pubblicata dal sito; altrimenti «non valutabile» | idem |
| `orario` | stesso film e data, insieme di orari diverso in A e in B | P1 | idem |
| `titolo` | stesso film riconoscibile, forma diversa/troncata | P2; P1 se il film è un altro | idem |
| `fuso` | due film del sito in una sola scheda | P1 | idem |
| `sdoppiato` | un film del sito in due schede | P1 | `doppioni.md` → referto |
| `sala` | voci attribuite alla sala sbagliata | P0 | `diff.md` → referto |
| `data` | orario sotto la data sbagliata (mezzanotte) | P1 | idem |
| `lingua` / `formato` | lingua o attributo (3D, VOS) diverso dalla fonte | P2; P1 se cambia l'accessibilità dello spettacolo | `diff.md` → referto |
| `meta-diverso` | trama/durata/regia/generi/anno/titolo originale diversi dalla fonte | P2; P1 se descrive un altro film | `metadata.json` → referto |
| `scheda-sala` | indirizzo, telefono, sito o nome diversi da quanto dichiara il cinema | P1 se porta nel posto sbagliato; altrimenti P2 | `sale.md` → referto |
| `poster-mancante` | `poster_url` assente ma la sorgente non ne pubblica | P2; P1 se la sorgente lo pubblica | `posters.json` → referto |
| `poster-rotto` | URL 4xx/5xx, non-immagine o 0 byte | P1 | idem |
| `poster-sbagliato` | immagine di un altro film | P1 | `posters-visual.md` → referto |
| `doppione-spettacolo` | stessa `(sala, data, orario)` due volte | P1 | `doppioni.md` → referto |
| `sala-muta` | il sito pubblica e l'app non ha nulla | P0 | `diff.md` → referto |
| `drift` | delta presente solo in A o solo in B | nessuna: informativo | `diff.md` |
| `non-pubblicato` | il sito non espone il campo o la data | nessuna: «non valutabile» | `diff.md` / `metadata.json` |

Un `extra` su una data che il sito non pubblica è «non valutabile», non un difetto. Una sala muta
sul sito e in app è coerente: si cita come tale, non come finding. `D0` dopo le 14:00 è «non
valutabile» per intero.

## Lanes

- **fonti-1** — passi 2 e 19. PostModernissimo, The Space ×2, UCI. Scrive in
  `%TEMP%\cineposto-verifica-360\<D>\{A,B}\fonti\...` e `fonti-1-{A,B}.json`.
- **fonti-2** — passi 3 e 20. Zenith, Castello, Concordia, Metropolis. File disgiunti,
  `fonti-2-{A,B}.json`.
- **fonti-3** — passi 4 e 21. Esperia, Nido, Caporali, CineGatti ×3. `fonti-3-{A,B}.json`.
- **fonti-4** — passi 5 e 22. Clarici ×2, Astra Gubbio, Frau, Pegasus. `fonti-4-{A,B}.json`.
- **fonti-5** — passi 6 e 23. Monicelli, Corso, Lucioli. `fonti-5-{A,B}.json`.
- **fonti-6** — passi 7 e 24. Don Bosco, Ridotto, Astra San Giustino, Ed Lewis.
  `fonti-6-{A,B}.json`.
- **ui** — passi 8-17. Matrice 26×7, dettagli film, ricerca e filtri. Scrive solo in
  `%TEMP%\cineposto-verifica-360\<D>\ui\`.
- **padre** — passi 1, 18, 25-31 e commit del passo 0: preflight, merge, metadati, poster,
  doppioni, schede, referto, chiusura.
- **shared** — nessun file di repo conteso durante le lane. Il contratto è lo schema dei record e
  la directory `%TEMP%\cineposto-verifica-360\<D>\`, creata dal padre prima di lanciare le lane.
  `docs/`, `scraper/` e `backend/` sono del padre: nessuna lane li tocca.

## Cosa non si committa

`%TEMP%\cineposto-verifica-360\<D>\` per intero, `scraper/output/_prod_*.json`, screenshot,
script di audit, `.env`, DB. Nel repo entrano solo piano, brief, referto, `problemi-aperti.md` e
`stato-e-diario.md`.

## Prompt equivalente

```text
Esegui docs/briefs/verifica-360-fonti-app/plan.md dal primo passo con Stato: TODO.
Leggi prima plan-brief.md e la sezione How to resume. D = oggi in Europe/Rome.
Non eseguire make scrape, seed, reimport o deploy. Non correggere nulla: solo diagnosi.
Non committare %TEMP%, screenshot o scraper/output/_prod_*.
Una GET per pagina per run, 1/s per host, massimo 3 tentativi, UA del progetto.
The Space: se 403 da datacenter, CineMap marcato "indiretto". Fonte muta: "non valutabile".
Se l'audit parte dopo le 14:00, D0 e' "non valutabile"; prima, "parziale" sugli orari futuri.
Le lane scrivono solo in %TEMP%\cineposto-verifica-360\<D>\; docs/, scraper/ e backend/ sono del padre.
Ordine: 1 preflight A, 2-7 lane A, 8-17 UI, 18 preflight B, 19-24 lane B, 25 merge, 26-31 referto e chiusura.
Un delta e' finding solo se compare in A e in B: A-only o B-only e' drift, non difetto.
```

## Esecuzione

`/exec docs/briefs/verifica-360-fonti-app/plan.md auto`

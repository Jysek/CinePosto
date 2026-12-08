# Piano — Fix dei finding della verifica 360 fonti vs app

> Verificato su `main` (`a31ee4d`) il `2026-12-03`. Classe `L`, stile `full`.
> Contratto e decisioni: [plan-brief.md](plan-brief.md). Origine: `/plan docs/briefs/fix-verifica-360-fonti-app/`
> del `2026-12-03`, sul brief del fix dei finding della verifica 360.

## How to resume

1. **Entry**: `/exec docs/briefs/fix-verifica-360-fonti-app/plan.md auto` (lane disgiunte; il padre fa fixture, integrazione, deploy, accettazione live, 360 e referto).
2. **Stato**: `Select-String -Path docs\briefs\fix-verifica-360-fonti-app\plan.md -Pattern '\| Stato: TODO'` filtrando le righe `- N.`; si parte dalla prima con condizione vera (`N/A` non blocca). Passi 17-43 nel giorno D dell'accettazione (atteso `2026-12-04`); se D slitta, il referto si chiama `verifica-360-fonti-app-post-fix-<D>.md`.
3. **Gate**: `make lint`, `make test`, `make test-scraper`, `make deploy-test`, `make check-console`, `make check-app-web` (richiede `make up && make seed`); CI verde prima del push.
4. **Trappole**: Docker Desktop acceso; `scraper/output/{cinemas,films,movies,showings}.json` sono sporchi (committare solo `cinemas.json` al passo 6); `make scrape` vietato fino al passo 17; PowerShell usa `curl.exe`; UI con Playwright MCP; il referto del `2026-12-03` non si tocca.
5. **Accesso**: Fly autenticato (`cestelli06@gmail.com`), app `cineposto`, produzione `https://cineposto.fly.dev`; una run live al passo 17 (seconda solo se il passo 19 corregge un connettore); 1 req/s per host, 3 tentativi, UA del progetto; The Space 403 → CineMap «indiretto»; fonte muta = «non valutabile».
6. **Primo blocco**: passo 1.

## Fatti verificati (2026-12-03)

| Fatto | Prova |
|---|---|
| Il referto conta 147 finding: 4 P0 (Melies 10/12), 9 P1 (Esperia 3-4/12, Conan 7-9/12), 134 P2 di titolo in 15 forme | `docs/reviews/verifica-360-fonti-app-2026-12-03.md:14`, tabella `:291-320`; la somma delle `n` è 134 |
| Dopo il referto sono cambiati solo documenti | `git log --oneline 208a5f1..a31ee4d` → 5 commit `docs` (il brief ne citava 4: corretto) |
| Le 7 divergenze di scheda sala sono a `config.py` righe 165, 175, 185, 206, 216, 245, 302 | lettura di `CINEMA_LOCATIONS`: nome (Politeama, Supercinema, Astra, Corso), indirizzo (Frau, Pegasus, Ridotto) |
| Il telefono esiste nel modello, nello schema e nel seed ma non è mai popolato né mostrato | `backend/app/models/cinema.py:34`, `backend/app/schemas/cinema.py:21`, `backend/app/seed_from_json.py:98`; 0 occorrenze in `scraper/output/cinemas.json`; nessun `phone` in `app/src` |
| `Showing` non ha `display_title`; `showings.json` non lo emette; la ricerca guarda solo `Film.title_normalized` | `backend/app/models/showing.py:17-58`, `scraper/scraper/models.py:17-31,217-237`, `backend/app/repositories/film_repo.py:91-100` |
| Il percento per sala è perso alla fusione: `_fuse_group` unisce i `present_in` e sceglie un solo titolo | `scraper/scraper/main.py:435-461`; `_choose_master_title` `:420-432` |
| UCI toglie «C.A.» dal titolo mostrato: il raw resta solo nel payload | `scraper/scraper/connectors/uci.py:206-209`; `scraper/scraper/normalizer.py:75-85` |
| Esperia delega al parser microdata e il nome dell'evento è scavalcato dal `Movie` antenato | `scraper/scraper/connectors/schema_org.py:376-393`; `_merge_movie_data` riempie anche `title` |
| Melies: meta e span della sala possono essere troncati/illeggibili, la pagina film ha la forma piena | `scraper/tests/fixtures/cinegatti_melies.html:801,815`; `scraper/output/films.json` (film 71) |
| La finestra dello scraper è oggi..+7 (8 date): il 10/12 era in finestra il 03/12 | `scraper/scraper/config.py:538-541` |
| La produzione delle 19:45 del 03/12 ha il film 71 su 12-07/08/09 e **nessun** 12-10; l'audit delle 13:12 lo vedeva | `curl.exe https://cineposto.fly.dev/api/v1/film/71`; referto `:293-296` → latenza da confermare al passo 19 |
| L'app mostra `film.title` e non ha il titolo per sala | `app/src/screens/FilmsTab.js:32-49,130-132`; `app/src/components/MovieGrid.js:42`; `app/src/screens/MovieDetailScreen.js:84-110,178` |
| I gate del repo esistono tutti | `Makefile:72-87,128-139`; `.github/workflows/ci.yml:42-101` |
| Deploy possibile: Fly autenticato, app `cineposto` attiva | `fly auth whoami`, `fly apps list`; procedura in `docs/deploy.md:143-172` |

## Passi

- 0. Committa contratto e piano (brief aggiornato + questo file), senza push | files: docs/briefs/fix-verifica-360-fonti-app/plan-brief.md,docs/briefs/fix-verifica-360-fonti-app/plan.md | done: commit atomico su `main` con i soli due file; `git status --short` mostra solo i 4 JSON di output già sporchi | Stato: DONE
- 1. Cattura le fixture mirate (3 GET dichiarate, UA del progetto, 1 req/s, nessun `make scrape`): pagina Melies, pagina film XLIV, homepage Esperia; salva HTML grezzo | files: scraper/tests/fixtures/cinegatti_melies_2026-12-03.html,scraper/tests/fixtures/cinegatti_film_xliv.html,scraper/tests/fixtures/esperia_home_2026-12-03.html | done: i 3 file esistono; `Select-String` trova nella fixture Melies il titolo troncato (ellissi o `???`) e nella fixture Esperia l'evento HOME delle 21:00 con `startDate`; se HOME non è più pubblicato, la fixture riproduce l'evento senza `workPresented` dentro l'itemscope del film sbagliato e il test del passo 4 è rosso prima del fix | Stato: DONE
- 2. Lane S1a — titolo per sala nello scraper: `Showing.display_title`, stempla la forma del membro in `_fuse_group`/`_merge_films_by_wikidata_id` senza sovrascrivere un `display_title` già valorizzato (il raw UCI), fallback nelle singole, round-trip in cache (`_save_cache`/`_load_cache`/`_dict_to_film`), serializzazione in `_consolidate_showings`/`showings_to_json` (solo se diverso dal canonico; più forme nella stessa riga → la più frequente, pari merito la prima) | files: scraper/scraper/models.py,scraper/scraper/main.py,scraper/scraper/delta.py,scraper/tests/test_models.py,scraper/tests/test_display_title.py | done: `docker compose run --rm scraper python -m pytest tests/test_display_title.py tests/test_models.py -q` verde; il test prova che dopo la fusione ogni showing porta la forma della sua sala, che la riga aggregata sceglie la forma più frequente e che il JSON omette il campo quando coincide col canonico | Stato: DONE
- 3. Lane S1b — UCI conserva il raw «C.A.» solo nel `display_title`, `validate_output.py` controlla il campo dentro `present_in` di `movies.json`, documento il contratto e il ramo `not_today` in architettura | files: scraper/scraper/connectors/uci.py,scraper/validate_output.py,scraper/tests/test_uci.py,scraper/tests/test_fix_validation.py,docs/scraper/architecture.md | done: `docker compose run --rm scraper python -m pytest tests/test_uci.py tests/test_fix_validation.py -q` verde; un test asserisce `Film.title` senza «C.A.» e `Showing.display_title` con «C.A.»; `docker compose run --rm scraper python validate_output.py` non segnala errori sul campo | Stato: DONE
- 4. Lane S2a — Esperia: il nome dell'evento (`itemprop=name`) batte il titolo del `Movie` antenato; l'antenato completa solo i metadati (poster, durata, regia, trama) | files: scraper/scraper/connectors/schema_org.py,scraper/tests/test_schema_org.py,scraper/tests/test_cinema_esperia.py,docs/scraper/connettori/cinema-esperia.md | done: `docker compose run --rm scraper python -m pytest tests/test_schema_org.py tests/test_cinema_esperia.py -q` verde; il test «HOME delle 21:00 resta HOME e non Hexe» è passante e senza la fixture del passo 1 era rosso | Stato: DONE
- 5. Lane S2b — CineGatti/Melies: se il titolo della sala è troncato (ellissi o `???`), risolvi la forma piena dalla pagina film linkata (`og:title`/`<h1>`/`<title>`), una richiesta per film troncato, fallimento non fatale; nessuna richiesta se il titolo è completo | files: scraper/scraper/connectors/cinegatti.py,scraper/tests/test_cinegatti.py,docs/scraper/connettori/cinegatti.md | done: `docker compose run --rm scraper python -m pytest tests/test_cinegatti.py -q` verde; due test: titolo troncato → forma piena dalla pagina film, titolo completo → zero richieste aggiuntive | Stato: DONE
- 6. Lane S3 — 7 schede sala allineate alle pagine ufficiali (nome, indirizzo, coordinate, `maps_place_url`), con geocoding Nominatim per Frau e Pegasus e conferma per Ridotto; rigenera `cinemas.json` **senza rete** con `cinemas_to_json(CINEMA_LOCATIONS)` | files: scraper/scraper/config.py,scraper/output/cinemas.json,scraper/tests/test_config.py,scraper/tests/test_maps_place_url.py,docs/scraper/copertura.md,docs/scraper/connettori/cinema-astra-gubbio.md,docs/scraper/connettori/cinema-sala-frau.md,docs/scraper/connettori/cinema-sala-pegasus.md,docs/scraper/connettori/cinema-ridotto-assisi.md,docs/scraper/connettori/cinema-multisala-corso.md,docs/scraper/connettori/clarici.md | done: `docker compose run --rm scraper python -m pytest tests/test_config.py tests/test_maps_place_url.py -q` verde; il test asserisce le 7 stringhe ufficiali e che ogni `maps_place_url` contenga il nome ufficiale; `git diff scraper/output/cinemas.json` mostra solo le 7 voci + `generated_at` | Stato: DONE
- 7. Lane B1a — colonna `display_title` + `display_title_normalized` su `showings` con migrazione idempotente `ensure_display_title_column` (pattern `maintenance/migrate_*`, niente Alembic), chiamata dal seed prima di leggere | files: backend/app/models/showing.py,backend/app/maintenance/migrate_display_title.py,backend/tests/test_maintenance_migrate_display_title.py | done: `docker compose run --rm backend python -m pytest tests/test_maintenance_migrate_display_title.py -q` verde; su un DB senza colonne la migrazione le aggiunge, una seconda esecuzione non cambia nulla e i dati restano | Stato: DONE
- 8. Lane B1b — seed: passa `display_title`, calcola `display_title_normalized` con `normalize_title` del backend, aggregazione «più frequente, pari merito la prima», `showing_repo.upsert` aggiorna anche il campo, assenza → NULL | files: backend/app/seed_from_json.py,backend/app/repositories/showing_repo.py,backend/tests/test_seed_display_title.py | done: `docker compose run --rm backend python -m pytest tests/test_seed_display_title.py tests/test_seed_archive.py -q` verde; il test copre campo presente, assente, due forme nella stessa riga e re-import idempotente | Stato: DONE
- 9. Lane B1c — ricerca: `search_by_title` trova anche le forme di sala via `EXISTS` su `showings.display_title_normalized`, senza perdere il match canonico e senza film archiviati | files: backend/app/repositories/film_repo.py,backend/tests/test_repositories.py | done: `docker compose run --rm backend python -m pytest tests/test_repositories.py -q` verde; cercando «25MO» o «C.A.» si trova il film, «shrek» continua a trovarlo, un film archiviato non compare | Stato: DONE
- 10. Lane B1d — API: `ShowingOut.display_title: str | None = None` (ereditato da `ShowingDetail` e `ShowingWithCinema`) | files: backend/app/schemas/showing.py,backend/tests/test_routers.py | done: `docker compose run --rm backend python -m pytest tests/test_routers.py -q` verde; `/showings` e `/film/{id}` espongono il campo, `null` quando la forma coincide | Stato: DONE
- 11. Lane B1e — documenti backend: colonna e mapping nel seed, campo nella risposta API, modello nella tabella | files: docs/backend/schema-mapping.md,docs/backend/api.md,docs/backend/architecture.md | done: `Select-String` trova `display_title` nei 3 file; la tabella di mapping cita JSON → colonna → API | Stato: DONE
- 12. Lane A1a — Home: `buildDailyFilms` conserva le forme per slug; con filtro cinema attivo card e ordinamento usano la forma della sala, senza filtro e nell'eroe resta il canonico | files: app/src/screens/FilmsTab.js,app/src/components/MovieGrid.js | done: `cd app && npx expo export --platform web` verde; il codice usa `movie.displayTitle || movie.title` solo nella griglia e l'ordinamento segue il titolo mostrato | Stato: DONE
- 13. Lane A1b — Dettaglio: ogni gruppo cinema mostra la forma della sala come sottotitolo (solo se diversa dal canonico); testa del dettaglio invariata | files: app/src/screens/MovieDetailScreen.js | done: `cd app && npx expo export --platform web` verde; il gruppo legge il primo `display_title` non vuoto dei suoi showing | Stato: DONE
- 14. Lane A1c — documento app + export completo | files: docs/app/overview.md | done: `make check-app-web` verde (con `make up && make seed`); `overview.md` descrive griglia con filtro, dettaglio e ricerca invariata | Stato: DONE
- 15. Integrazione: gate completi, conteggi dei test, commit atomici per lane (codice + test + documenti), aggiornamento dei conteggi in README/AGENTS/development, push e CI verde | files: README.md,docs/development.md,AGENTS.md | done: `make lint`, `make test`, `make test-scraper`, `make deploy-test`, `make check-console`, `make check-app-web` verdi; i conteggi scritti sono quelli stampati dai gate; `git log --oneline` ha un commit per lane; `git status --short` mostra solo i 3 JSON di output sporchi; CI verde; `main = origin/main` | Stato: DONE
- 16. Deploy su Fly dell'immagine del commit integrato | files: nessuno (fly) | done: `fly deploy --ha=false` riuscito; `curl.exe https://cineposto.fly.dev/health` ok; `/api/v1/dataset` invariato rispetto a prima del deploy (nessuna run ancora); `fly logs` senza errori di avvio | Stato: DONE
- 17. Run live autorizzata + seed (una sola, ~09:30 Europe/Rome): `fly ssh console -C "python -m scraper.main --once"`, poi `fly ssh console -C "python -m app.seed_from_json"` | files: nessuno (produzione) | done: lo scrape esce 0 e il seed scrive; `/api/v1/dataset` ha `latest_scraped_at` di oggi, 26 cinema, `is_stale` false, showings > 900; i conteggi (fonti fresche, errori) sono copiati per il diario. Se l'SSH cade, si controlla `/dataset` e `fly logs`: non si rilancia alla cieca | Stato: DONE
- 18. Gate P0/P1 sulla produzione: Melies 12-10 (4 orari del film 71), Conan a 12-07 (15:10, 20:00), Esperia HOME 21:00 sulla prima data utile pubblicata | files: nessuno (produzione) | done: tre `curl.exe` su `/api/v1/showings?date_from=...&date_to=...` con la prova scritta (JSON ridotto) in `%TEMP%\cineposto-verifica-360-post-fix\<D>\p0p1.json`; verde → passo 19 `N/A` (causa latenza) e passo 20 eseguito; rosso → passo 19 eseguito | Stato: DONE
- 19. Se il gate 18 è rosso: diagnosi con i due testi a confronto (sito vs run) e, se è parsing, fix mirato + fixture + test + deploy + seconda run dichiarata; se è latenza, si passa al passo 20 senza toccare il connettore | files: scraper/scraper/connectors/uci.py,scraper/tests/test_uci.py,scraper/tests/fixtures/uci_programming_<D>.json (solo se serve) | done: la causa è scritta (`%TEMP%\...\diagnosi.md`) con URL, timestamp e testo; se parsing, test rosso→verde, gate scraper verdi, deploy e secondo `/dataset` aggiornato; se latenza, nessun file toccato | Stato: N/A (gate 18 verde: la run delle 10:14 espone Melies 12-10, Conan e Esperia HOME; causa latenza, passo 20 eseguito)
- 20. Se la causa è latenza (decisione 6 estesa): sposta l'unica run giornaliera alle 09:00 Europe/Rome in entrypoint, timer e documenti vivi | files: deploy/fly_entrypoint.py,scraper/deploy/cineposto-scraper.timer,deploy/tests/test_fly_entrypoint.py,docs/deploy.md,docs/panoramica.md,docs/backend/api.md,docs/scraper/architecture.md,docs/scraper/connettori/cinema-zenith.md,docs/scraper/connettori/postmodernissimo.md,AGENTS.md | done: `make deploy-test` verde; `Select-String -Pattern '09:00'` nei documenti vivi; nessun `03:00` residuo nei documenti vivi (storia e archivio esclusi); commit + push + CI verde | Stato: DONE (09:00 in entrypoint, timer, sentinella 09:30 UTC; 8 test entrypoint; lint verde)
- 21. Deploy del fix orario e smoke | files: nessuno (fly) | done: `fly deploy --ha=false` riuscito; `/health` e `/dataset` ok; `fly logs` senza errori; se il passo 20 è `N/A`, questo è `N/A` | Stato: DONE (deploy 09:29Z, `/health` ok, `/dataset` invariato a 1.105 showings, log puliti)
- 22. Contratto API in produzione (criterio 4): un film del The Space e uno di UCI mostrano la forma della sala | files: nessuno (produzione) | done: due `curl.exe` (`/api/v1/showings?date_from=<D>&date_to=<D+6>` o `/film/{id}`) con `display_title` = forma della sala (es. «SHREK - 25MO ANNIVERSARIO», «Dune C.A.»), `title` canonico invariato, id del film invariato | Stato: DONE (`Kiki - Consegne a domicilio` al Corciano e `Kiki - Consegne a domicilio C.A.` all'UCI, film 40 invariato; prova in `%TEMP%\cineposto-verifica-360-post-fix\2026-12-04\contratto-api.json`)
- 23. Contratto UI in produzione (criterio 5): Playwright sulla Home con filtro The Space Corciano e su un dettaglio con gruppi UCI/The Space | files: nessuno (produzione; screenshot in `%TEMP%\cineposto-verifica-360-post-fix\<D>\ui-target\`) | done: con filtro la card legge la forma della sala, senza filtro il canonico; nel dettaglio ogni gruppo cinema mostra la sua forma; 0 errori console | Stato: DONE
- 24. Verifica 360 — preflight A: riusa il passo 1 di `docs/briefs/verifica-360-fonti-app/plan.md`, con D = giorno dell'audit e radice `%TEMP%\cineposto-verifica-360-post-fix\<D>\A\` | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\A\preflight.json,app_showings.json,app_films.json,app_cinemas.json | done: `health=ok`; `latest_scraped_at` = run delle 09:30, `age_hours`, `is_stale`; 26 cinema; conteggio showings; D e D+7 dichiarati; D0 «parziale» se l'audit parte prima delle 14:00, altrimenti «non valutabile» | Stato: DONE
- 25. Verifica 360 — lane fonti-1 run A (PostModernissimo, The Space Corciano e Terni, UCI), come il passo 2 del piano diagnostico | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\A\fonti\postmodernissimo\*,fonti\the-space-corciano\*,fonti\the-space-terni\*,fonti\uci-perugia\*,fonti-1-A.json | done: come il passo 2 del piano diagnostico, con `run=A`; The Space 403 documentato e CineMap «cinemap» | Stato: DONE
- 26. Verifica 360 — lane fonti-2 run A (Zenith, Castello, Concordia, Metropolis), come il passo 3 | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\A\fonti\cinema-zenith\*,fonti\nuovo-cinema-castello\*,fonti\cinema-teatro-concordia\*,fonti\cinema-metropolis\*,fonti-2-A.json | done: come il passo 3 del piano diagnostico | Stato: DONE
- 27. Verifica 360 — lane fonti-3 run A (Esperia, Nido, Caporali, Melies, Sant'Angelo, Carpine), come il passo 4 | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\A\fonti\cinema-esperia\*,fonti\cinema-nido-dell-aquila\*,fonti\cinema-caporali\*,fonti\cinema-melies\*,fonti\sant-angelo-cinematografo\*,fonti\nuovo-cinema-carpine\*,fonti-3-A.json | done: come il passo 4 del piano diagnostico | Stato: DONE
- 28. Verifica 360 — lane fonti-4 run A (Clarici ×2, Astra Gubbio, Frau, Pegasus), come il passo 5 | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\A\fonti\multisala-politeama-clarici\*,fonti\multisala-supercinema-clarici\*,fonti\cinema-astra-gubbio\*,fonti\cinema-sala-frau\*,fonti\cinema-sala-pegasus\*,fonti-4-A.json | done: come il passo 5 del piano diagnostico | Stato: DONE
- 29. Verifica 360 — lane fonti-5 run A (Monicelli, Multisala Corso, Lucioli), come il passo 6 | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\A\fonti\cinema-monicelli\*,fonti\multisala-corso\*,fonti\politeama-lucioli\*,fonti-5-A.json | done: come il passo 6 del piano diagnostico | Stato: DONE
- 30. Verifica 360 — lane fonti-6 run A (Don Bosco, Ridotto, Astra San Giustino, Ed Lewis), come il passo 7 | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\A\fonti\cinema-don-bosco\*,fonti\cinema-ridotto-assisi\*,fonti\cinema-teatro-astra-san-giustino\*,fonti\cinema-ed-lewis\*,fonti-6-A.json | done: come il passo 7 del piano diagnostico | Stato: DONE
- 31. Verifica 360 — matrice UI 26×7 run A, come i passi 8-14 del piano diagnostico, più il controllo del titolo per sala: con filtro cinema la card coincide con `display_title` dell'API (o col canonico se null) | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\ui\ui-grid.json,ui\D*.png | done: 182 celle registrate; 26×7 celle = film dell'API; ogni cella con filtro mostra la forma della sala quando l'API la espone; 0 errori console, 0 richieste fallite | Stato: DONE
- 32. Verifica 360 — dettagli film, ricerca e filtri run A, come i passi 15-17 del piano diagnostico, più il sottotitolo di sala nei gruppi cinema | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\ui\ui-detail.json,ui\detail-<id>.png,ui\search.json,ui\search-*.png | done: come i passi 15-17; ogni gruppo cinema con `display_title` lo mostra, altrimenti resta il canonico | Stato: DONE
- 33. Verifica 360 — preflight B (intervallo A-B < 30 minuti), come il passo 18 | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\B\preflight.json,app_showings.json | done: `latest_scraped_at` invariato rispetto ad A; intervallo scritto; se cambia, stop e riavvio dell'audit | Stato: DONE
- 34. Verifica 360 — lane fonti-1 run B, come il passo 19 | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\B\fonti\postmodernissimo\*,fonti\the-space-*\*,fonti\uci-perugia\*,fonti-1-B.json | done: come il passo 19 del piano diagnostico, `run=B` | Stato: DONE
- 35. Verifica 360 — lane fonti-2 run B, come il passo 20 | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\B\fonti\cinema-zenith\*,fonti\nuovo-cinema-castello\*,fonti\cinema-teatro-concordia\*,fonti\cinema-metropolis\*,fonti-2-B.json | done: come il passo 20 del piano diagnostico | Stato: DONE
- 36. Verifica 360 — lane fonti-3 run B, come il passo 21 | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\B\fonti\cinema-esperia\*,fonti\cinema-nido-dell-aquila\*,fonti\cinema-caporali\*,fonti\cinema-melies\*,fonti\sant-angelo-cinematografo\*,fonti\nuovo-cinema-carpine\*,fonti-3-B.json | done: come il passo 21 del piano diagnostico | Stato: DONE
- 37. Verifica 360 — lane fonti-4 run B, come il passo 22 | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\B\fonti\multisala-*-clarici\*,fonti\cinema-astra-gubbio\*,fonti\cinema-sala-frau\*,fonti\cinema-sala-pegasus\*,fonti-4-B.json | done: come il passo 22 del piano diagnostico | Stato: DONE
- 38. Verifica 360 — lane fonti-5 run B, come il passo 23 | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\B\fonti\cinema-monicelli\*,fonti\multisala-corso\*,fonti\politeama-lucioli\*,fonti-5-B.json | done: come il passo 23 del piano diagnostico | Stato: DONE
- 39. Verifica 360 — lane fonti-6 run B, come il passo 24 | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\B\fonti\cinema-don-bosco\*,fonti\cinema-ridotto-assisi\*,fonti\cinema-teatro-astra-san-giustino\*,fonti\cinema-ed-lewis\*,fonti-6-B.json | done: come il passo 24 del piano diagnostico | Stato: DONE
- 40. Verifica 360 — merge A/B, diff sito/API, finding e **tabella di chiusura** dei 28 finding del 03/12 + 7 schede, seguendo i criteri di giudizio qui sotto | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\diff.json,diff.md,findings.json,chiusura.md | done: 208 celle 26×8 con conteggi sito/API; ogni delta classificato; la tabella ha 28 righe finding (4 P0, 9 P1, 15 righe P2 la cui somma `n` è 134) + 7 righe schede, ognuna con esito `chiuso-prova` / `chiuso-titolo` / `chiuso-latenza` / `N/A-data-passata` / `nuovo`; nessun esito vuoto | Stato: DONE
- 41. Verifica 360 — metadati, poster, doppioni, schede sala, come i passi 26-29 del piano diagnostico; il poster del film 57 si giudica **ok** (stesso film, verifica manuale del 2026-12-03) e non è un finding | files: %TEMP%\cineposto-verifica-360-post-fix\<D>\metadata.json,posters.json,doppioni.json,sale.json,*.md | done: come i passi 26-29; le 7 schede aggiornate coincidono con la pagina ufficiale (URL + testo) e nessuna nuova divergenza resta senza voce | Stato: DONE
- 42. Referto post-fix, stessa struttura del 2026-12-03, che cita il precedente e non lo modifica | files: docs/reviews/verifica-360-fonti-app-post-fix-2026-12-04.md | done: tutte le sezioni presenti (verdetto, metodo con D e `latest_scraped_at`, matrice 26×8, matrice 26×7, metadati, poster, doppioni, schede, chiusura finding, limiti); il referto del 03/12 è intatto; commit atomico del solo referto | Stato: DONE
- 43. Chiusura: voci risolte cancellate da `problemi-aperti.md`, delta nuovi con prova, riga di diario, conteggi allineati, gate finali e push | files: docs/problemi-aperti.md,docs/stato-e-diario.md,README.md,AGENTS.md,docs/development.md | done: ogni difetto nuovo ha prova e data; le voci risolte sono sparite; riga di diario con data, run e conteggi; `make check-console` e (se dopo il passo 15 è cambiato del codice) gli altri gate verdi; nessun segreto/DB/JSON sporco nel commit; CI verde; `main = origin/main` | Stato: DONE

## Criteri di giudizio

Un finding si chiude in **uno** di questi modi, e va scritto nella tabella `chiusura.md` del passo 40
e nel referto del passo 42:

| Esito | Quando | Dove |
|---|---|---|
| `chiuso-prova` | la tupla `(sala, data, titolo normalizzato, orario)` è ancora pubblicata e la run delle 09:30 la espone uguale | `chiusura.md` → referto §Chiusura finding |
| `chiuso-titolo` | la forma della sala compare in API/UI via `display_title` (una delle 15 righe P2) | `chiusura.md` + referto §Titoli per sala |
| `chiuso-latenza` | la causa è il momento della run, non il parsing: la run delle 09:30 ha ciò che quella delle 03:00 non aveva, e il passo 20 sposta l'orario | `chiusura.md` + `docs/deploy.md` |
| `N/A-data-passata` | la data del finding è passata e il sito non la ripubblica più | `chiusura.md` con la data |
| `nuovo` | delta presente in A e in B non elencato nel referto del 03/12 (decisione 9) | `docs/problemi-aperti.md`, non si corregge in questo ciclo |
| `non-valutabile` | fonte irraggiungibile o campo non pubblicato | limiti del referto |

Vincoli della tabella: le 15 righe P2 hanno `n` che somma **134**; i 9 P1 sono F001-F004, F127, F128,
F136, F137, F146; i 4 P0 sono F018-F021. Una riga senza esito è un errore, non un `TODO`.

## Lanes

### Fase codice (dopo il passo 1)

- **S1 — titolo per sala nello scraper** — passi 2-3. File: `scraper/scraper/models.py`,
  `scraper/scraper/main.py`, `scraper/scraper/delta.py`, `scraper/scraper/connectors/uci.py`,
  `scraper/validate_output.py`, `scraper/tests/test_models.py`, `scraper/tests/test_display_title.py`,
  `scraper/tests/test_uci.py`, `scraper/tests/test_fix_validation.py`,
  `docs/scraper/architecture.md`.
- **S2 — parsing Esperia e CineGatti** — passi 4-5. File: `scraper/scraper/connectors/schema_org.py`,
  `scraper/scraper/connectors/cinegatti.py`, `scraper/tests/test_schema_org.py`,
  `scraper/tests/test_cinegatti.py`, `scraper/tests/test_cinema_esperia.py`,
  `docs/scraper/connettori/{cinema-esperia,cinegatti}.md`. Le fixture sono del padre (passo 1) e si
  leggono soltanto.
- **S3 — 7 schede sala** — passo 6. File: `scraper/scraper/config.py`, `scraper/output/cinemas.json`,
  `scraper/tests/test_config.py`, `scraper/tests/test_maps_place_url.py`, `docs/scraper/copertura.md`,
  i 6 file `docs/scraper/connettori/*.md` elencati al passo 6.
- **B1 — backend** — passi 7-11. File backend elencati ai passi 7-10, più
  `docs/backend/{schema-mapping,api,architecture}.md`.
- **A1 — app** — passi 12-14. File: `app/src/screens/FilmsTab.js`,
  `app/src/components/MovieGrid.js`, `app/src/screens/MovieDetailScreen.js`, `docs/app/overview.md`.

Prerequisito: il passo 1 (fixture) è del padre e chiude prima che parta S2. S1, S3, B1 e A1 possono
girare in parallelo. Commit atomici per lane al passo 15.

### Fase verifica 360 (dopo il passo 23)

- **fonti-1** — passi 25 e 34 (temp dir A/B).
- **fonti-2** — passi 26 e 35.
- **fonti-3** — passi 27 e 36.
- **fonti-4** — passi 28 e 37.
- **fonti-5** — passi 29 e 38.
- **fonti-6** — passi 30 e 39.
- **ui** — passi 31-32.
- **padre** — passi 24, 33, 40-43.

### shared

- `docs/briefs/**`, `docs/reviews/**`, `docs/stato-e-diario.md`, `docs/problemi-aperti.md`: **padre**,
  mai nelle lane.
- `docs/scraper/architecture.md`: S1 al passo 3; il padre ci torna da solo al passo 20 per l'orario
  (edit sequenziale, S1 già chiusa).
- `docs/backend/api.md`: B1 al passo 11; il padre ci torna da solo al passo 20 per l'orario.
- `AGENTS.md`, `README.md`, `docs/development.md`: padre (passi 15, 20, 43).
- `scraper/tests/fixtures/*`: padre al passo 1, prima delle lane; S2 li legge soltanto.
- **Nessun file è in due lane contemporaneamente.**

## Cosa non si committa

`scraper/output/{films,movies,showings}.json` (sporchi da prima di questo ciclo), `.env` e varianti,
`backend/data/*.db`, `%TEMP%\cineposto-verifica-360-post-fix\**`, screenshot, script di audit,
`scraper/output/_prod_*`. Nel repo entrano solo i file elencati nei passi.

## Prompt equivalente

```text
Esegui docs/briefs/fix-verifica-360-fonti-app/plan.md dal primo passo con Stato: TODO.
Leggi prima plan-brief.md (aggiornamenti del 2026-12-03 compresi) e la sezione How to resume.
PowerShell: usa curl.exe, non curl. Docker Desktop deve essere acceso.
Non eseguire make scrape prima del passo 17: l'unica run live e' quella del passo 17, via fly ssh.
Le 3 GET del passo 1 sono letture mirate di fixture, non una run.
Non committare scraper/output/{films,movies,showings}.json, .env, DB, %TEMP%, screenshot o script di audit.
Commit atomici, git add esplicito, mai -A, mai --force; push su origin solo a CI verde.
Il referto docs/reviews/verifica-360-fonti-app-2026-12-03.md non si modifica.
Il gate P0/P1 del passo 18 blocca la verifica 360: si parte dal passo 24 solo dopo il verde.
Un delta e' finding solo se compare in A e in B; una data passata e' N/A-data-passata, non un difetto.
1 req/s per host, massimo 3 tentativi, UA del progetto; The Space 403 -> CineMap "indiretto".
Il referto post-fix si chiama verifica-360-fonti-app-post-fix-<D>.md, D = giorno dell'audit.
```

## Esecuzione

`/exec docs/briefs/fix-verifica-360-fonti-app/plan.md auto`

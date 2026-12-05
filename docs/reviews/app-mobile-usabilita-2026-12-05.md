# Referto — usabilità mobile, icone cinema e test frontend

> **Verdetto**: PASS con nits
> **Oggetto**: diff `f312e4d...b62a27e` — 30 file, 16 commit; esclusi `scraper/output/*.json` (baseline sporca preesistente, non del ciclo). Revisione del codice fuori da `package-lock.json`.
> **Gate**: verde — Jest 32/32, `expo export` web, expo-doctor 20/20, Playwright 11 pass + 1 skip previsto, `make check-console` OK.
> **Base**: `f312e4d` → `b62a27e` (`2026-12-05`), piano `docs/briefs/app-mobile-usabilita-test/plan.md`.

Coda del gate:

```text
Test Suites: 5 passed, 5 total
Tests:       32 passed, 32 total
EXITCODE[jest]=0
Web Bundled 702ms index.js (579 modules)
Exported: dist
EXITCODE[expo-export]=0
20/20 checks passed. No issues detected!
EXITCODE[expo-doctor]=0
Running 12 tests using 2 workers
  1 skipped
  11 passed (21.5s)
EXITCODE[playwright]=0
Messaggi di console ASCII: OK
EXITCODE[check-console]=0
```

## Finding

- P1 | `app/src/components/CinemaFilterSheet.js:118` | lo `ScrollView` della lista non ha `keyboardShouldPersistTaps="handled"`: su iOS/Android, con la tastiera aperta dopo aver cercato, il primo tap su una sala chiude solo la tastiera e non seleziona (default `never`); il difetto non emerge dagli E2E, che girano solo sul web | fix: aggiungere `keyboardShouldPersistTaps="handled"` allo `ScrollView` | done: `grep -c keyboardShouldPersistTaps app/src/components/CinemaFilterSheet.js` = 1 e un test RNTL verifica la prop
- P1 | `app/e2e/smoke.spec.js:209` | il test dei marker tratta ogni timeout di 8 s come «MapLibre non partito»: un selettore rinominato, un errore JS nell'iframe o un frame vuoto passano come N/A, quindi la sola prova automatica dei marker da 36 px può restare verde senza misurare nulla | fix: su timeout pretendere `.map-fallback` visibile per accettare N/A, altrimenti fallire | done: disattivando i marker il test diventa rosso
- P2 | `app/src/components/CinemaFilterSheet.js:43` | `query` vive nel componente sempre montato: chiudendo e riaprendo il filtro resta la ricerca precedente (3 righe su 26); lo smoke lo cristallizza come comportamento voluto invece di chiedersi se sia desiderabile | fix: azzerare `query` quando il pannello torna visibile e aggiornare E2E/Jest | done: riaprendo il filtro tornano 27 righe
- P2 | `docs/app/overview.md:308` | «in ciascun project uno dei 6 test è saltato» è falso: `smoke.spec.js:98-101` salta solo sul project `desktop`, quindi 1 skip su 12 esecuzioni; l'intestazione dello stesso documento (riga 5) e il diario dicono correttamente «1 skip» | fix: «uno dei 6 test è saltato sul project desktop» | done: la frase coincide con l'header e con l'output Playwright
- P2 | `app/e2e/smoke.spec.js:167` | la selezione verifica chip e titolo griglia ma non che `filteredFilms` abbia davvero filtrato: con `filteredFilms = films` lo smoke resterebbe verde; nessun test Jest monta `FilmsTab` | fix: dopo la selezione attendere che le card `movie-card-*` siano quelle della sola sala scelta | done: rimuovendo il filtro la suite E2E fallisce
- P2 | `app/src/screens/FilmsTab.js:313` | il bottone filtro misura 22 + 8×2 = 38 px e la chip attiva (`:228`) è alta ~30 px senza `accessibilityRole`: sotto i 44 px chiesti dal brief | fix: `minWidth`/`minHeight` 44 sul bottone e `accessibilityRole="button"` + altezza minima sulla chip | done: entrambi i target misurano ≥44 px e la chip è raggiungibile per ruolo
- P2 | `app/src/components/CinemaFilterSheet.js:127` | riga fissa «Tutti i cinema» e righe delle sale condividono `testID="cinema-filter-row"` (`:97` e `:127`): i test contano 27 righe indistinte e la riga fissa non è indirizzabile | fix: `testID="cinema-filter-all"` sulla riga fissa | done: i test trovano 1 riga fissa + 26 sale separatamente
- P2 | `app/src/components/CinemaFilterSheet.js:122` | una ricerca senza risultati mostra una lista vuota senza messaggio | fix: testo «Nessun cinema trovato» quando `filteredCinemas.length === 0` | done: test con `xyz` trova il messaggio
- P2 | `app/src/components/__tests__/CinemaFilterSheet.test.js:36` | i dati sono detti «26 sale reali» ma Méliès e Città sono scritti senza accento: il test «melies senza accenti» non può fallire se `normalizeText` perde l'NFD; ordine alfabetico e sottotitolo città (decisione 9) non sono mai asseriti | fix: usare i nomi accentati reali e asserire prima riga e città | done: rimuovendo NFD il test diventa rosso
- P2 | `app/src/screens/MovieDetailScreen.js:300` | il badge a 28 px nel dettaglio non ha test: il passo 4 è verificato solo da `grep -c`, e togliere `size={28}` lascia tutti i gate verdi | fix: test RNTL con `getFilmById` mockato che controlla label della sala e stile 28 | done: rimuovendo `size={28}` il test è rosso
- P2 | `app/src/components/mapHtml.js:110` | `JSON.stringify(markers)` finisce dentro `<script>` e l'iframe web non ha `sandbox`: un nome che contiene `</script>` chiude il tag ed esegue markup nell'origine dell'app; l'`href` da API non è validato per schema | fix: serializzare con escape di `<`, `>`, `&` (`\u003c` ecc.) e validare lo schema dell'URL | done: un test con nome `</script><script>x` non produce tag grezzi
- P2 | `app/src/utils/grid.js:9` | il commento dice «Larghezza minima perché una card resti leggibile», ma `MovieGrid.js:15` passa la larghezza esterna: a 640 px si passa a 4 colonne da ~144,5 px, mai 160; il comportamento è identico a prima, la soglia dichiarata no | fix: passare la larghezza al netto di padding e gap, oppure correggere il commento e il test | done: a 640 px la card resta ≥160 px, o la documentazione descrive la formula reale
- P2 | `app/src/utils/__tests__/grid.test.js:20` | il caso «alla soglia dei 480 px» non prova una soglia: 479, 480 e 100 danno 3 per `MIN_COLUMNS`; la transizione 3→4 a 640 px non è coperta | fix: sostituire con 639→3 e 640→4 | done: entrambi i casi presenti e verdi
- P2 | `app/src/utils/__tests__/search.test.js:32` | il brief chiede di gestire `null`, il test copre solo `undefined` | fix: aggiungere `normalizeText(null) === ''` e `matchesQuery(null, 'melies') === false` | done: i due expect presenti
- P2 | `app/src/components/CinemaBadge.js:53` | il `Text` scala col font di sistema dentro un cerchio con `overflow: hidden`: con fontScale alto le iniziali vengono tagliate | fix: `allowFontScaling={false}` o `maxFontSizeMultiplier` sul `Text` | done: prop presente e verificata in test
- P2 | `app/src/components/SwipeableHero.js:19` | `Dimensions.get('window')` è letto una volta a module scope: in rotazione o resize l'altezza dell'hero resta ferma, mentre `slideWidth` si aggiorna | fix: `useWindowDimensions` per l'altezza | done: test con due dimensioni calcola `min(height*0.38, 420)`
- P2 | `.github/workflows/ci.yml:110` | la CI esegue expo-doctor dopo lo smoke, mentre il gate dichiarato nel piano mette expo-doctor prima di Playwright | fix: spostare il passo expo-doctor prima di «Installa Chromium» | done: ordine CI = ordine del piano
- P2 | `AGENTS.md:32` | «Test app (32) | `cd app; npm test`» sta nella tabella dei comandi Docker, ma il comando gira fuori da Docker e non esiste un target `make` | fix: spostare la riga nella tabella «senza Docker» o aggiungere `make test-app` | done: la riga sta solo dove il comando è eseguibile

## Contraddizioni

- `docs/briefs/app-mobile-usabilita-test/plan.md:22` «CinemaBadge a 28 px nel dettaglio, **stessi pixel di oggi**» vs `app/src/components/CinemaBadge.js:53` `fontSize: size * 0.42`: a 28 px il font è 11,76 px, mentre il testo sostituito era 11 px. Il brief `plan-brief.md:105` chiede «nessuna modifica visibile a MovieDetailScreen oltre al riuso del badge».
- `docs/app/overview.md:308` «in ciascun project uno dei 6 test è saltato» vs `app/e2e/smoke.spec.js:98-101`, dove lo skip è solo per `project !== 'mobile'`: 1 skip, non 2.
- `AGENTS.md:31` «Test scraper (506, 1 xfail)» vs `docs/development.md:3` «471 scraper di cui 1 xfail»: conteggi discordi, preesistenti ma nello stesso ciclo di documentazione; va verificato il numero reale e allineato.

Angoli senza rilievo: guardie di `gridColumns`, normalizzazione accenti e ricerca per sottostringa, ramo logo del badge, configurazioni Jest/Playwright, fixture coerente (26 sale, 3 film, 8 spettacoli, Politeama Lucioli senza orari), `check-app-web.sh` ASCII e coerente con 26 sale, riga di diario completa.

Applica: /ship applica i P0/P1 di docs/reviews/app-mobile-usabilita-2026-12-05.md

# Piano — usabilità mobile, icone cinema e test frontend

> Verificato su main (`d112cb3`) il `2026-12-05`. Classe `M`, stile `full`.
> Contratto e decisioni: [plan-brief.md](plan-brief.md). Origine: richiesta utente del `2026-12-04`
> (brief committato in `d112cb3`).

## How to resume

1. Entry point: `/exec docs/briefs/app-mobile-usabilita-test/plan.md auto` (passi brevi, un'onda per volta).
2. Stato: `grep 'Stato: TODO' docs/briefs/app-mobile-usabilita-test/plan.md | grep '^- '`; si parte dal primo `TODO` la cui condizione è vera. `N/A` non è un blocco.
3. Gate, in quest'ordine: `cd app; npm test -- --ci` → `cd app; npx expo export --platform web` → `cd app; npx expo-doctor` → `cd app; npx playwright test` → `make check-console`.
4. Trappole: Docker non serve; PowerShell non accetta `&&` (usa `;`); il primo Playwright richiede `npx playwright install chromium` (~150 MB); `scraper/output/*.json` sono già sporchi (baseline al passo 16) e non si stagiano; `app/dist`, `app/test-results`, `app/playwright-report`, `node_modules` non si committano; Playwright vuole l'export web già fatto.
5. Accessi: nessun backend, le fixture stanno in `app/e2e/fixtures/api.json`; la mappa usa unpkg/OpenFreeMap (rete o WebGL assenti → check marker `N/A`, geometria coperta dal passo 9); nessun telefono fisico.
6. Primo blocco: 0 se non è `DONE`, altrimenti 1.

## Passi

- 0. Committare solo il contratto di questo ciclo | files: `docs/briefs/app-mobile-usabilita-test/plan.md` | done: `git show --name-only --format= HEAD` elenca solo `plan.md` | Stato: DONE
- 1. Installare e configurare Jest (jest-expo, RNTL 14 + test-renderer) e Playwright, senza toccare il codice dell'app; script `test` = `jest` e `test:e2e` = `playwright test`; `jest.config.js` ignora `e2e/` e usa `jest.setup.js` (mock AsyncStorage e Ionicons); `.gitignore` copre gli artefatti Playwright | files: `app/package.json`, `app/package-lock.json`, `app/jest.config.js`, `app/jest.setup.js`, `app/.gitignore` | done: `cd app; npm test -- --passWithNoTests` esce 0 e `npx playwright --version` stampa `1.` | Stato: DONE
- 2. Estrarre `gridColumns(width)` (3..6 colonne, soglia 160 px) e la ricerca senza accenti (NFD), far usare l'helper a `MovieGrid` e aggiungere `testID` alle card | files: `app/src/utils/grid.js`, `app/src/utils/search.js`, `app/src/components/MovieGrid.js`, `app/src/utils/__tests__/grid.test.js`, `app/src/utils/__tests__/search.test.js` | done: `cd app; npm test -- grid search` verde (390 → 3, 1280 → 6; `melies` trova Méliès e `citta` trova Città) | Stato: DONE
- 3. Creare `CinemaBadge` (logo o iniziali nel colore sala, prop `size`, `accessibilityLabel`) | files: `app/src/components/CinemaBadge.js`, `app/src/components/__tests__/CinemaBadge.test.js` | done: `cd app; npm test -- CinemaBadge` verde (senza logo mostra le iniziali; con logo rende `Image`) | Stato: TODO
- 4. Adottare `CinemaBadge` a 28 px nel dettaglio, stessi pixel di oggi | files: `app/src/screens/MovieDetailScreen.js` | done: `grep -c "CinemaBadge" app/src/screens/MovieDetailScreen.js` ≥ 2 e `cinemaInitialsBadge` non compare più | Stato: TODO
- 5. Creare `CinemaFilterSheet`: bottom sheet 85% (`maxWidth` 560 su web), campo ricerca, riga fissa «Tutti i cinema», 26 sale alfabetiche con città, badge 36, `(nessun orario)`, righe ≥ 44 px | files: `app/src/components/CinemaFilterSheet.js`, `app/src/components/__tests__/CinemaFilterSheet.test.js` | done: `cd app; npm test -- CinemaFilterSheet` verde (27 righe, `Terni` → 3, `melies` → 2, selezione chiama `onSelect`) | Stato: TODO
- 6. Ridurre l'hero mobile a `Math.min(height * 0.38, 420)` | files: `app/src/components/SwipeableHero.js` | done: `grep -n "Math.min(height \* 0.38, 420)" app/src/components/SwipeableHero.js` restituisce 1 riga | Stato: TODO
- 7. Sostituire il modal del filtro con `CinemaFilterSheet`, compattare l'header (logo 132×40, marginTop 32 nativo / 12 web) e dare `accessibilityLabel` al bottone filtro | files: `app/src/screens/FilmsTab.js` | done: `cd app; npm test` verde, `CinemaFilterSheet` importato e nessun `modalOption` residuo in `FilmsTab.js` | Stato: TODO
- 8. Sostituire il pallino della lista Località con `CinemaBadge` 40 px e `testID` per riga | files: `app/src/screens/LocationTab.js` | done: `grep -c "CinemaBadge" app/src/screens/LocationTab.js` ≥ 2 e nessun uso di `styles.dot` | Stato: TODO
- 9. Ridurre i marker a 36 px (iniziali 12 px), popup a 10 px e offset a 20; blindare i valori con un test sull'HTML generato | files: `app/src/components/mapHtml.js`, `app/src/components/__tests__/mapHtml.test.js` | done: `cd app; npm test -- mapHtml` verde (`width: 36px`, `font-size: 12px`, `padding: 10px`, `offset: 20`) | Stato: TODO
- 10. Aggiungere la config Playwright (project `mobile` 390×844 e `desktop` 1280×800, webServer su `node ../scripts/serve-web.mjs dist 3100`) e la fixture API con 26 sale, 3 film, 8 spettacoli, poster `null`, Politeama Lucioli senza orari | files: `app/playwright.config.js`, `app/e2e/fixtures/api.json` | done: `cd app; npx playwright install chromium; npx playwright test --list --pass-with-no-tests` esce 0 e la fixture conta 26 cinema / 3 film / 8 spettacoli | Stato: TODO
- 11. Scrivere lo smoke E2E: Home con la prima riga di griglia sopra la tab bar, filtro con 27 righe scrollabili fino all'ultima sala, ricerca `Terni`, chiusura alla selezione, Località con 26 righe e badge, marker 36 px se il frame è pronto, 0 `pageerror`; colonne 3 su mobile e 6 su desktop. Le risposte `/api/v1/**` sono intercettate con header CORS | files: `app/e2e/smoke.spec.js` | done: `cd app; npx expo export --platform web; npx playwright test` verde su entrambi i project | Stato: TODO
- 12. Aggiungere al job `app` della CI `npm test -- --ci` e Playwright (install chromium con dipendenze) dopo l'export | files: `.github/workflows/ci.yml` | done: `grep -n "npm test -- --ci" .github/workflows/ci.yml` e `grep -n "playwright test" .github/workflows/ci.yml` trovano le righe; `git diff --check` pulito | Stato: TODO
- 13. Aggiornare la checklist di `check-app-web.sh` (loghi o iniziali in filtro e Località, filtro scorrevole), solo caratteri ASCII | files: `scripts/check-app-web.sh` | done: `make check-console` verde | Stato: TODO
- 14. Documentare filtro, hero 0.38, mappa 36 e comandi di test; intestazioni con lo sha del commit di codice del ciclo | files: `docs/app/overview.md`, `docs/development.md`, `AGENTS.md` | done: `0.38` in `overview.md`, `npx playwright test` in `development.md`, `cd app; npm test` in `AGENTS.md` | Stato: TODO
- 15. Aggiungere la riga di diario del ciclo: file toccati, gate, limite «nessun telefono fisico», esito marker | files: `docs/stato-e-diario.md` | done: `Get-Content docs/stato-e-diario.md -Tail 5` contiene `2026-12-05` | Stato: TODO
- 16. Gate finale e controllo dell'albero: tutti i gate del punto 3, baseline dei JSON di scraper, nessun artefatto non tracciato | files: nessuno | done: tutti i gate verdi; `git diff --numstat -- scraper/output` restituisce esattamente `78 119 films.json`, `2946 3346 movies.json`, `2677 3074 showings.json`; `git status --porcelain` non aggiunge file fuori dal piano | Stato: TODO

## Criteri di giudizio

| Esito | Quando | Dove si scrive |
|---|---|---|
| `fatto` | Test/I verifica il comportamento nominato; E2E verde su entrambi i project | `Stato: DONE` del passo |
| `escluso` | Comportamento coperto da E2E invece che da Jest (es. lista Località) | nota nella riga di diario del passo |
| `N/A` | Marker: MapLibre non parte (WebGL/rete) e il frame mostra il fallback | riga di diario; la geometria resta coperta dal passo 9 |
| `N/A` | Gate Docker `make test` / `make lint` / `make check-app-web`: nessun file Python o seed coinvolto | riga di diario, mai un verde finto |
| `bloccato` | Un test nominato non passa dopo due tentativi o una dipendenza SDK è incompatibile | si ferma, si annota il comando e l'errore; nessun test indebolito |

## Lanes

- **Onda 0, fuori lane**: passi 0-1 (contratto, infrastruttura test).
- **`fondamenta-ui`** — passi 2, 3, 4 — `app/src/utils/grid.js`, `app/src/utils/search.js`, `app/src/components/MovieGrid.js`, `app/src/components/CinemaBadge.js`, `app/src/screens/MovieDetailScreen.js` + i rispettivi `__tests__`.
- **`filtro`** — passo 5 — `app/src/components/CinemaFilterSheet.js` + test.
- **`home-mobile`** — passi 6, 7 — `app/src/components/SwipeableHero.js`, `app/src/screens/FilmsTab.js`. Dipende da `fondamenta-ui` e `filtro`.
- **`localita-mappa`** — passi 8, 9 — `app/src/screens/LocationTab.js`, `app/src/components/mapHtml.js` + test.
- **`e2e`** — passi 10, 11 — `app/playwright.config.js`, `app/e2e/fixtures/api.json`, `app/e2e/smoke.spec.js`. Dipende da `home-mobile` e `localita-mappa`.
- **`ci-docs`** — passi 12, 13, 14, 15 — `.github/workflows/ci.yml`, `scripts/check-app-web.sh`, `docs/app/overview.md`, `docs/development.md`, `AGENTS.md`, `docs/stato-e-diario.md`. Dopo `e2e`.

`shared:` `app/package.json`, `app/package-lock.json`, `app/jest.config.js`, `app/jest.setup.js`, `app/.gitignore` → padrone l'onda 0 (passo 1). `docs/briefs/app-mobile-usabilita-test/plan.md` → padrone il passo 0. Nessun altro file conteso.

## Prompt equivalente

```text
Esegui docs/briefs/app-mobile-usabilita-test/plan.md dal primo passo TODO.
Leggi prima plan-brief.md. Non toccare scraper/, backend/, data/**, .env*.
Non lanciare `make scrape`. Non committare scraper/output/*.json (sono già sporchi
in partenza: baseline al passo 16), app/dist, test-results, playwright-report,
node_modules. Un passo per volta; dopo ogni passo esegui il suo `done`.
Ordine gate: npm test, expo export web, expo-doctor, playwright test, make check-console.
Se un test nominato non passa dopo due tentativi, fermati e annota comando + errore:
non indebolire i test. Non serve Docker né il backend: le fixture E2E sono committate.
```

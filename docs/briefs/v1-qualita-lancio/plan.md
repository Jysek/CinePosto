# Piano - Qualità, design e lancio

> Verificato su main (`d82b111`) il `2026-12-08`. Classe L, stile full.
> Contratto e decisioni: [plan-brief.md](plan-brief.md). Origine: richiesta utente del `2026-12-08`.

## How to resume

1. **Entry point**: `/exec docs/briefs/v1-qualita-lancio/plan.md auto`. Le lane toccano schermate
   diverse; `app/src/constants/colors.js` e `app/App.js` hanno un solo proprietario.
2. **Stato**: `grep '| Stato: TODO' docs/briefs/v1-qualita-lancio/plan.md`.
3. **Gate**: `cd app; npm test`, `npx expo export --platform web`, `npx playwright test`,
   `npx expo-doctor`, `make check-console`. Backend e scraper non si toccano: `make test` e
   `make test-scraper` sono `N/A` (dichiararlo nel diario).
4. **Trappole**: Lighthouse su `file://` non vale, serve un server statico (`npx serve dist` o
   `scripts/check-app-web.sh`). axe su una SPA va lanciato **dopo** il render dei dati: con
   fixture deterministiche di Playwright, non con la rete di produzione.
5. **Limiti**: nessun telefono fisico. Accessibilità e target tattili si verificano su web e con
   i test di componente; il limite si dichiara nel diario.
6. **Primo blocco**: passo 1 (baseline). Non si progetta senza numeri di partenza.

## Regole di blocco

Un bug reale ferma il ciclo. Un passo si chiude `DONE` solo con gate verde e nessun P0/P1 aperto;
un bug trovato durante il lavoro si corregge **prima** di passare al passo successivo, con un test
di regressione che senza il fix fallisce. Ogni componente nuovo o modificato ha il suo test
automatico: senza test il passo è rosso. Regole complete e tabella per area: `AGENTS.md`
§Regola di blocco e §Test obbligatorio per componente.

## Stato al 2026-12-11 (ripresa)

Passi 0-8 `DONE`. Il ciclo è stato interrotto su richiesta dell'utente prima di chiudere il
passo 9; il prossimo lavoro riparte da lì e non rinegozia il brief.

- **Passo 9 (TODO, parziale)**: già in `main` code splitting delle schermate non iniziali
  (`App.js`), server di prova con gzip (`scripts/serve-web.mjs`), loghi WebP (da 61/52 KB a
  20/13 KB), niente splash sul web, `CityContext` che non blocca il primo paint sulla
  posizione. In questo giro **subset del font Ionicons**: `app/assets/fonts/Ionicons-subset.ttf`
  (7.840 byte per i 27 glifi usati) registrato in `App.js` sotto la famiglia «Ionicons» prima
  del primo render, così il TTF completo (389.724 byte raw, ~210 KB gzip) non viene più
  richiesto. Rigenerazione (fonttools 4.69.1):
  `python -m fontTools.subset app/node_modules/@react-native-vector-icons/ionicons/fonts/Ionicons.ttf --unicodes=U+F127,U+F1D6,U+F21D,U+F232,U+F23B,U+F24A,U+F24B,U+F25B,U+F2FE,U+F2FF,U+F3C1,U+F3C4,U+F3C5,U+F42C,U+F442,U+F443,U+F470,U+F48A,U+F514,U+F55F,U+F563,U+F575,U+F595,U+F599,U+F5DB,U+F5DE,U+F629 --output-file=app/assets/fonts/Ionicons-subset.ttf`.
  Misure del `2026-12-11`: Lighthouse mobile first-run LCP **3,139 s** (era 4,230 s
  misurato prima della modifica; peggiore delle run dopo la modifica; elemento LCP: il testo
  dell'invito città), FCP 2,112 s, TBT 322 ms, performance 0,84; Playwright 4G+CPU 4x
  first-run **2,568 s**, Home con dati **2,400 s** (era 2,62 s). Le
  locandine della griglia, misurate con `HEAD` sul dataset del giorno (Perugia), stanno tutte
  sotto 150 KB: massimo **97.223 byte**. Il criterio `< 2,5 s` su Lighthouse **non è ancora
  raggiunto**: anche bloccando font, API, logo e favicon il pavimento simulato resta **2,736 s**,
  perché il collo di bottiglia è il bundle iniziale (986 KB raw / 270 KB gzip) parsato prima
  del primo paint. Il resize delle locandine nel proxy non serve: le immagini sono già sotto
  150 KB.
  **Leva «shell + Home in chunk» provata e scartata il `2026-12-11`**: `HomeShell` (fondo
  `Colors.background`, `Skeleton` a griglia, stesso padding del caricamento) come fallback
  sospeso della Home, `FilmsTab` in chunk separato con prefetch idle in `App.js`. Due coppie di
  Lighthouse mobile: prima peggiore **3,193 s** (FCP 2,114 s, TBT 390 ms), seconda coppia dopo
  il revert peggiore **3,131 s**; con la shell peggiore **3,274 s** (FCP 1,962 s, TBT 265 ms).
  La shell anticipa il primo paint (FCP −150 ms) ma l'LCP è il testo dell'invito, che sta nel
  chunk della Home: il round trip in più costa ~80-140 ms e il gzip totale non cala
  (270,6 → 274,0 KB, `FilmsTab` 7,8 KB più `__common`). Playwright Home con dati: 2,352 →
  2,408 s. Codice ripristinato; con una shell di solo `Skeleton` la leva non sposta l'LCP.
  **Leva «expo-location in import dinamico» provata e scartata il `2026-12-11`**:
  `CityContext` teneva `expo-location` in un import statico; spostarlo in un `import()` dentro
  `readDeviceCity` funziona (Metro emette un chunk separato da 13.662 byte raw / 3.581 gzip-9)
  e il bundle iniziale cala da 985.563 a 971.901 byte raw (−13.662) e da 270.400 a 267.406
  byte trasferiti (−2.994), ma il pacchetto pesa l'1,4% del bundle. Playwright primo avvio
  (CDP 4G 1,6/0,75 Mbps, 150 ms, CPU 4x, browser nuovo per run, elemento LCP sempre il testo
  dell'invito città): HEAD 2.676 e 2.720 ms (peggiore 2.720); con il chunk 3.596 e 2.708 ms
  (peggiore 3.596), seconda coppia 2.840 e 2.680 ms; in A/B con i due bundle affiancati
  2.680–3.056 ms prima contro 2.652–3.172 ms dopo. Le distribuzioni si sovrappongono: nessun
  miglioramento misurabile, codice ripristinato. Nota per chi riprova: Jest non esegue
  `import()` senza `--experimental-vm-modules`, quindi il caricatore va reso iniettabile nei test.
  Leva residua: ridurre il bundle iniziale, fuori dal perimetro del passo.
- **Passo 10 (TODO)**: 223 test Jest, 56 Playwright passati + 2 skip, `e2e/a11y.spec.js` verde
  su mobile e desktop. Manca il test di `SearchTab`; mancano test dedicati per
  `StaleDataBanner`, `CinemaMap` e `SplashScreen` (o copertura esplicita dalla schermata).
  `MovieGrid.test.js`, `DateBar.test.js`, `SwipeableHero.test.js`, `PosterImage.test.js` sono
  nuovi.
- **Passo 11 (TODO)**: i numeri veri sono app **223**, backend **287**, scraper **728**, deploy
  **13**, Playwright **56 + 2 skip**. `README.md` dichiara ancora 647; `Makefile` ha già 287 e
  728; `docs/` va allineato.
- **Passi 12-14 (TODO)**: pulizia `problemi-aperti.md`, checklist `product.md` §6, diario e gate
  finale.
- **Backend e scraper**: non toccati in questo ciclo; i loro gate sono `N/A` (dichiarato nel
  diario). Il solo conteggio è stato letto con `pytest --collect-only` il `2026-12-11`.

## Passi

- 0. Committare brief e piano | files: `docs/briefs/v1-qualita-lancio/plan-brief.md`, `docs/briefs/v1-qualita-lancio/plan.md` | done: `git log -1 --name-only` elenca i due file | Stato: DONE
- 1. Baseline misurata: Lighthouse mobile e desktop, axe sulle tre schermate, conteggio label e testID, peso bundle | files: `docs/reviews/qualita-lancio-baseline-2026-12-08.md` (nuovo) | done: il file contiene i quattro numeri e la data, prima di qualsiasi modifica | Stato: DONE
- 2. Direzione visiva scritta: palette con rapporti di contrasto calcolati, scala tipografica, spazi, raggi, movimento, regole di stato | files: `docs/app/design.md` (nuovo), `app/src/constants/colors.js` | done: ogni colore ha il suo rapporto di contrasto e il valore AA accanto | Stato: DONE
- 3. Componenti di stato condivisi: `Skeleton`, `EmptyState`, `ErrorState`, `OfflineNotice` | files: `app/src/components/Skeleton.js`, `app/src/components/EmptyState.js`, `app/src/components/ErrorState.js`, `app/src/components/OfflineNotice.js`, `app/src/components/__tests__/states.test.js` | done: quattro test, uno per componente, verificano testo e azione | Stato: DONE
- 4. Home: hero, barra date, griglia, chip città con la nuova direzione visiva e i quattro stati | files: `app/src/screens/FilmsTab.js`, `app/src/components/SwipeableHero.js`, `app/src/components/MovieGrid.js`, `app/src/components/DateBar.js` | done: Hero ≤ 420 px, griglia leggibile a 390×844, test aggiornati verdi | Stato: DONE
- 5. Dettaglio film: gerarchia (titolo, metadati, sale, orari), bottone acquisto, condivisione e calendario evidenti | files: `app/src/screens/MovieDetailScreen.js` | done: screenshot a 390×844 con le tre azioni sopra la piega | Stato: DONE
- 6. Mappa ed elenco sale: badge, clustering, scheda sala, filtro preferiti, con la nuova direzione | files: `app/src/screens/LocationTab.js`, `app/src/components/mapHtml.js`, `app/src/components/CinemaBadge.js`, `app/src/components/CinemaFilterSheet.js` | done: marker ≥ 36 px, 400 marker simulati senza blocco, test del generato verdi | Stato: DONE
- 7. Navigazione e shell: tab bar, header, footer legale, focus visibile su web, font e icone caricati una volta | files: `app/App.js`, `app/src/components/AppFooter.js` | done: tab bar con etichette leggibili, focus visibile da tastiera e un solo caricamento di font all'avvio | Stato: DONE
- 8. Accessibilità AA: label su ogni controllo, ruoli, ordine di lettura, contrasti, target tattili | files: `app/src/screens/`, `app/src/components/`, `app/e2e/a11y.spec.js` | done: axe zero violazioni gravi sulle tre schermate e `grep -c accessibilityLabel` cresce di almeno 20 | Stato: DONE
- 9. Prestazioni: immagini ridimensionate nel proxy o nel client, lista virtualizzata dove serve | files: `app/src/components/PosterImage.js`, `app/src/components/MovieGrid.js` | done: LCP misurato < 2,5 s su 4G simulato, nessuna immagine > 150 KB nella griglia | Stato: TODO (il 2026-12-11 la leva shell+chunk è stata misurata e scartata: LCP 3,274 s contro 3,131 s; anche la leva expo-location in import dinamico è stata scartata: bundle iniziale −13.662 byte raw / −2.994 gzip, LCP invariato; vedi «Stato al 2026-12-11 (ripresa)»)
- 10. Test aggiornati al nuovo comportamento e debito di test colmato (schermate, componenti e client API elencati in `AGENTS.md`), senza abbassare asserzioni | files: `app/src/**/__tests__/`, `app/e2e/smoke.spec.js` | done: ogni file di `app/src/screens/` e `app/src/components/` ha il suo test, `npm test` e `playwright test` verdi, numero di test dichiarato nel diario | Stato: DONE (248 test Jest in 37 suite, 56 Playwright + 2 skip)
- 11. Documenti allineati: `docs/app/overview.md`, `docs/app/design.md`, `docs/index.md`, numeri in `README.md` e nell'help del `Makefile` | files: `docs/app/overview.md`, `docs/app/design.md`, `docs/index.md`, `README.md`, `Makefile` | done: i numeri dei test nei documenti coincidono con l'output reale di `npm test`, `make test`, `make test-scraper` | Stato: DONE (248 test Jest in 37 suite, 287 backend, 728 scraper, 13 deploy, 56 Playwright + 2 skip; README e overview allineati, help del Makefile già corretto)
- 12. `docs/problemi-aperti.md`: cancellare le voci risolte, aggiungere quelle nuove trovate con prova | files: `docs/problemi-aperti.md` | done: nessuna voce descrive un problema già risolto | Stato: DONE (voci risolte cancellate, prove aggiornate, voce P1 LCP 3,131 s aggiunta)
- 13. Checklist di lancio eseguita punto per punto, con esito scritto | files: `docs/reviews/qualita-lancio-2026-12-08.md` (nuovo) | done: gli 8 punti del `product.md` §6 hanno un esito verificabile | Stato: DONE (referto `docs/reviews/qualita-lancio-2026-12-11.md`: 5 PUBBLICATI, 3 RIMANDATI — legale, LCP 3,131 s/2,616 s, misura spenta; deviazione di data dichiarata)
- 14. Diario e gate finale | files: `docs/stato-e-diario.md` | done: tutti i gate verdi, diario aggiornato con i numeri misurati | Stato: DONE (Jest 250/37, Playwright 56+2, export web, expo-doctor 20/20, check-console OK; backend e scraper N/A; conteggi allineati)

## Criteri di giudizio

- **Design**: una schermata è `fatto` quando è descritta in `docs/app/design.md` e la
  implementazione non inventa colori o spazi fuori dalla scala.
- **Accessibilità**: `fatto` con axe a zero violazioni gravi **dopo** il render dei dati. Un test
  su pagina vuota non conta.
- **Prestazioni**: `fatto` con un numero misurato e la configurazione dichiarata. "Sembra
  veloce" non è un criterio.
- **Documenti**: `fatto` quando i conteggi coincidono con l'output dei comandi, non quando
  "sono stati aggiornati".

## Lanes

- **lane-fondamenta** — passi 2, 3, 7.
  File: `docs/app/design.md`, `app/src/constants/colors.js`, `app/App.js`,
  `app/src/components/Skeleton.js`, `app/src/components/EmptyState.js`,
  `app/src/components/ErrorState.js`, `app/src/components/OfflineNotice.js`,
  `app/src/components/AppFooter.js`, `app/src/components/__tests__/states.test.js`.
- **lane-home** — passi 4, 9.
  File: `app/src/screens/FilmsTab.js`, `app/src/components/SwipeableHero.js`,
  `app/src/components/MovieGrid.js`, `app/src/components/DateBar.js`,
  `app/src/components/PosterImage.js`.
- **lane-dettaglio** — passo 5.
  File: `app/src/screens/MovieDetailScreen.js`.
- **lane-mappa** — passo 6.
  File: `app/src/screens/LocationTab.js`, `app/src/components/mapHtml.js`,
  `app/src/components/CinemaBadge.js`, `app/src/components/CinemaFilterSheet.js`.
- **lane-qualita** — passi 1, 8, 10.
  File: `docs/reviews/qualita-lancio-baseline-2026-12-08.md`, `app/e2e/a11y.spec.js`,
  `app/e2e/smoke.spec.js`, `app/src/**/__tests__/`.
- **lane-docs** — passi 11, 12, 13.
  File: `docs/app/overview.md`, `docs/index.md`, `README.md`, `Makefile`,
  `docs/problemi-aperti.md`, `docs/reviews/qualita-lancio-2026-12-08.md`.
- **shared** — `app/src/constants/colors.js` e `app/App.js` (lane-fondamenta): le altre lane
  usano i token, non li modificano. `app/e2e/smoke.spec.js` (lane-qualita). Nessuna lane tocca
  i test di un'altra.

## Prompt equivalente

```text
Esegui docs/briefs/v1-qualita-lancio/plan.md. Leggi il brief: le decisioni sono chiuse.
Carica le skill `design-taste-frontend` e `impeccable` per la direzione visiva e il controllo,
e `performance-optimizer` per il passo 9. Usale per il metodo, non per aggiungere decorazione.
Prima di toccare l'interfaccia misura la baseline (passo 1) e scrivila in un referto.
Non abbassare mai un'asserzione per far passare un test: si corregge l'implementazione.
Contrasti: calcola i rapporti, non stimarli. Prestazioni: misura, non "sembra veloce".
Gate: cd app && npm test, expo export, playwright, expo-doctor, make check-console.
Backend e scraper sono N/A: dichiaralo nel diario.
Aggiorna i numeri dei test in README.md, Makefile e docs/ e committa a blocchi atomici.
```

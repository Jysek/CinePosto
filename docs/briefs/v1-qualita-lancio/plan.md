# Piano - Qualità, design e lancio

> Verificato su main (`1ffee4b`) il `2026-12-11`. Classe L, stile full.
> Contratto e decisioni: [plan-brief.md](plan-brief.md). Origine: richiesta utente del `2026-12-08`.

## How to resume

1. **Entry point**: `/exec docs/briefs/v1-qualita-lancio/plan.md auto`. Le lane toccano schermate
   diverse; `app/src/constants/colors.js` e `app/App.js` hanno un solo proprietario.
2. **Stato**: `grep '| Stato: TODO' docs/briefs/v1-qualita-lancio/plan.md`.
3. **Gate**: `cd app; npm test`, `npx expo export --platform web`, `npx playwright test`,
   `npx expo-doctor`, `make check-console`. Il backend è stato toccato dai fix del `2026-12-11`
   (`2dc5a6e`, `1ffee4b`): il suo gate è `make test` **293**. Lo scraper è stato toccato dal P0
   del registro (`ad1add8`) e dalla guardia sul Dockerfile (`69043bd`): il suo gate è
   `make test-scraper` **735**; il deploy è `make deploy-test` **14**.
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

## Stato finale al 2026-12-11

Passi 0-14 `DONE`. Il `2026-12-11` la review di chiusura
[`docs/reviews/v1-qualita-lancio-2026-12-11.md`](../../reviews/v1-qualita-lancio-2026-12-11.md)
ha dato **BLOCK** con cinque P1, tutti chiusi nello stesso giorno con test di regressione:

- `2dc5a6e` e `301ba26`: l'HTML servito dichiara `lang="it"` (backend e lato app web).
- `a61808f`: il legale è raggiungibile da ogni schermata principale (footer ovunque, rotta
  `Legal` in tutti gli stack, test da Cerca, Località e dettaglio).
- `5e0d35d`: la Home senza data resta sulla radice, mai `/oggi/undefined`.
- `b7c6051`: i target della mappa passano da 40 a 44 px (marker e cluster).
- P2 chiusi: `4dc4543` (Riprova nel dettaglio offline), `a306d53` (lo smoke intercetta anche i
  `console.error`), `1ffee4b` (`og:image` dei film dal proxy locandine), più i conteggi, il nome
  della baseline e `docs/index.md` allineati in questo giro.

- **Q3 (LCP) rinegoziato con decisione esplicita del `2026-12-11`**, non raggiunto. La misura che
  vale è quella reale 4G applicata: **2,600 s** Playwright CDP (1,6/0,75 Mbps, latenza 150 ms,
  CPU 4×, primo avvio; peggiore di due run: 2,572 e 2,600 s). Lighthouse 13.8 mobile simulato dà
  **3,043 s** (peggiore di 3,019 e 3,043 s) ed è dichiarato **diagnostica più severa, non gate**.
  Primo paint reale senza throttling: **0,40 s**. Pavimento del bundle iniziale: **2,736 s**
  bloccando ogni sottorisorsa (986 KB raw / 270 KB gzip). Leve misurate e scartate: subset del
  font Ionicons (tenuta, −1,1 s), shell+chunk della Home (+81 ms), `expo-location` in import
  dinamico (−3 KB gzip, LCP invariato). La decisione vive in `plan-brief.md` (Q3 e criterio 5) e
  `product.md` §6/§9.
- **Misura attiva `RIMANDATO` per scelta del `2026-12-11`**: `ANALYTICS_SRC` vuota, fornitore U3
  non scelto, privacy 1.2 dichiara nessuna misura. Si lancia senza misura attiva, con il motivo
  scritto in `product.md` §6 e nel diario.
- **Test e deploy**: app **258** (37 suite), Playwright **66 passati + 2 skip**, backend **293**,
  scraper **735**, deploy **14**, totale **1.300**. La produzione è aggiornata al `2026-12-11`
  (`deployment-01M9JP4R5M1X34DBJWG3CEQ4DE`): `lang="it"`, primo paint 0,53-0,74 s, 30 cinema.
- **Backend e scraper**: il backend è stato toccato dai fix (`2dc5a6e`, `1ffee4b`), gate
  `make test` **293**; lo scraper è stato toccato dal P0 del registro (`ad1add8`) e dalla rete
  di sicurezza (`69043bd`), gate `make test-scraper` **735**.
- **P0 della produzione (chiuso)**: la run delle 09:00 non aggiornava i dati dal 10 dicembre
  perché l'immagine installava lo scraper in `site-packages` e il registro non si trovava. Fix,
  test e run manuale: 30 cinema, 2159 spettacoli, `is_stale=false`. Prova definitiva: la run
  automatica del `2026-12-12` alle 09:00.

## Passi

- 0. Committare brief e piano | files: `docs/briefs/v1-qualita-lancio/plan-brief.md`, `docs/briefs/v1-qualita-lancio/plan.md` | done: `git log -1 --name-only` elenca i due file | Stato: DONE
- 1. Baseline misurata: Lighthouse mobile e desktop, axe sulle tre schermate, conteggio label e testID, peso bundle | files: `docs/reviews/qualita-lancio-baseline-2026-12-11.md` (nuovo; rinominato dal vecchio nome `-2026-12-08` perché la misura è del `2026-12-11`) | done: il file contiene i quattro numeri e la data, prima di qualsiasi modifica | Stato: DONE
- 2. Direzione visiva scritta: palette con rapporti di contrasto calcolati, scala tipografica, spazi, raggi, movimento, regole di stato | files: `docs/app/design.md` (nuovo), `app/src/constants/colors.js` | done: ogni colore ha il suo rapporto di contrasto e il valore AA accanto | Stato: DONE
- 3. Componenti di stato condivisi: `Skeleton`, `EmptyState`, `ErrorState`, `OfflineNotice` | files: `app/src/components/Skeleton.js`, `app/src/components/EmptyState.js`, `app/src/components/ErrorState.js`, `app/src/components/OfflineNotice.js`, `app/src/components/__tests__/states.test.js` | done: quattro test, uno per componente, verificano testo e azione | Stato: DONE
- 4. Home: hero, barra date, griglia, chip città con la nuova direzione visiva e i quattro stati | files: `app/src/screens/FilmsTab.js`, `app/src/components/SwipeableHero.js`, `app/src/components/MovieGrid.js`, `app/src/components/DateBar.js` | done: Hero ≤ 420 px, griglia leggibile a 390×844, test aggiornati verdi | Stato: DONE
- 5. Dettaglio film: gerarchia (titolo, metadati, sale, orari), bottone acquisto, condivisione e calendario evidenti | files: `app/src/screens/MovieDetailScreen.js` | done: screenshot a 390×844 con le tre azioni sopra la piega | Stato: DONE
- 6. Mappa ed elenco sale: badge, clustering, scheda sala, filtro preferiti, con la nuova direzione | files: `app/src/screens/LocationTab.js`, `app/src/components/mapHtml.js`, `app/src/components/CinemaBadge.js`, `app/src/components/CinemaFilterSheet.js` | done: marker ≥ 44 px (target tattile, portati da 40 px con `b7c6051`), 400 marker simulati senza blocco, test del generato verdi | Stato: DONE
- 7. Navigazione e shell: tab bar, header, footer legale, focus visibile su web, font e icone caricati una volta | files: `app/App.js`, `app/src/components/AppFooter.js` | done: tab bar con etichette leggibili, focus visibile da tastiera e un solo caricamento di font all'avvio | Stato: DONE
- 8. Accessibilità AA: label su ogni controllo, ruoli, ordine di lettura, contrasti, target tattili | files: `app/src/screens/`, `app/src/components/`, `app/e2e/a11y.spec.js` | done: axe zero violazioni gravi sulle tre schermate e `grep -c accessibilityLabel` cresce di almeno 20 | Stato: DONE
- 9. Prestazioni: immagini ridimensionate nel proxy o nel client, lista virtualizzata dove serve | files: `app/src/components/PosterImage.js`, `app/src/components/MovieGrid.js` | done: LCP misurato in configurazione 4G dichiarata e criterio rinegoziato per iscritto, nessuna immagine > 150 KB nella griglia | Stato: DONE (criterio **cambiato con decisione esplicita del `2026-12-11`**: 2,600 s Playwright CDP peggiore di due run, 3,043 s Lighthouse mobile simulato come diagnostica più severa e non gate, 0,40 s di primo paint reale, pavimento 2,736 s del bundle iniziale 986 KB raw / 270 KB gzip; leve scartate: shell+chunk della Home +81 ms, `expo-location` dinamico −3 KB gzip con LCP invariato; vedi «Stato finale al 2026-12-11»)
- 10. Test aggiornati al nuovo comportamento e debito di test colmato (schermate, componenti e client API elencati in `AGENTS.md`), senza abbassare asserzioni | files: `app/src/**/__tests__/`, `app/e2e/smoke.spec.js` | done: ogni file di `app/src/screens/` e `app/src/components/` ha il suo test, `npm test` e `playwright test` verdi, numero di test dichiarato nel diario | Stato: DONE (258 test Jest in 37 suite, 66 Playwright + 2 skip)
- 11. Documenti allineati: `docs/app/overview.md`, `docs/app/design.md`, `docs/index.md`, numeri in `README.md` e nell'help del `Makefile` | files: `docs/app/overview.md`, `docs/app/design.md`, `docs/index.md`, `README.md`, `Makefile` | done: i numeri dei test nei documenti coincidono con l'output reale di `npm test`, `make test`, `make test-scraper` | Stato: DONE (258 test Jest in 37 suite, 293 backend, 728 scraper, 13 deploy, 1.292 totali, 66 Playwright + 2 skip; README, AGENTS.md, overview, panoramica, development e help del Makefile allineati)
- 12. `docs/problemi-aperti.md`: cancellare le voci risolte, aggiungere quelle nuove trovate con prova | files: `docs/problemi-aperti.md` | done: nessuna voce descrive un problema già risolto | Stato: DONE (voci risolte cancellate, prove e righe aggiornate; la voce P1 LCP è stata rimossa: la decisione vive in `plan-brief.md` e `product.md`)
- 13. Checklist di lancio eseguita punto per punto, con esito scritto | files: `docs/reviews/qualita-lancio-2026-12-11.md` (nuovo), `docs/reviews/v1-qualita-lancio-2026-12-11.md` (prima review) e `docs/reviews/v1-qualita-lancio-2026-12-11-2.md` (seconda review, **PASS**) | done: gli 8 punti del `product.md` §6 hanno un esito verificabile | Stato: DONE (referto `docs/reviews/qualita-lancio-2026-12-11.md`: esito iniziale 5 PUBBLICATI, 3 RIMANDATI — legale, LCP 3,131 s/2,616 s, misura spenta; dopo i fix del giorno il legale è chiuso e LCP/misura hanno una decisione esplicita: rinegoziazione e `RIMANDATO` per scelta)
- 14. Diario e gate finale | files: `docs/stato-e-diario.md` | done: tutti i gate verdi, diario aggiornato con i numeri misurati | Stato: DONE (Jest 258/37, Playwright 66+2, export web, expo-doctor 20/20, check-console OK; backend `make test` 293, scraper N/A con 728 di collect; conteggi allineati)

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
  File: `docs/reviews/qualita-lancio-baseline-2026-12-11.md`, `app/e2e/a11y.spec.js`,
  `app/e2e/smoke.spec.js`, `app/src/**/__tests__/`.
- **lane-docs** — passi 11, 12, 13.
  File: `docs/app/overview.md`, `docs/index.md`, `README.md`, `Makefile`,
  `docs/problemi-aperti.md`, `docs/reviews/qualita-lancio-2026-12-11.md`.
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

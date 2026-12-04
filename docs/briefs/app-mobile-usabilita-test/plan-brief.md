# Brief — usabilità mobile, icone cinema e test frontend

> Verificato su `main` (`d14f772`) il `2026-12-04`. Classe `M`, stile `full`.

## Obiettivo

Da telefono l'app deve mostrare subito il cartellone, non un hero che occupa mezzo schermo:
filtro cinema raggiungibile per intero, menu contenuti, icone riconoscibili in ogni punto in
cui compare una sala. Il comportamento resta lo stesso su web e nativo, ma da questo ciclo i
difetti di layout hanno una rete automatica: test di componente e uno smoke Playwright a
viewport telefono, in CI.

## Fatti verificati

- **26 sale, 8 con logo.** `python -c "import json; d=json.load(open('scraper/output/cinemas.json'))['cinemas']; print(len(d))"`
  → `26`; `app/src/constants/cinemas.js:22-32` elenca 8 slug con logo (7 file: `the-space`
  è riusato da due sale). Restano **18 sale senza logo**, che oggi mostrano le iniziali solo
  nella mappa e nel dettaglio.
- **Il filtro non scorre.** `app/src/screens/FilmsTab.js:279` rende `[null, ...26 slug]` (27
  righe) dentro `styles.modalContent` (`FilmsTab.js:434-439`), che non ha `maxHeight` né
  `ScrollView`. A ~50 px per riga sono ~1.350 px: su un telefono le ultime sale sono fuori
  schermo e non raggiungibili.
- **L'hero mangia la piega.** `SwipeableHero.js:22` impone `H*0.55` (max 520). A 390×844 sono
  ~464 px; con header (~114 px, `FilmsTab.js:330-345`), `DateBar` (~50 px) e tab bar (70 px,
  `App.js:51-57`) la griglia parte a ~700 px. Restano ~145 px: meno di una riga di poster
  (~169 px, calcolata da `MovieGrid.js:14-16` a 390 px di larghezza).
- **Griglia a 3 colonne anche stretta.** `MovieGrid.js:14`: `Math.max(3, ...)`, quindi a
  390 px ogni card è ~113 px e il poster ~169 px.
- **Nella lista Località non ci sono icone.** `LocationTab.js:108-122` mostra solo un pallino
  colorato (`styles.dot`) più nome e indirizzo; nessun logo né badge.
- **Mappa già pronta per le icone.** `mapHtml.js:146-166` usa il logo se presente, altrimenti
  le iniziali; i marker sono cerchi da 44 px (`mapHtml.js:20`), popup con padding 13 px
  (`mapHtml.js:101`).
- **Dettaglio già coerente.** `MovieDetailScreen.js:296-309` usa logo o badge a iniziali con
  il colore della sala.
- **Zero test frontend.** `app/package.json:5-10` ha solo `start`/`android`/`ios`/`web`; non
  esistono `__tests__` fuori da `node_modules`; il job `app` della CI esegue solo
  `npx expo export --platform web` e `npx expo-doctor` (`.github/workflows/ci.yml:74-101`).
- **La città è già nell'API.** `backend/app/schemas/cinema.py:15` espone `city`; il campione
  in `scraper/output/cinemas.json` ha `"city": "Perugia"`. Non serve toccare il backend.
- **La checklist canonica conosce le 26 sale.** `scripts/check-app-web.sh` chiede «Filtro:
  elenca 26 cinema» e «Località: 26 righe e 26 marker, nessun pin rotto».

## Decisioni chiuse

1. **Domanda: cosa significa "si vede pochissimo"?** Risposta: manca contenuto sopra la
   piega, non grandezza dei poster. Conseguenza: hero al ~40% dell'altezza (tetto 420 px
   invece di 55%/520) e header compatto; la griglia resta a 3 colonne.
2. **Domanda: quale scroll è rotto?** Risposta: il modal "Filtra per cinema". Conseguenza: la
   lista diventa scrollabile; la `DateBar` non si tocca, ma la si verifica in accettazione.
3. **Domanda: che forma ha il filtro?** Risposta: bottom sheet alto ~85%, campo di ricerca in
   cima, lista scrollabile, icona per riga. Conseguenza: sostituisce il modal attuale; con
   filtro attivo restano la chip e il comportamento «nessun orario» già esistenti.
4. **Domanda: cosa si riduce oltre al modal?** Risposta: anche i marker della mappa, da 44 a
   36 px, e il popup più compatto (padding e offset ridotti). Conseguenza: `mapHtml.js`
   cambia; il fallback senza WebGL resta.
5. **Domanda: cosa mostrano le 18 sale senza logo?** Risposta: badge con iniziali nel colore
   della sala, ovunque (filtro, lista Località, mappa, dettaglio). Conseguenza: nessun logo
   nuovo da scaricare o verificare in questo ciclo.
6. **Domanda: quanti test frontend?** Risposta: Jest + React Native Testing Library per logica
   e schermate, più uno smoke Playwright sull'export web a 390×844; entrambi in CI.
   Conseguenza: nuove devDependency e un job CI dedicato.
7. **Domanda: con quali dati girano gli E2E?** Risposta: fixture JSON committate e `fetch`
   intercettata. Conseguenza: nessun backend in CI, esito deterministico.
8. **Domanda: come si accetta?** Risposta: Playwright a 390×844 più giro desktop; nessun
   telefono fisico. Conseguenza: il limite va dichiarato nella riga di diario.
9. **Domanda: come si organizza la lista del filtro?** Risposta: ordine alfabetico, città come
   sottotitolo, ricerca su nome + città. Conseguenza: nessun raggruppamento per città;
   l'indirizzo completo resta fuori dalla riga.
10. **Domanda: c'è una soglia numerica di coverage?** Risposta: no. Conseguenza: la CI fallisce
    sui test nominati e sullo smoke, non su una percentuale; il coverage resta informativo.

## Vincoli

- Regole di `AGENTS.md`: italiano in commenti, test e documenti; nessuno scraping live; niente
  emoji; messaggi di console ASCII (`make check-console`); app in JavaScript puro.
- **Nessun cambio di contratto**: l'API resta quella di oggi (`city` è già esposta). Non si
  toccano `scraper/`, `backend/`, `data/**`, `.env*`, `NOTICE`.
- Il filtro conserva «Tutti i cinema», l'etichetta `(nessun orario)` per le sale mute nella
  data scelta e la selezione che non ricarica i dati.
- Righe del filtro e touch target non sotto i 44 px di altezza utile, anche con la lista
  compatta.
- Mappa: versione MapLibre pinnata (`mapHtml.js:12`), nessun upgrade; attribuzione e fallback
  senza WebGL invariati.
- Web e nativo condividono la stessa codebase: la mappa nativa resta su `react-native-webview`,
  il web su `<iframe>`; Playwright copre solo il web.
- Le nuove devDependency devono restare compatibili con Expo SDK 58 (`npx expo install --check`
  e `npx expo-doctor` verdi).
- La CI si modifica solo per aggiungere il gate dei test dell'app.

## Criteri di successo

1. `cd app && npm test` verde, con test che descrivono il comportamento: il filtro elenca tutte
   le sale, la ricerca trova per nome e per città, la sala senza logo mostra le iniziali, la
   griglia Home calcola le colonne attese.
2. `cd app && npx playwright test` verde a 390×844: il filtro si apre, scorre fino all'ultima
   sala, la ricerca «Terni» filtra, la selezione chiude il pannello; la Home mostra almeno una
   riga completa di griglia sopra la piega; Località mostra 26 righe con badge e marker da
   36 px.
3. `cd app && npx expo export --platform web` e `npx expo-doctor` verdi.
4. Il job `app` della CI esegue anche `npm test` e lo smoke Playwright, e fallisce se uno dei
   due fallisce.
5. `scripts/check-app-web.sh` aggiornato: la checklist parla ancora di 26 cinema, 26 righe e 26
   marker, con l'aggiunta del controllo icone.
6. Nessuna modifica visibile a `SearchTab` e a `MovieDetailScreen` oltre al riuso del badge
   cinema; il dettaglio continua a mostrare logo o iniziali.
7. `docs/app/overview.md` descrive il nuovo filtro, l'altezza dell'hero e i test; i comandi
   `npm test` / Playwright sono in `docs/development.md`; riga in coda a
   `docs/stato-e-diario.md`; `docs/index.md` invariato salvo nuovo path.
8. `git status` non contiene `.env`, `.db`, `dist/`, `node_modules/` né cambi a
   `scraper/output/`.

## Esclusioni

- **Nessun logo nuovo** per le 18 sale scoperte: si usano le iniziali. Procurare i marchi è un
  ciclo separato, con verifica di rete e diritti.
- **Nessun raggruppamento per città** e nessun ordinamento per numero di film: l'alfabetico con
  ricerca copre le 26 sale.
- **Nessuna soglia di coverage** numerica in questo ciclo.
- **Nessuna verifica su telefono fisico**: non disponibile; lo smoke Playwright a 390×844 è il
  sostituto dichiarato.
- **Nessuna modifica a backend, scraper, dati o API**; nessun cinema nuovo.
- **Nessun restyling** di Cerca e dettaglio oltre al badge; nessun cambio alla tab bar, allo
  splash o al comportamento di swipe dell'hero.
- **Nessun upgrade di dipendenze** non richiesto dai test (Expo, React Native, MapLibre
  restano).

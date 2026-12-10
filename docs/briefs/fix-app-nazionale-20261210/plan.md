# Piano — Fix P0/P1 della review app nazionale

## How to resume

- Primo comando: `git status --porcelain`; i file modificati sono il lavoro in corso.
- Gate dalla cartella `app`: `npm test -- --ci`, `npx expo export --platform web`,
  `npx expo-doctor@latest`, `npx playwright test` (se manca Chromium:
  `npx playwright install chromium`).
- Baseline: 147 test Jest in 18 suite, 38 smoke Playwright (37 eseguiti + 1 skip). I conteggi
  in `docs/` si aggiornano al valore reale dopo il gate.
- Ripresa: `grep '| Stato: TODO' docs/briefs/fix-app-nazionale-20261210/plan.md` e si parte dal
  primo TODO la cui condizione è vera; `N/A` non si esegue.
- Blocco 0 = questo piano e il brief committati. Nessun figlio parte prima di quel commit.
- Prima di scrivere: skill `ponytail`, livello `full`; il minimo che chiude i tre finding.
- Trappole: `MovieDetailScreen` non ha test oggi; il nuovo test mocka `getFilmById` e `useCity`.
  Il test legale attuale vieta le parole della fix: si sostituisce, non si aggiunge.
- Primo blocco: commit di contratto+piano, poi onda 1 (L1, L2, C, M).

## Testo privacy richiesto

Tre paragrafi nella sezione `dati` (dopo i log tecnici, prima dei dati di programmazione):

1. `Posizione: al primo avvio, se non hai ancora scelto una città, l'app chiede l'accesso alla
   posizione per proporti la città più vicina; lo stesso avviene quando tocchi «Usa la mia
   posizione». Se l'accesso è concesso, l'app legge le coordinate del dispositivo. Le coordinate
   servono soltanto a scegliere la città più vicina tra quelle del catalogo, restano sul
   dispositivo e non vengono salvate né inviate al server. Se neghi il permesso, scegli la città
   a mano e il servizio funziona allo stesso modo.`
2. `Città e preferiti: la città o la regione che scegli e i cinema che aggiungi ai preferiti
   restano nella memoria locale del dispositivo (lo storage dell'app; sul web è il localStorage
   del browser). I preferiti non vengono inviati a CinePosto né condivisi con terzi; si
   cancellano eliminando i dati dell'app o del sito.`
3. `All'API viene inviato soltanto il nome della città o della regione scelta, come filtro della
   programmazione: nessuna coordinata e nessun identificativo del dispositivo.`

La data in vigore diventa il 10 dicembre 2026 e la versione la 1.1; la copia
`docs/legal/privacy-policy.md` riporta gli stessi paragrafi.

## Passi

- 1. Committare brief e piano (blocco 0) | files: docs/briefs/fix-app-nazionale-20261210/plan-brief.md,docs/briefs/fix-app-nazionale-20261210/plan.md | done: `git log -1 --name-only` mostra i due file e `git status --porcelain` è vuoto | Stato: DONE
- 2. Onda 1, lane legal P0: L1 aggiorna `legal.js` (tre paragrafi, `PRIVACY_VERSION` 1.1, `LEGAL_LAST_UPDATED` 2026-12-10) e `legal.test.js` (sostituisce il divieto con le asserzioni positive, copia d'archivio compresa); L2 allinea `privacy-policy.md` e `note-legali.md`; il padre aggiorna la sola intestazione di `termini.md`; commit unico | files: app/src/constants/legal.js,app/src/constants/__tests__/legal.test.js,app/src/screens/__tests__/LegalScreen.test.js,docs/legal/privacy-policy.md,docs/legal/note-legali.md,docs/legal/termini.md,docs/legal/README.md | done: `cd app; npx jest src/constants/__tests__/legal.test.js --ci` verde; togliendo un paragrafo il test diventa rosso; `git diff --stat` corrisponde ai file dichiarati | Stato: DONE
- 3. Onda 1, lane CityContext P1: contatore delle scelte manuali in `CityContext.js`; test di regressione con permesso sospeso, `chooseCity('Terni')` e coordinate di Perugia; commit | files: app/src/context/CityContext.js,app/src/context/__tests__/CityContext.test.js | done: `npx jest src/context/__tests__/CityContext.test.js --ci` verde; senza la fix il test nuovo è rosso | Stato: DONE
- 4. Onda 1, lane MovieDetail P1: riga «Orari a <scopeLabel>» sotto «Orari per data» con `testID` e nuovo test che mocka `getFilmById` e `useCity`; commit | files: app/src/screens/MovieDetailScreen.js,app/src/screens/__tests__/MovieDetailScreen.test.js | done: `npx jest src/screens/__tests__/MovieDetailScreen.test.js --ci` verde; con scope Perugia si legge la città e non la sala di Terni | Stato: DONE
- 5. Gate completo e conteggi reali: `npm test -- --ci`, `npx expo export --platform web`, `npx expo-doctor@latest`, `npx playwright test` | files: nessuno | done: quattro comandi verdi; annotare test/suite/smoke | Stato: DONE
- 6. Documentazione: aggiornare `overview.md` (chip nel dettaglio, scelta manuale che vince, privacy 1.1, conteggi, intestazione di verifica) e aggiungere la riga di diario; commit docs | files: docs/app/overview.md,docs/stato-e-diario.md | done: i conteggi coincidono con il gate e il diario cita i tre finding chiusi | Stato: DONE
- 7. Review a contesto fresco: un `reviewer` (correttezza e sicurezza) e un `reviewer-contract` (coerenza col brief) sul diff del ciclo; i P0/P1 nuovi si correggono con un worker e si rifà il gate, i P2 si annotano | files: docs/briefs/fix-app-nazionale-20261210/plan.md | done: nessun P0/P1 aperto; stato del piano aggiornato nello stesso commit | Stato: DONE
- 8. Push del branch di lavoro su `origin` (mai `--force`, mai sul branch di default) | files: nessuno | done: `git status -sb` mostra il branch allineato al remoto | Stato: DONE

## Lanes

- **L1** (onda 1): `app/src/constants/legal.js`, `app/src/constants/__tests__/legal.test.js`, `app/src/screens/__tests__/LegalScreen.test.js`.
- **L2** (onda 1): `docs/legal/privacy-policy.md`, `docs/legal/note-legali.md`.
- **C** (onda 1): `app/src/context/CityContext.js`, `app/src/context/__tests__/CityContext.test.js`.
- **M** (onda 1): `app/src/screens/MovieDetailScreen.js`, `app/src/screens/__tests__/MovieDetailScreen.test.js` (nuovo).
- **Padre/integrazione** (dopo l'onda 1): `docs/legal/termini.md` (solo intestazione), `docs/legal/README.md` (tabella), `docs/app/overview.md`, `docs/stato-e-diario.md`.
- File `shared`: nessuno; L1 e L2 sono accoppiate dal test legale, quindi si committano insieme.

# Piano - App per il nazionale

> Verificato su main (`d82b111`) il `2026-12-08`. Classe L, stile full.
> Contratto e decisioni: [plan-brief.md](plan-brief.md). Origine: richiesta utente del `2026-12-08`.

## How to resume

1. **Entry point**: `/exec docs/briefs/v1-app-nazionale/plan.md auto`. `App.js` e `package.json`
   hanno un solo proprietario (lane-contesto); le altre lane chiedono, non scrivono.
2. **Stato**: `grep '| Stato: TODO' docs/briefs/v1-app-nazionale/plan.md`.
3. **Gate**: `cd app; npm test` → `npx expo export --platform web` → `npx playwright test` →
   `npx expo-doctor`. Il backend serve per provare a mano: `make up` e `make seed` (o l'API di
   produzione in sola lettura).
4. **Trappole**: `expo-location` su web richiede HTTPS o `localhost`; in Playwright la
   geolocalizzazione va concessa con `context.grantPermissions(['geolocation'])` altrimenti il
   test misura il ramo sbagliato. `npm install` di nuovi pacchetti Expo va fatto con
   `npx expo install`, non con `npm install`, per avere la versione allineata all'SDK 58.
5. **Limiti**: nessun telefono fisico in CI. Se non c'è un dispositivo, il `.ics` si verifica
   con un test di contenuto e lo si dichiara come non provato su hardware.
6. **Primo blocco**: passo 1.

## Regole di blocco

Un bug reale ferma il ciclo. Un passo si chiude `DONE` solo con gate verde e nessun P0/P1 aperto;
un bug trovato durante il lavoro si corregge **prima** di passare al passo successivo, con un test
di regressione che senza il fix fallisce. Ogni componente nuovo o modificato ha il suo test
automatico: senza test il passo è rosso. Regole complete e tabella per area: `AGENTS.md`
§Regola di blocco e §Test obbligatorio per componente.

## Passi

- 0. Committare brief e piano | files: `docs/briefs/v1-app-nazionale/plan-brief.md`, `docs/briefs/v1-app-nazionale/plan.md` | done: `git log -1 --name-only` elenca i due file | Stato: DONE
- 1. Installare `expo-location`, `expo-file-system`, `expo-sharing` e dichiarare la stringa di permesso in `app.json` | files: `app/package.json`, `app/package-lock.json`, `app/app.json` | done: `npx expo-doctor` verde e `grep -c "expo-location\|expo-sharing" app/package.json` = 2 | Stato: DONE
- 2. Creare `CityContext`: città corrente, caricamento da `AsyncStorage` (`@cineposto_city`), setter, stato "non scelta" | files: `app/src/context/CityContext.js` (nuovo), `app/App.js` | done: un test monta il provider, setta la città, la rilegge da storage | Stato: DONE
- 3. Creare `CityPickerSheet` sul modello di `CinemaFilterSheet`: elenco città raggruppate per regione, ricerca senza accenti, riga "Tutta la regione", riga "Usa la mia posizione" | files: `app/src/components/CityPickerSheet.js` (nuovo), `app/src/utils/search.js` | done: test con tre città e una ricerca "perug" trova Perugia | Stato: DONE
- 4. Home: la chip della città apre il picker, la query usa `city` e la griglia non chiede più il dataset nazionale | files: `app/src/screens/FilmsTab.js`, `app/src/api/api.js` | done: con città impostata la richiesta contiene `city=` e il test verifica il parametro | Stato: DONE
- 4b. Paginare la lista cinema come gli spettacoli: la release esce con 300+ sale, il default del backend è 200, e Home e mappa perdono cinema in silenzio | files: `app/src/api/api.js`, `app/src/api/__tests__/api.test.js` | done: 2 pagine finte (250 + 150, totale 400) → 400 cinema, la seconda richiesta porta `offset=250`; header assente → prima pagina | Stato: DONE
- 5. Calcolo della città più vicina sul dispositivo, con `expo-location`, fallback su ultima città e su picker | files: `app/src/utils/nearestCity.js` (nuovo), `app/src/context/CityContext.js`, `app/app.json` | done: test con coordinate di Perugia e Terni sceglie Perugia; negato il permesso, non lancia errori | Stato: DONE
- 6. Preferiti cinema: storage dedicato `@cineposto_favorite_cinemas`, stella nella riga della mappa e filtro "solo preferiti" | files: `app/src/api/api.js`, `app/src/screens/LocationTab.js`, `app/src/components/CinemaBadge.js` | done: aggiunta e rimozione persistono; il filtro mostra solo i preferiti | Stato: DONE
- 7. Condivisione di un film: `Share.share()` con titolo, sala e link web | files: `app/src/utils/share.js` (nuovo), `app/src/screens/MovieDetailScreen.js` | done: test verifica che il testo contenga titolo e URL assoluto | Stato: TODO
- 8. "Aggiungi al calendario": costruzione del `.ics` (evento per il primo spettacolo scelto) e apertura del foglio di condivisione | files: `app/src/utils/ics.js` (nuovo), `app/src/screens/MovieDetailScreen.js` | done: il `.ics` generato contiene `BEGIN:VCALENDAR`, `DTSTART` e `SUMMARY` con il titolo | Stato: TODO
- 9. Deep linking: `linking` su `NavigationContainer` per `/film/:id`, `/cinema/:slug`, `/oggi/:date` | files: `app/App.js` | done: l'URL `/film/42` apre il dettaglio del film 42 su web | Stato: TODO
- 10. Mappa: clustering dei marker, inquadratura sulla città scelta, filtro per regione | files: `app/src/components/mapHtml.js`, `app/src/components/CinemaMap.js`, `app/src/screens/LocationTab.js` | done: test del generato verifica `cluster: true` e il centro sulla città; Playwright non deve superare i 45 s | Stato: TODO
- 11. Test: Jest per contesto, picker, preferiti, condivisione, `.ics`, link; Playwright per il flusso città → dettaglio → condivisione | files: `app/src/context/__tests__/CityContext.test.js`, `app/src/utils/__tests__/*.test.js`, `app/e2e/smoke.spec.js` | done: `npm test` verde con almeno 12 test nuovi e `playwright test` verde | Stato: TODO
- 12. Documentare schermate, contesto città, preferiti e calendario in `docs/app/overview.md`; diario e gate finale | files: `docs/app/overview.md`, `docs/stato-e-diario.md` | done: `docs/app/overview.md` descrive le tre funzioni e il flusso di scelta città | Stato: TODO

## Criteri di giudizio

- **Città non scelta**: la home mostra un invito esplicito a sceglierla, non un elenco nazionale
  silenzioso. È `fatto` solo se c'è lo stato vuoto.
- **Permesso negato**: `fatto` = l'app resta usabile e non ripropone il permesso a ogni apertura.
- **Link**: un link condiviso senza id valido porta a un messaggio, non a una schermata bianca.
- **`.ics`**: se non si può provare su un telefono, il passo si chiude `fatto` con nota
  "verificato solo per contenuto"; non si dichiara provato su hardware.

## Lanes

- **lane-contesto** — passi 1, 2, 3, 4, 4b, 5, 9.
  File: `app/package.json`, `app/package-lock.json`, `app/app.json`, `app/App.js`,
  `app/src/context/CityContext.js`, `app/src/components/CityPickerSheet.js`,
  `app/src/screens/FilmsTab.js`, `app/src/utils/nearestCity.js`, `app/src/api/api.js`,
  `app/src/utils/search.js`.
- **lane-azioni** — passi 6, 7, 8.
  File: `app/src/screens/MovieDetailScreen.js`, `app/src/screens/LocationTab.js`,
  `app/src/components/CinemaBadge.js`, `app/src/utils/share.js`, `app/src/utils/ics.js`.
- **lane-mappa** — passo 10.
  File: `app/src/components/mapHtml.js`, `app/src/components/CinemaMap.js`,
  `app/src/screens/LocationTab.js`.
- **lane-test** — passo 11.
  File: `app/src/context/__tests__/`, `app/src/utils/__tests__/`, `app/e2e/smoke.spec.js`.
- **shared** — `app/src/screens/LocationTab.js` è conteso da lane-azioni (passo 6) e lane-mappa
  (passo 10): proprietario **lane-mappa**, che applica anche la stella chiesta da lane-azioni.
  `app/src/api/api.js` proprietario lane-contesto. `app/App.js` proprietario lane-contesto.
  Nessuno tocca `app/src/screens/__tests__/` di altri cicli.

## Prompt equivalente

```text
Esegui docs/briefs/v1-app-nazionale/plan.md. Leggi il brief: le decisioni sono chiuse.
Nuove dipendenze solo con `npx expo install`, solo pacchetti Expo gratuiti elencati nel brief.
La posizione si calcola sul dispositivo: nessuna coordinata deve finire in una richiesta HTTP
(verificalo con un test sul client API).
`LocationTab.js` ha un solo proprietario: lane-mappa. Le altre lane non lo scrivono.
Gate: cd app && npm test, npx expo export --platform web, npx playwright test, npx expo-doctor.
Non committare app/dist, app/test-results, .expo, node_modules.
Aggiorna docs/app/overview.md e docs/stato-e-diario.md, committa a blocchi atomici.
```

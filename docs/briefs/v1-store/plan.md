# Piano - Pubblicazione sugli store

> Verificato su main (`d82b111`) il `2026-12-08`. Classe M, stile full.
> Contratto e decisioni: [plan-brief.md](plan-brief.md). Origine: richiesta utente del `2026-12-08`.

## How to resume

1. **Entry point**: `/exec docs/briefs/v1-store/plan.md single`, **solo se** la condizione di
   sblocco del brief è vera (150 € disponibili e 1.000 aperture mensili). Altrimenti il ciclo
   resta fermo: nessun passo va eseguito "in anticipo".
2. **Stato**: `grep '| Stato: TODO' docs/briefs/v1-store/plan.md`.
3. **Gate**: `npx expo-doctor`, `cd app; npm test`, `npx expo export --platform web`.
   `eas build` è un gate manuale e costoso: si lancia una volta sola.
4. **Trappole**: `eas` richiede un account Expo e un login interattivo; Apple richiede un account
   pagato e il contratto firmato. Nessuna di queste operazioni si può fare in CI.
5. **Limiti**: tutto ciò che richiede un pagamento o un account è un passo dell'utente, non
   dell'esecutore. Il piano lo marca esplicitamente.
6. **Primo blocco**: passo 1, solo dopo lo sblocco.

## Regole di blocco

Un bug reale ferma il ciclo. Un passo si chiude `DONE` solo con gate verde e nessun P0/P1 aperto;
un bug trovato durante il lavoro si corregge **prima** di passare al passo successivo, con un test
di regressione che senza il fix fallisce. Ogni componente nuovo o modificato ha il suo test
automatico: senza test il passo è rosso. Regole complete e tabella per area: `AGENTS.md`
§Regola di blocco e §Test obbligatorio per componente.

## Passi

- 0. Committare brief e piano | files: `docs/briefs/v1-store/plan-brief.md`, `docs/briefs/v1-store/plan.md` | done: `git log -1 --name-only` elenca i due file | Stato: DONE
- 1. Verificare la condizione di sblocco e scriverla nel diario | files: `docs/stato-e-diario.md` | done: la riga dichiara importo disponibile e aperture mensili, oppure il ciclo non parte | Stato: TODO
- 2. `app.json`: bundle identifier iOS, package Android, `version`, `buildNumber`, `versionCode`, nomi e colori | files: `app/app.json` | done: `npx expo-doctor` verde e i campi presenti | Stato: TODO
- 3. Icone complete: 1024 iOS, adaptive icon Android (foreground, background, monochrome), splash | files: `app/assets/`, `app/app.json` | done: le dimensioni dichiarate corrispondono ai file | Stato: TODO
- 4. `eas.json` con profili development, preview, production | files: `eas.json` (nuovo), `app/app.json` | done: `npx eas config` risolve i tre profili | Stato: TODO
- 5. Privacy manifest iOS e dichiarazione dati Android, coerenti con la privacy policy | files: `app/app.json`, `docs/store/dichiarazioni.md` (nuovo) | done: nessun dato dichiarato raccolto, posizione indicata come opzionale e usata sul dispositivo | Stato: TODO
- 6. Screenshot (almeno 4 per formato) e testi della scheda in italiano, con la frase "nessun
  account, nessuna pubblicità" | files: `docs/store/scheda.md` (nuovo), `docs/store/screenshot/` | done: i file esistono nelle dimensioni richieste e i testi non superano i limiti dei due store | Stato: TODO
- 7. Build di produzione | files: nessun file di codice | done: `eas build --profile production --platform all` produce due artefatti installabili | Stato: TODO
- 8. Invio alla revisione con note che spiegano mappa, preferiti e calendario | files: nessun file di codice | done: la submission è inviata e lo stato è tracciato nel diario | Stato: TODO
- 9. Diario e chiusura | files: `docs/stato-e-diario.md` | done: esito della revisione scritto, con data | Stato: TODO

## Criteri di giudizio

- **Sblocco**: senza i 150 € e le 1.000 aperture, il ciclo non si apre. Non ci sono eccezioni.
- **Dichiarazioni**: se una funzione nuova raccoglie dati, il ciclo si ferma e si torna a
  `product.md`: le dichiarazioni degli store non si aggiustano a posteriori.
- **Rifiuto**: un rifiuto si legge, si cita nel diario e si corregge; non si rispedisce identico.

## Lanes

Nessuna lane: passi in sequenza, molti dei quali manuali e interattivi. Tutto `single`.

## Prompt equivalente

```text
Esegui docs/briefs/v1-store/plan.md in modalità single, SOLO se la condizione di sblocco
del brief è vera (150 € disponibili e 1.000 aperture mensili). Se non lo è, fermati subito
e dillo: non creare account, non pagare nulla, non preparare build "per essere pronti".
Tutto ciò che richiede un pagamento o un login interattivo (Apple, Google, Expo) è un passo
dell'utente: non simulare di averlo fatto.
Non dichiarare dati raccolti che non esistono e non nascondere la posizione facoltativa.
Gate: npx expo-doctor, cd app && npm test, expo export.
Aggiorna docs/stato-e-diario.md con l'esito reale, anche quando è un rifiuto.
```

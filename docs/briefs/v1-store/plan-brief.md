# Brief - Pubblicazione sugli store

> Deciso il `2026-12-08`. Verificato su `main` (`d82b111`).
> Contratto di prodotto: [../../product.md](../../product.md). Decisione P3.

## Stato: parcheggiato

Questo ciclo **non fa parte della release v1.0** e non si esegue finché non è vera la condizione
di sblocco:

> esistono almeno **150 €** disponibili per la pubblicazione (99 $/anno Apple, 25 $ una volta
> Google) e il web ha almeno **1.000 aperture mensili** misurate.

Fino ad allora resta `TODO` con la condizione scritta. Non si paga nulla in anticipo, non si
creano account a pagamento "per essere pronti".

## Perché esiste

L'app è già iOS e Android dalla stessa codebase, ma non è **pubblicabile**: `app.json` non ha
bundle identifier né package Android, mancano le icone adattive complete, la versione non è
gestita, non esistono screenshot né una scheda, e manca la dichiarazione dei dati richiesta da
Apple e Google.

## Criteri di accettazione

1. `npx expo-doctor` verde e `eas build --profile production --platform all` produce due build
   installabili.
2. `app.json` ha `ios.bundleIdentifier`, `android.package`, `version`, `ios.buildNumber`,
   `android.versionCode`, icone e splash completi.
3. Esistono almeno 4 screenshot per dimensione richiesta e una scheda in italiano.
4. Apple: privacy manifest compilato, motivo della posizione, nessun dato raccolto dichiarato.
5. Google: data safety form coerente con la privacy policy, nessun dato raccolto, posizione
   opzionale.
6. La privacy policy è raggiungibile da un URL pubblico e linkata dalla scheda.
7. Nessuna funzione che richieda un account, nessun acquisto in-app.

## Rischi

| Rischio | Mitigazione |
|---|---|
| Rifiuto per "app che mostra solo contenuti web" | l'app è nativa, ha mappa, preferiti e calendario: si argomenta nella nota di revisione |
| Rifiuto per posizione senza motivazione | stringa esplicita e uso facoltativo, dichiarato |
| Costi ricorrenti non previsti | il piano dice il costo annuo e la condizione di sblocco |
| Review lunga che blocca altre attività | il ciclo è isolato: nessuna dipendenza dalla release web |

## Dipendenze

- Dipende da `v1-qualita-lancio` (design, accessibilità, prestazioni) e da `v1-legal-prodotto`
  (privacy policy pubblica).
- Non sblocca nulla.

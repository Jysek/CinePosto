# Brief - App per il nazionale

> Deciso il `2026-12-08`. Verificato su `main` (`d82b111`).
> Contratto di prodotto: [../../product.md](../../product.md). Decisioni P8, P9, P10.

## Perché esiste questo ciclo

L'app di oggi è costruita su un'assunzione che non vale più: **tutto l'Umbria in una griglia**.
Apre su `getShowings()` senza filtri, mostra la mappa delle 26 sale, e non ha un'idea di "città".
Con 400 sale su tutta Italia quella home diventa una lista interminabile e il dettaglio film
mostra orari di sale a 800 km.

Serve un contesto di città esplicito, il calcolo della città più vicina **sul dispositivo**, e le
tre funzioni utente decise: preferiti cinema, condivisione, calendario.

## Decisioni chiuse

| # | Decisione | Fonte |
|---|---|---|
| A1 | All'apertura: ultima città scelta, altrimenti posizione, altrimenti scelta manuale | decisione P10 |
| A2 | La posizione è calcolata sul telefono; al server va solo lo slug della città | decisione P9 |
| A3 | Preferiti: **cinema** (non film), salvati in `AsyncStorage`, nessun account | decisione P8 |
| A4 | Condivisione di un film con link web apribile | `product.md` §3 |
| A5 | "Aggiungi al calendario" produce un file `.ics` reale, non un link a un servizio | `product.md` §3 |
| A6 | Niente notifiche push, niente login, niente sincronizzazione | `product.md` §3 |
| A7 | La città è un contesto, non un filtro nascosto: si vede sempre quale città stai guardando | questo brief |

## Perimetro

Dentro: `app/App.js`, `app/app.json`, `app/package.json`, `app/src/context/` (nuovo),
`app/src/components/`, `app/src/screens/`, `app/src/api/api.js`, `app/src/utils/`,
`app/e2e/`, `app/src/**/__tests__/`, `docs/app/overview.md`.

Fuori: backend (contratto già pronto da `v1-backend-nazionale`), scraper, contenuti legali
(già fatti), SEO web (ciclo successivo).

## Dipendenze nuove ammesse

Solo pacchetti Expo gratuiti e mantenuti: `expo-location` per la posizione,
`expo-file-system` e `expo-sharing` per il file `.ics`. Nessuna libreria di stato: un Context
React basta. Ogni aggiunta passa `npx expo-doctor`.

## Criteri di accettazione

1. Al primo avvio l'app chiede la città (o la propone dalla posizione) e non mostra mai film di
   un'altra città senza dirlo.
2. La città scelta sopravvive alla chiusura dell'app.
3. Se l'utente nega la posizione, l'app funziona identica con la scelta manuale e non insiste.
4. I preferiti cinema si aggiungono e si tolgono, restano dopo il riavvio, e filtrano la mappa.
5. La condivisione produce un link che, aperto sul web, mostra quel film.
6. "Aggiungi al calendario" apre il foglio di condivisione con un `.ics` valido che il
   calendario di sistema importa.
7. `cd app; npm test`, export web e smoke Playwright verdi; `expo-doctor` verde.
8. Nessuna nuova richiesta a terze parti non dichiarate nella privacy policy.

## Rischi

| Rischio | Mitigazione |
|---|---|
| Il permesso posizione su iOS richiede una stringa motivata e viene respinto se generica | testo esplicito: "per mostrarti i cinema della città in cui sei" |
| Calcolare il più vicino su 400 sale a ogni avvio | si calcola una volta, si salva la città; il calcolo è O(n) su coordinate già scaricate |
| `AsyncStorage` su web è `localStorage`: va dichiarato | già dichiarato in privacy policy (preferiti locali) |
| Il file `.ics` non si apre su tutti i dispositivi | test manuale su web e, se possibile, su un telefono; in assenza di telefono lo si dichiara |
| La mappa con 400 marker diventa lenta | clustering nativo di MapLibre, mai 400 DOM node |

## Dipendenze

- Dipende da `v1-backend-nazionale` (filtri `city` e `region`).
- Sblocca `v1-web-distribuzione` (link condivisibili e URL) e `v1-qualita-lancio`.

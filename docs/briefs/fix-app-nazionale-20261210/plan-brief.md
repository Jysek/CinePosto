# Brief — Fix P0/P1 della review app nazionale

> Ciclo `fix-app-nazionale-20261210`, base `feat/app-nazionale` @ `85823c7` (2026-12-10).
> Fonte: `docs/reviews/v1-app-nazionale-2026-12-10.md`.
> Contratto di prodotto: `docs/briefs/v1-app-nazionale/plan-brief.md` (A1-A7).

## Obiettivo

Chiudere i tre finding P0/P1 della review:

1. **P0 privacy**: dichiarare la posizione letta sul dispositivo e non inviata, la città e i
   preferiti in memoria locale, il nome di città/regione inviato all'API; allineare la copia
   `docs/legal/` e riscrivere il test che oggi vieta quelle voci.
2. **P1 CityContext**: una scelta manuale fatta mentre la posizione è in corso non viene
   sovrascritta dal risultato della posizione.
3. **P1 MovieDetail**: il dettaglio mostra sempre la città o la regione del contesto accanto
   agli orari.

## Vincoli

- Solo P0/P1: i P2 della review restano fuori, senza eccezioni.
- Nessuna dipendenza nuova, nessun cambio di contratto API/JSON, backend e scraper intatti.
- Privacy 1.1 e data 2026-12-10; le tre copie `docs/legal/` dichiarano la stessa data
  (versione 1.1 per privacy e note, 1.0 per i termini).
- Test che descrivono il comportamento e diventano rossi se la fix sparisce.
- `docs/app/overview.md` e `docs/stato-e-diario.md` aggiornati nello stesso ciclo.

## Decisioni chiuse

| # | Domanda | Risposta |
|---|---|---|
| D1 | La privacy cambia versione e data? | `PRIVACY_VERSION` 1.1, `LEGAL_LAST_UPDATED` 2026-12-10; le tre copie si allineano. |
| D2 | Come vince la scelta manuale sulla posizione in corso? | Contatore delle scelte manuali: `chooseCity`/`chooseRegion` lo incrementano, `locate` cattura il valore prima dell'attesa e salva solo se non è cambiato. Una `locate()` esplicita successiva funziona. |
| D3 | Dove si vede la città nel dettaglio? | Riga «Orari a <città/regione>» sotto il titolo «Orari per data», presente anche se la data non ha spettacoli. |
| D4 | Come si riscrive il test legale? | Sostituisce il divieto con asserzioni positive su posizione/coordinate, preferiti/memoria locale/localStorage, città/regione inviata all'API; le stesse asserzioni valgono per la copia d'archivio. |

## Criteri di successo

- **P0**: `legal.js` e `docs/legal/privacy-policy.md` contengono le voci; un test rosso se una
  sparisce; versione e data allineate nelle tre copie.
- **P1 CityContext**: permesso sospeso -> `chooseCity('Terni')` -> permesso risolto con
  coordinate di Perugia -> scope e storage restano Terni.
- **P1 MovieDetail**: con scope Perugia si legge «Orari a Perugia» e non compaiono sale di Terni.
- **Gate**: `npm test`, `expo export --platform web`, `expo-doctor`, Playwright verdi; docs
  allineate.

## Fuori perimetro

- Tutti i P2 della review (ics, mapHtml, LocationTab, FilmsTab, CityPickerSheet, e2e, test
  mancanti, piano storico).
- Backend, scraper, deploy, dipendenze, `.env`.

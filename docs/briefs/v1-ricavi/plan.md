# Piano - Sostegno e ricavi

> Verificato su main (`d82b111`) il `2026-12-08`. Classe M, stile full.
> Contratto e decisioni: [plan-brief.md](plan-brief.md). Origine: richiesta utente del `2026-12-08`.

## How to resume

1. **Entry point**: `/exec docs/briefs/v1-ricavi/plan.md single`. Il ciclo tocca un modello nuovo
   e un router nuovo: nessun vantaggio a parallelizzare.
2. **Stato**: `grep '| Stato: TODO' docs/briefs/v1-ricavi/plan.md`.
3. **Gate**: `make lint`, `make test`, `cd app; npm test`, `npx expo export --platform web`,
   `npx playwright test`, `npx expo-doctor`. `make test-scraper` è `N/A`.
4. **Trappole**: il contatore è una tabella nuova, quindi serve la migrazione idempotente in
   `backend/app/maintenance/` e il richiamo nel seed, come per `removed_at`.
5. **Limiti**: nessun account di affiliazione è necessario per chiudere il codice. Se non esiste
   un programma, il link resta diretto e il documento lo dichiara. Il canale di donazione lo
   sceglie l'utente: il codice lo legge da una costante.
6. **Primo blocco**: passo 1.

## Regole di blocco

Un bug reale ferma il ciclo. Un passo si chiude `DONE` solo con gate verde e nessun P0/P1 aperto;
un bug trovato durante il lavoro si corregge **prima** di passare al passo successivo, con un test
di regressione che senza il fix fallisce. Ogni componente nuovo o modificato ha il suo test
automatico: senza test il passo è rosso. Regole complete e tabella per area: `AGENTS.md`
§Regola di blocco e §Test obbligatorio per componente.

## Passi

- 0. Committare brief e piano | files: `docs/briefs/v1-ricavi/plan-brief.md`, `docs/briefs/v1-ricavi/plan.md` | done: `git log -1 --name-only` elenca i due file | Stato: DONE
- 1. Censimento dei link di acquisto: per ogni circuito, se il `buy_url` esiste e se esiste un programma di affiliazione | files: `docs/ricavi.md` (nuovo) | done: il documento ha una riga per circuito con "link ufficiale sì/no" e "affiliazione sì/no/con da chiedere" | Stato: TODO
- 2. Modello `buy_clicks`: sala, data, conteggio; nessun identificatore | files: `backend/app/models/click.py`, `backend/app/maintenance/migrate_buy_clicks.py`, `backend/app/models/__init__.py` | done: la tabella esiste dopo un avvio e dopo un seed, e non ha colonne riconducibili a una persona | Stato: TODO
- 3. Router `GET /api/v1/out/buy`: allowlist dagli host dei `buy_url` presenti nel DB, `302` e incremento, `403` fuori allowlist | files: `backend/app/routers/outbound.py`, `backend/app/services/outbound_service.py`, `backend/tests/test_outbound.py` | done: test con host ammesso e non ammesso; il conteggio cresce di uno | Stato: TODO
- 4. Endpoint admin del conteggio, protetto dallo stesso token degli altri | files: `backend/app/routers/admin.py`, `backend/tests/test_routers.py` | done: senza token `403`, con token restituisce i totali per sala e giorno | Stato: TODO
- 5. App: i bottoni "Acquista" passano dal redirect e mostrano la dicitura di affiliazione dove serve | files: `app/src/screens/MovieDetailScreen.js`, `app/src/constants/legal.js` | done: il link generato contiene `/out/buy?u=` e la dicitura compare accanto | Stato: TODO
- 6. Schermata "Sostieni il progetto": costi reali, cosa finanzia, come contribuire, nessuna pressione | files: `app/src/screens/SupportScreen.js` (nuovo), `app/App.js`, `app/src/components/AppFooter.js` | done: raggiungibile in due tap dal footer, con test Jest | Stato: TODO
- 7. Dichiarazione di affiliazione e donazioni nella privacy policy e nei termini, con versione aggiornata | files: `app/src/constants/legal.js`, `docs/legal/privacy-policy.md`, `docs/legal/termini.md` | done: le due copie hanno la stessa versione e nominano affiliazione e donazioni | Stato: TODO
- 8. Documento di trasparenza: costi mensili reali (hosting, dominio quando ci sarà), ricavo
  realistico, soglia oltre la quale serve un consulente fiscale | files: `docs/ricavi.md` | done: i costi coincidono con quelli di `docs/deploy.md` | Stato: TODO
- 9. Test app e smoke: il bottone di acquisto passa dal redirect, la schermata sostegno si apre | files: `app/e2e/smoke.spec.js`, `app/src/screens/__tests__/SupportScreen.test.js` | done: `npm test` e `playwright test` verdi | Stato: TODO
- 10. Diario e gate finale | files: `docs/stato-e-diario.md` | done: tutti i gate verdi, diario aggiornato | Stato: TODO

## Criteri di giudizio

- **Affiliazione**: `fatto` solo se il programma esiste e la dicitura è visibile. "Forse c'è"
  equivale a no: il link resta diretto.
- **Conteggio**: `fatto` se non contiene nessun identificatore. Un contatore che salva l'IP è un
  tracker e va cancellato, non giustificato.
- **Donazioni**: `fatto` quando il canale è scelto dall'utente e documentato; il codice non
  sceglie un fornitore.
- **Costi**: `fatto` quando i numeri sono quelli veri del deploy, non stime.

## Lanes

Nessuna lane: modello, router, schermata e documenti si toccano in sequenza. Tutto `single`.
`shared`: `app/src/constants/legal.js` (passi 5 e 7) e `docs/ricavi.md` (passi 1 e 8), scritti
dallo stesso esecutore in momenti diversi.

## Prompt equivalente

```text
Esegui docs/briefs/v1-ricavi/plan.md in modalità single. Leggi il brief: le decisioni sono chiuse.
Regola dura: il conteggio dei click non salva IP, user agent, cookie o identificatori.
Il redirect ha un allowlist: nessun open redirect.
Non scegliere un programma di affiliazione o un canale di donazione al posto dell'utente:
se non ci sono, il link resta diretto e il documento lo dice.
La dicitura di affiliazione deve essere visibile accanto al link, non solo nella policy.
Gate: make lint, make test, cd app && npm test, expo export, playwright, expo-doctor.
Aggiorna docs/stato-e-diario.md e committa a blocchi atomici.
```

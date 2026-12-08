# Brief - Sostegno e ricavi

> Deciso il `2026-12-08`. Verificato su `main` (`d82b111`).
> Contratto di prodotto: [../../product.md](../../product.md). §4.

## Perché esiste questo ciclo

Il progetto deve costare zero finché non guadagna, e guadagnare senza vendere le persone. Questo
ciclo apre i due canali decisi (affiliazione ai botteghini, donazioni) nel modo più piccolo
possibile: un redirect contato, una pagina di sostegno, una dichiarazione onesta.

Non è un ciclo di crescita. È il ciclo che rende il progetto **sostenibile** senza cambiare
l'esperienza di chi lo usa.

## Decisioni chiuse

| # | Decisione | Fonte |
|---|---|---|
| M1 | Nessuna pubblicità, nessun tracker, nessuna vendita di dati | decisione P2 |
| M2 | Affiliazione solo dove esiste un programma reale; altrimenti link semplice | decisione P2 |
| M3 | Donazioni volontarie, con lista trasparente delle spese | `product.md` §4.2 |
| M4 | I click sui link di acquisto si contano **senza identificatori**: solo un totale per sala e giorno | `product.md` §7 |
| M5 | L'affiliazione è dichiarata all'utente, non nascosta | `product.md` §4 |
| M6 | Il canale di donazione deve essere gratuito da aprire e da mantenere | decisione P4 |

## Perimetro

Dentro: `backend/app/routers/outbound.py` (nuovo), `backend/app/models/click.py` (nuovo),
`backend/app/maintenance/`, `backend/tests/`, `app/src/screens/SupportScreen.js` (nuovo),
`app/App.js`, `app/src/constants/legal.js`, `docs/legal/`, `docs/` (trasparenza costi).

Fuori: prezzi, abbonamenti, paywall, pubblicità, partnership commerciali con le sale.

## Criteri di accettazione

1. `GET /api/v1/out/buy?u=<url>&c=<slug>` risponde `302` solo verso host in allowlist, e
   incrementa un contatore per sala e giorno. Host fuori allowlist: `403`.
2. Nessun IP, nessun user agent, nessun cookie viene salvato dal contatore.
3. Esiste una schermata "Sostieni il progetto" raggiungibile dal footer, con: cosa paga il
   progetto, quanto costa, come contribuire, e la dichiarazione sull'affiliazione.
4. La privacy policy e i termini nominano affiliazione e donazioni, con la stessa versione nei
   due file.
5. Il conteggio dei click è leggibile da un endpoint admin protetto.
6. Se non esiste un programma di affiliazione per un circuito, il link resta diretto e il
   documento lo dice.

## Rischi

| Rischio | Mitigazione |
|---|---|
| Open redirect sfruttato per phishing | allowlist di host, `302` solo verso URL noti, nessun parametro libero |
| Il conteggio diventa un tracker | solo totali aggregati, nessun identificatore, retention 90 giorni |
| Affiliazione non dichiarata = pratica scorretta | dicitura fissa accanto al link e nella pagina di sostegno |
| Donazioni che creano obblighi fiscali non gestiti | si documenta la soglia e si rimanda a un consulente; nessuna promessa di ricevuta |
| Aspettative di ricavo irrealistiche | il documento dei costi dice quanto è realistico: un progetto locale non paga l'affitto |

## Dipendenze

- Dipende da `v1-qualita-lancio`: si chiede sostegno a un prodotto finito.
- Non blocca nulla: è l'ultimo della release.

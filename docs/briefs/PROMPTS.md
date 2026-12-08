# Prompt di esecuzione - Release v1.0

> Scritto l'`2026-12-08`. Lo stato vero sta in ogni `plan.md` (`Stato:`), non qui: questo file
> serve solo a lanciare e rilanciare i cicli senza rileggere tutta la documentazione.

## Come si usa

1. Apri una sessione nuova nella radice del repo.
2. Incolla il blocco `EXEC` del ciclo che tocca, uno alla volta.
3. Quando il ciclo finisce, incolla il blocco `REVIEW`.
4. Applica i finding P0/P1, rifai il gate, poi passa al ciclo successivo.
5. Se un ciclo va ripreso a metà, rincolla lo stesso `EXEC`: il piano dice da dove ripartire.

Regola: **un ciclo per sessione**. Non accodare due `EXEC` nella stessa sessione.

## Regole comuni a ogni prompt

Valgono anche se il blocco che incolli non le ripete: sono in `AGENTS.md`, che la sessione legge
all'avvio.

1. **Blocco sui bug.** Un bug P0 o P1 trovato durante il lavoro si corregge prima di passare al
   passo o al ciclo successivo. Il test di regressione si scrive prima del fix e si vede rosso.
   Un ciclo che finisce con un P0/P1 aperto non è finito, anche se i gate sono verdi.
2. **Test obbligatorio.** Nessun componente nuovo o modificato senza il test che lo copre.
   La tabella componente → test è in `AGENTS.md` §Test obbligatorio per componente.
3. **Niente test indeboliti.** Un'asserzione abbassata per far passare una modifica è un P1.
4. **Qualità strutturale.** Niente liste di entità nel codice, niente query senza limite, niente
   regola duplicata, ogni I/O con timeout, ogni job rieseguibile (`product.md` §5.1).
5. **Una prova per ogni "fatto".** Se il piano chiede un numero, una dimensione o un conteggio,
   va misurato e scritto, non stimato.

## Ordine

| # | Ciclo | Sprint | Predecessore obbligatorio |
|---|---|---|---|
| 1 | `v1-legal-prodotto` | 1 | nessuno |
| 2 | `v1-registro-sale` | 1 | nessuno (può girare in parallelo al 1) |
| 3 | `v1-scraper-nazionale` | 2 | registro con gate verde |
| 4 | `v1-backend-nazionale` | 3 | scraper con gate verde |
| 5 | `v1-app-nazionale` | 4 | backend con gate verde |
| 6 | `v1-web-distribuzione` | 5 | app con deep link funzionanti |
| 7 | `v1-qualita-lancio` | 6 | tutti i precedenti |
| 8 | `v1-ricavi` | dopo il lancio | qualità |
| 9 | `v1-store` | solo con 150 € e 1.000 visite/mese | qualità |

## Prompt 0 - preparazione (una volta, prima del ciclo 1)

```text
Prima di iniziare la release v1.0 mi servono da te, utente, tre cose che nessun agente può
decidere:
1. l'indirizzo email pubblico di contatto (una casella gratuita va bene);
2. nome e città da scrivere come titolare del trattamento nella privacy policy;
3. conferma che non esistono account o Partita IVA da citare.

Scrivile in docs/stato-e-diario.md in una riga con la data, oppure passamele e le scrivo io.
Non inventare indirizzi, non usare esempi plausibili: se mancano, il ciclo legale si ferma al
passo 4 e lo dichiara.
```

## 1 - Legale e prodotto

```text
Esegui il ciclo descritto in docs/briefs/v1-legal-prodotto/plan.md.
Leggi prima docs/product.md e docs/briefs/v1-legal-prodotto/plan-brief.md: le decisioni sono
chiuse, non rinegoziarle.
Parti dal primo passo con "Stato: TODO". Non toccare backend/ e scraper/.
Se l'email di contatto non è stata fornita dall'utente, fermati al passo 4 e segnalalo: non
inventare indirizzi, non usare esempi plausibili.
Gate: cd app && npm test, npx expo export --platform web, npx playwright test, npx expo-doctor.
Aggiorna docs/stato-e-diario.md e committa a blocchi atomici. Non committare app/dist,
app/test-results, .expo.
```

```text
Review in sola lettura di docs/briefs/v1-legal-prodotto/plan.md.
Scrivi il referto in docs/reviews/v1-legal-prodotto-<data>.md con: verdetto, oggetto, gate,
finding P0/P1/P2 con file:riga e criterio di verifica.
Controlla in particolare: che la privacy policy non citi cookie o servizi che non esistono, che
il contatto sia reale, che i testi non promettano nulla di non implementato, che le due copie
(legal.js e docs/legal/) abbiano la stessa versione.
Non modificare file.
```

## 2 - Registro nazionale

```text
Esegui docs/briefs/v1-registro-sale/plan.md in modalità single.
Leggi il brief: le decisioni sono chiuse (MiC + OSM, status espliciti, 26 slug invariati).
Non lanciare scraping sui siti dei cinema: questo ciclo non li tocca.
Overpass: una regione alla volta, con cache in scraper/data/raw/, nessun loop.
Gate: make lint e make test-scraper. Il backend è N/A.
Non committare file grezzi oltre 5 MB: committa il normalizzato e dichiara la fonte.
Aggiorna docs/scraper/copertura.md con i numeri veri, non stimati.
```

```text
Review in sola lettura di docs/briefs/v1-registro-sale/plan.md.
Referto in docs/reviews/v1-registro-sale-<data>.md.
Verifica: che i 26 slug attuali abbiano gli stessi dati di prima, che nessuna sala abbia
coordinate inventate o città sbagliate, che la tabella per regione torni con il JSON, che le
fonti siano dichiarate con licenza e data. Un numero che non torna è P1.
Non modificare file.
```

## 3 - Scraper nazionale

```text
Esegui docs/briefs/v1-scraper-nazionale/plan.md. Leggi prima il brief: le decisioni sono chiuse.
Regola d'oro: i test usano fixture, non rete. Nessuna run completa `make scrape`.
Le GET reali ammesse sono solo quelle del censimento (passo 9), una volta, 1 req/s, UA reale,
e il risultato diventa fixture o file committato.
Non aggirare 403, login o Cloudflare: una piattaforma bloccata resta `pending` nel documento.
Il registro è l'unico posto dove si dichiara chi è coperto: main.py non deve più contenere una
lista di 26 istanze.
Gate: make lint, make test-scraper. `make canary` solo se l'utente lo autorizza esplicitamente.
Aggiorna docs/stato-e-diario.md e committa a blocchi atomici.
```

```text
Review in sola lettura di docs/briefs/v1-scraper-nazionale/plan.md.
Referto in docs/reviews/v1-scraper-nazionale-<data>.md.
Verifica: che nessun test tocchi la rete, che il tetto di tempo non lasci il DB in stato ambiguo,
che una fonte rotta non fermi le altre, che il rate limit per host sia reale, che nessuna fixture
contenga dati personali, che i connettori nuovi rispettino robots.txt.
Non modificare file.
```

## 4 - Backend nazionale

```text
Esegui docs/briefs/v1-backend-nazionale/plan.md. Leggi il brief: le decisioni sono chiuse.
Il passo 1 è atomico e tocca anche scraper/: aggiorna output, validate_output.py e seed nello
stesso commit, poi lancia make test-scraper UNA volta.
Nei test il proxy immagini è sempre mockato: nessuna richiesta reale a host di locandine.
Niente coordinate in ingresso al backend: la posizione si risolve nell'app.
Gate: make lint, make test. Non toccare deploy/ (make deploy-test è N/A).
Non committare backend/data/*.db né cache.
Aggiorna docs/backend/api.md con esempi veri e docs/stato-e-diario.md.
```

```text
Review in sola lettura di docs/briefs/v1-backend-nazionale/plan.md.
Referto in docs/reviews/v1-backend-nazionale-<data>.md.
Verifica: SSRF nel proxy (allowlist, redirect, IP privati), che il rate limit non colpisca l'app
normale, che il limite di payload sia misurato e non stimato, che i filtri non cambino il
significato degli endpoint esistenti, che il contratto JSON sia aggiornato in ogni consumatore.
Non modificare file.
```

## 5 - App nazionale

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

```text
Review in sola lettura di docs/briefs/v1-app-nazionale/plan.md.
Referto in docs/reviews/v1-app-nazionale-<data>.md.
Verifica: che l'app resti usabile con permesso negato, che la città non si perda al riavvio, che
nessuna coordinata esca dal dispositivo, che i preferiti non richiedano rete, che un link
condiviso senza id non mostri una schermata bianca, che il .ics sia valido.
Non modificare file.
```

## 6 - Web, SEO e misura

```text
Esegui docs/briefs/v1-web-distribuzione/plan.md. Leggi il brief: le decisioni sono chiuse.
Non introdurre un prerender né Expo Router: i meta si iniettano a runtime nel spa_fallback.
Il service worker deve essere network-first sull'HTML e non deve mai servire una versione vecchia
dell'app.
L'analisi resta spenta finché ANALYTICS_SRC è vuota: non scegliere un fornitore al posto
dell'utente e non aggiungere cookie.
Il dominio è un passo N/A: non comprare nulla.
Gate: make lint, make test, cd app && npm test, expo export, playwright, expo-doctor.
Aggiorna docs/stato-e-diario.md e committa a blocchi atomici.
```

```text
Review in sola lettura di docs/briefs/v1-web-distribuzione/plan.md.
Referto in docs/reviews/v1-web-distribuzione-<data>.md.
Verifica con curl: title, og:*, JSON-LD e sitemap senza JavaScript; che la SPA parta ancora; che
il service worker non intrappoli l'utente su una versione vecchia; che senza ANALYTICS_SRC non
esista nessuno script di terze parti; che la privacy policy nomini ciò che viene caricato.
Non modificare file.
```

## 7 - Qualità e lancio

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

```text
Review in sola lettura di docs/briefs/v1-qualita-lancio/plan.md.
Referto in docs/reviews/v1-qualita-lancio-<data>.md.
Verifica: che la baseline esista e sia precedente alle modifiche, che axe sia stato eseguito dopo
il render dei dati, che gli stati vuoto/errore/offline esistano davvero, che i target tattili
siano >= 44 pt, che i numeri nei documenti coincidano con l'output dei comandi, che nessun test
sia stato indebolito. Esegui la checklist del product.md §6 punto per punto.
Non modificare file.
```

## 8 - Ricavi

```text
Esegui docs/briefs/v1-ricavi/plan.md in modalità single. Leggi il brief: le decisioni sono chiuse.
Regola dura: il conteggio dei click non salva IP, user agent, cookie o identificatori.
Il redirect ha un allowlist: nessun open redirect.
Non scegliere un programma di affiliazione o un canale di donazione al posto dell'utente: se non
ci sono, il link resta diretto e il documento lo dice.
La dicitura di affiliazione deve essere visibile accanto al link, non solo nella policy.
Gate: make lint, make test, cd app && npm test, expo export, playwright, expo-doctor.
Aggiorna docs/stato-e-diario.md e committa a blocchi atomici.
```

```text
Review in sola lettura di docs/briefs/v1-ricavi/plan.md.
Referto in docs/reviews/v1-ricavi-<data>.md.
Verifica: open redirect, dati salvati dal contatore, coerenza delle dichiarazioni con la privacy
policy, che i link senza affiliazione restino diretti, che i costi dichiarati siano quelli veri
di docs/deploy.md.
Non modificare file.
```

## 9 - Store (solo se finanziato)

```text
Esegui docs/briefs/v1-store/plan.md in modalità single, SOLO se la condizione di sblocco del
brief è vera (150 € disponibili e 1.000 aperture mensili). Se non lo è, fermati subito e dillo:
non creare account, non pagare nulla, non preparare build "per essere pronti".
Tutto ciò che richiede un pagamento o un login interattivo (Apple, Google, Expo) è un passo
dell'utente: non simulare di averlo fatto.
Non dichiarare dati raccolti che non esistono e non nascondere la posizione facoltativa.
Gate: npx expo-doctor, cd app && npm test, expo export.
Aggiorna docs/stato-e-diario.md con l'esito reale, anche quando è un rifiuto.
```

## Prompt finale di release

```text
Siamo alla fine della release v1.0. Leggi docs/release-v1.md e verifica la "Condizione di uscita"
punto per punto, con una prova per ogni punto (comando, curl, grep, conteggio).
Scrivi l'esito in docs/reviews/release-v1-<data>.md: per ogni punto PUBBLICATO / RIMANDATO con
motivo.
Non dichiarare pubblicato un punto che non ha una prova, e non dichiarare pubblicata la release
se esiste anche un solo bug P0/P1 aperto o un componente senza test automatico.
Se un punto è RIMANDATO, scrivi cosa manca e quale ciclo lo chiude.
Poi aggiorna docs/stato-e-diario.md con la riga della release.
```

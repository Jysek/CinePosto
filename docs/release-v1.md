# Release v1.0 - CinePosto nazionale

> Scritto l'`2026-12-08` su `main` (`d82b111`); board aggiornata il `2026-12-12` (`69de8b1`).
> Contratto di prodotto: [product.md](product.md).
> Piani eseguibili: `docs/briefs/v1-*/plan.md`. Prompt pronti: `docs/briefs/PROMPTS.md`.

Questa è la release che porta CinePosto da **progetto dell'Umbria** a **prodotto italiano
pubblicabile**: legale in ordine, sale di tutta Italia, app che sa in che città sei, web
trovabile e misurabile, interfaccia progettata. Sei sprint da due settimane, due cicli
fuori calendario.

## Condizione di uscita

La release è pubblicata quando **tutti** questi sono veri e verificabili:

1. Privacy policy, termini, note legali e contatti raggiungibili da web e app.
2. Almeno 300 sale coperte su 15 regioni, con le catene nazionali complete.
3. Dataset di produzione non `is_stale`, sentinella verde, sale mute elencate.
4. Home che apre sulla città giusta; risposta API di una città sotto 500 KB.
5. Accessibilità AA sulle tre schermate, stati espliciti ovunque e LCP: criterio **rinegoziato
   per iscritto il `2026-12-11`** (non raggiunto rispetto al criterio precedente di **2,5 s**:
   decisione del `2026-12-11`). Vale la misura reale 4G applicata **2,600 s** Playwright CDP, con
   **3,043 s** Lighthouse mobile simulato dichiarato come diagnostica più severa e non come gate.
6. Misura cookieless predisposta e spenta (`ANALYTICS_SRC` vuota), nessun banner necessario. La
   scelta del fornitore (U3) è **RIMANDATA**: per decisione del `2026-12-11` si lancia senza misura
   attiva, con il motivo scritto in `product.md` §6 e nel diario.
7. `robots.txt`, `sitemap.xml`, anteprime social, PWA installabile.
8. Documenti allineati al codice, diario aggiornato.

Se una di queste manca, la release non è pubblicata: si pubblica il web "in soft launch" senza
pubblicizzarlo, e si dice perché.

## Sprint

| Sprint | Date indicative | Ciclo | Perché insieme | Esito atteso |
|---|---|---|---|---|
| 1 | 9 - 22 dic 2026 | `v1-legal-prodotto` + `v1-registro-sale` | file disgiunti: app vs scraper | si può pubblicare legalmente e si sa quali sale esistono |
| 2 | 23 dic 2026 - 5 gen 2027 | `v1-scraper-nazionale` | dipende dal registro, è il più rischioso | lo scraper regge 300+ sale con un tetto di tempo |
| 3 | 6 - 19 gen 2027 | `v1-backend-nazionale` | dipende dai dati | API filtrabile, cache, rate limit, proxy locandine |
| 4 | 20 gen - 2 feb 2027 | `v1-app-nazionale` | dipende dal contratto API | app con città, posizione, preferiti, condivisione, calendario |
| 5 | 3 - 16 feb 2027 | `v1-web-distribuzione` | dipende dai deep link dell'app | web trovabile, condivisibile, installabile, misurato |
| 6 | 17 feb - 2 mar 2027 | `v1-qualita-lancio` | dipende da tutto | design, AA, prestazioni, documenti, lancio |
| dopo | da 3 mar 2027 | `v1-ricavi` | chiede sostegno a un prodotto finito | affiliazione dichiarata e donazioni |
| quando finanziato | senza data | `v1-store` | richiede 150 € | app negli store |

Il calendario è indicativo. Le feste di fine anno possono spostare lo sprint 2 di una settimana:
meglio spostare che comprimere lo sprint più rischioso.

## Dipendenze

```mermaid
flowchart TD
  A[v1-legal-prodotto] --> F[v1-qualita-lancio]
  B[v1-registro-sale] --> C[v1-scraper-nazionale]
  C --> D[v1-backend-nazionale]
  D --> E[v1-app-nazionale]
  E --> G[v1-web-distribuzione]
  G --> F
  A --> G
  F --> H[v1-ricavi]
  F --> I[v1-store]
```

Regola: un ciclo non parte se il suo predecessore non ha il gate verde. Non si "inizia intanto
che" l'altro finisce, con l'eccezione dello sprint 1 (legal e registro sono indipendenti).

## Ordine di esecuzione

Per ogni ciclo, in quest'ordine:

```text
1. /exec docs/briefs/<slug>/plan.md auto
2. gate del ciclo (scritti nel plan.md, sezione How to resume)
3. /review docs/briefs/<slug>/plan.md
4. correzioni dei finding P0/P1, nuovo gate
5. commit, push, CI verde
6. riga di diario, poi il ciclo successivo
```

Il dettaglio dei prompt è in `docs/briefs/PROMPTS.md`.

## Regole di blocco

**Un bug reale ferma la fila.** Non si passa al task successivo né allo sprint successivo finché
il bug non è chiuso con una prova. Vale per tutti i cicli, senza eccezioni "recupero dopo".

| Livello | Cosa rompe | Cosa blocca |
|---|---|---|
| **P0** | dati, privacy, sicurezza, pubblicazione (endpoint che risponde 500, dato personale esposto, testo legale falso, spettacoli persi) | il commit, il task, lo sprint e il lancio |
| **P1** | una funzione dichiarata (una sala non si vede, un filtro ignora un parametro, un test verde copre un ramo mai eseguito) | il passaggio al task e allo sprint successivo |
| **P2** | cosmesi, debito, incoerenza di documentazione senza effetto sull'utente | niente, ma va in `docs/problemi-aperti.md` con prova |

Come si chiude un blocco:

1. la prova si scrive prima del fix (`file:riga`, comando, esito);
2. si scrive il test di regressione, lo si vede **rosso** senza il fix;
3. si corregge, il test diventa verde, il gate torna verde;
4. si aggiorna il piano (`Stato: DONE`) e il diario nello stesso turno.

Un P1 non si declassa a P2 per far passare lo sprint. Un test indebolito per far passare una
modifica è un P1. Un ciclo che finisce con un P0/P1 aperto **non è finito**, anche se i test sono
verdi.

Esempio reale: il referto del `2026-12-08` su `v1-legal-prodotto` ha trovato un P0 (la privacy
descriveva una geolocalizzazione inesistente) e cinque P1 (retention sbagliata, fornitori esterni
non elencati, preferiti non raggiungibili, footer senza test, test di allineamento debole). Il ciclo
è rimasto aperto finché i sei finding non sono stati chiusi con test di regressione; solo allora il
piano è passato a `DONE`.

## Qualità strutturale

La release è pubblicabile solo se il prodotto resta **scalabile, manutenibile e affidabile**
(contratto: `product.md` §5.1). In pratica, per ogni sprint:

- nessuna entità che cresce (sale, film, piattaforme) scritta come lista nel codice: sta in un
  file dati o in un registro;
- nessun endpoint o query senza limite, nessuna regola duplicata in due punti;
- ogni I/O con timeout, ogni job rieseguibile, ogni fonte rotta degradata in un conteggio;
- ogni componente nuovo o modificato ha il suo test: tabella completa in `AGENTS.md`
  §Test obbligatorio per componente.

Queste non sono linee guida: sono criteri di accettazione. Un passo che aggiunge un componente
senza test è rosso, anche se il gate passa.

## Board

Lo stato vero sta in ogni `plan.md`, campo `Stato:`. Questa tabella è solo la vista d'insieme:
se diverge, vince il piano.

| Ciclo | Sprint | Dipende da | Stato |
|---|---|---|---|
| `v1-legal-prodotto` | 1 | - | DONE: referto `2026-12-08` chiuso (P0 e P1), P2 tracciati |
| `v1-registro-sale` | 1 | - | DONE: referto `2026-12-08-2` chiuso (P0 e P1), P2 tracciati; 849 sale nel registro su 20 regioni (30 coperte), soglia 800 |
| `v1-scraper-nazionale` | 2 | registro | DONE: referto `2026-12-09` (BLOCK: 1 P0 e 3 P1) chiuso dal ciclo `fix-scraper-nazionale-20261209`; registro a 30 sale coperte (26 manuali + 4 di piattaforma), 735 test scraper; P2 del referto fuori ciclo |
| `v1-backend-nazionale` | 3 | scraper | DONE: referto `2026-12-10` (BLOCK: 2 P0 e 5 P1) chiuso dal ciclo `fix-p0p1-backend-nazionale`; API filtrabile per città e provincia con tetto di 500 spettacoli, 296 test backend; P2 tracciati |
| `v1-app-nazionale` | 4 | backend | DONE: referto `2026-12-10` (BLOCK: 1 P0 e 2 P1) chiuso dal ciclo `fix-app-nazionale-20261210` (privacy 1.1); 260 test app (37 suite) e 68 smoke Playwright (66+2); P2 del referto fuori ciclo |
| `v1-web-distribuzione` | 5 | app | DONE: SEO, robots/sitemap, PWA offline, misura condizionale; dominio N/A |
| `v1-qualita-lancio` | 6 | tutti | DONE: review `2026-12-11` (BLOCK) chiusa sui cinque P1; LCP e misura rinegoziati per iscritto; push e CI verdi su `69043bd`; deploy in produzione il `2026-12-11` (release v19, immagine `deployment-01M9JTFVZTAAPP6GYR7N4XX46V`, con il fix del registro) e run manuale con dati freschi (30 cinema, 60 film, `is_stale=false`); i fix del `2026-12-12` sono su `main` con CI verde (`69de8b1`), non ancora in produzione; misura U3 `RIMANDATO` per scelta |
| `v1-ricavi` | dopo | qualità | TODO |
| `v1-store` | finanziato | qualità + 150 € | TODO |

### Cosa resta (2026-12-12)

- **Copertura visibile**: 30 sale coperte su 4 regioni (26 Umbria, 2 Lombardia, 1 Veneto, 1
  Sardegna) contro le ~300-400 della decisione P11 e le 300 su 15 regioni della condizione 2. Il
  registro ha 849 voci: 30 coperte, 8 escluse, 19 stagionali, 792 in attesa; solo le 30 coperte
  sono sale attive. È il motivo per cui il web resta in soft launch.
- **Produzione**: la release v19 del `2026-12-11` include il fix del registro; i fix del 12
  dicembre sono su `main` (CI verde `69de8b1`) e vanno deployati quando vuoi.
- **Cicli**: `v1-ricavi` (U4) e `v1-store` (U5 + 150 euro) sono `TODO`; la misura U3 resta
  `RIMANDATO` e il dominio resta `cineposto.fly.dev` finché non ci sono donazioni (P12).
- **P2**: i finding P2 dei cicli chiusi restano tracciati in `problemi-aperti.md`; non bloccano.

## Cosa devi fare tu (e nessun agente può fare)

U1 e U2 sono chiusi: `cineposto@protonmail.com` e Andrea Cestelli (Sansepolcro, AR) sono nella
privacy 1.2 (`app/src/constants/legal.js:25-30`).

| # | Azione | Quando | Se manca |
|---|---|---|---|
| U3 | Scegliere tra GoatCounter e Cloudflare Web Analytics: **RIMANDATO** il `2026-12-11`, si lancia senza misura attiva | dopo il lancio, se la vuoi | resta spenta: nessun cookie, nessun banner |
| U4 | Scegliere il canale di donazione (GitHub Sponsors, Ko-fi) | dopo il lancio | il ciclo ricavi resta a metà |
| U5 | Decidere se e quando aprire un account Apple/Google | dopo i 150 € | il ciclo store non parte |

## Rischi di calendario

| Rischio | Effetto | Contromisura |
|---|---|---|
| Lo scraper nazionale richiede più di due settimane | slitta tutto di uno sprint | si lancia con le sale coperte, non con il numero promesso: il registro dice la verità |
| Una piattaforma di biglietteria blocca l'accesso | meno sale nuove | la piattaforma resta `pending`, si passa alla successiva |
| Il redesign non finisce | il lancio sembra acerbo | priorità Home + dettaglio; mappa e tab bar si rifiniscono dopo il lancio |
| Il web non viene indicizzato in tempo | poche visite iniziali | la sitemap e la condivisione funzionano dal giorno uno; la crescita è lenta per natura |
| Budget zero e un imprevisto di hosting | il servizio si ferma | il piano Free copre l'uso previsto; il primo euro di donazioni va al dominio, non a nuove macchine |

## Cosa non entra in questa release

- Pubblicazione sugli store (ciclo `v1-store`, condizionata ai fondi).
- Pubblicità di qualsiasi tipo, per scelta.
- Account utente, sincronizzazione, notifiche push.
- Cinema esteri, lingue diverse dall'italiano.
- Acquisto biglietti in-app.

## Definizione di "sprint finito"

Uno sprint è finito quando: il piano del ciclo ha i passi `DONE` o `N/A` con motivo, il gate è
verde, il referto di review non ha P0/P1 aperti e non è `BLOCK`, ogni componente nuovo o
modificato ha il suo test automatico, la CI è verde su `main`, e `docs/` racconta lo stato di
oggi. Non è finito quando "il codice c'è", e non è finito se resta un bug reale aperto: in quel
caso lo sprint successivo **non parte**.

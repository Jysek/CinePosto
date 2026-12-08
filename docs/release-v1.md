# Release v1.0 - CinePosto nazionale

> Scritto l'`2026-12-08` su `main` (`d82b111`). Contratto di prodotto: [product.md](product.md).
> Piani eseguibili: `docs/briefs/v1-*/plan.md`. Prompt pronti: `docs/briefs/PROMPTS.md`.

Questa è la release che porta CinePosto da **progetto dell'Umbria** a **prodotto italiano
pubblicabile**: legale in ordine, sale di tutta Italia, app che sa in che città sei, web
trovabile e misurabile, interfaccia progettata. Sei sprint da due settimane, due cicli
fuori calendario.

## Condizione di uscita

La release è pubblicata quando **tutti** questi sono veri e verificabili:

1. Privacy policy, termini, note legali e contatti raggiungibili da web e app.
2. Almeno 300 sale su 15 regioni nel registro, con le catene nazionali complete.
3. Dataset di produzione non `is_stale`, sentinella verde, sale mute elencate.
4. Home che apre sulla città giusta; risposta API di una città sotto 500 KB.
5. Accessibilità AA sulle tre schermate, LCP < 2,5 s su 4G, stati espliciti ovunque.
6. Analisi cookieless attiva, nessun banner necessario.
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

## Board

Lo stato vero sta in ogni `plan.md`, campo `Stato:`. Questa tabella è solo la vista d'insieme:
se diverge, vince il piano.

| Ciclo | Sprint | Dipende da | Stato |
|---|---|---|---|
| `v1-legal-prodotto` | 1 | - | In corso: resta il passo 4, in attesa dell'email di contatto |
| `v1-registro-sale` | 1 | - | TODO |
| `v1-scraper-nazionale` | 2 | registro | TODO |
| `v1-backend-nazionale` | 3 | scraper | TODO |
| `v1-app-nazionale` | 4 | backend | TODO |
| `v1-web-distribuzione` | 5 | app | TODO |
| `v1-qualita-lancio` | 6 | tutti | TODO |
| `v1-ricavi` | dopo | qualità | TODO |
| `v1-store` | finanziato | qualità + 150 € | TODO |

## Cosa devi fare tu (e nessun agente può fare)

| # | Azione | Quando | Se manca |
|---|---|---|---|
| U1 | Scegliere l'indirizzo email pubblico di contatto | prima del passo 4 del ciclo legale | il ciclo legale si ferma lì |
| U2 | Confermare nome e città del titolare per la privacy policy | sprint 1 | il ciclo legale si ferma |
| U3 | Scegliere tra GoatCounter e Cloudflare Web Analytics | sprint 5 | l'analisi resta spenta, il lancio procede |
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
verde, il referto di review non ha P0/P1 aperti, la CI è verde su `main`, e `docs/` racconta lo
stato di oggi. Non è finito quando "il codice c'è".

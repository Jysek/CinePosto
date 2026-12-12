# CinePosto - Prodotto

> Contratto di prodotto. Verificato il `2026-12-12` su `main` (`69de8b1`).
> Decisioni raccolte dall'utente in due round nell'`2026-12-08` e aggiornate il `2026-12-11`
> (criterio LCP e misura attiva); i piani che le eseguono stanno in `docs/briefs/` e la sequenza
> in `docs/release-v1.md`.

Questo file dice **cosa deve essere CinePosto quando è finito** e **cosa non deve diventare**.
Se un piano, un brief o una riga di codice contraddice questo file, vince questo file e
l'altro si corregge. Non è una roadmap: la roadmap è `release-v1.md`.

## 1. La promessa

CinePosto risponde a una domanda sola, in meno di cinque secondi:

> **Cosa danno stasera al cinema vicino a me?**

Con gli orari, la sala, la distanza e il link per comprare il biglietto dove esiste. Gratis,
senza registrazione, senza pubblicità, senza chiedere permessi che non servono.

## 2. Per chi

- Chi vive in Italia e va al cinema qualche volta al mese, non il cinefilo che già conosce
  tutto.
- Chi è in viaggio o fuori casa e vuole sapere cosa c'è nella città in cui si trova.
- Il genitore che deve decidere in fretta se portare i figli a vedere qualcosa.

Lingua: **italiano**, unica. Il pubblico non è tecnico: l'app deve funzionare senza spiegazioni.

## 3. Perimetro della v1.0 pubblica

| Dentro | Fuori |
|---|---|
| Cinema **italiani** (multiplex, catene, sale di città e di paese) | Cinema esteri |
| Web pubblico su dominio raggiungibile, installabile come PWA | App negli store (rimandata: richiede un budget di circa 150 € tra Apple e Google) |
| iOS e Android dalla stessa codebase, distribuibili quando ci saranno i fondi | Acquisto biglietti in-app |
| Ricerca per città, regione, "vicino a me" | Account utente, login, profilo |
| Preferiti cinema salvati sul dispositivo | Sincronizzazione tra dispositivi |
| Condivisione di un film e "aggiungi al calendario" | Notifiche push |
| Link affiliati ai botteghini ufficiali | Pubblicità, tracker, profilazione |
| Donazioni volontarie | Abbonamenti, paywall |

**Cosa non è:** non è un sito di recensioni, non è un aggregatore di streaming, non vende
biglietti, non è affiliato a nessuna sala. È un orario pubblico, ordinato e leggibile.

## 4. Sostenibilità

Il progetto deve costare **zero euro al mese** finché non genera entrate, e non deve mai
monetizzare i dati di chi lo usa.

1. **Affiliazione ai botteghini.** Dove una sala espone già un link di vendita ufficiale
   (`buy_url`), il link può portare un parametro di affiliazione. Se non esiste un programma
   di affiliazione, il link resta semplice e senza ricavo.
2. **Donazioni.** Una pagina "sostieni il progetto" con un canale gratuito (per esempio
   GitHub Sponsors o un link di donazione) e la lista trasparente di cosa paga: dominio,
   analisi, eventuale store.
3. **Niente pubblicità.** Nessun banner, nessun trackers di terze parti, nessuna vendita di
   dati. È un vincolo, non una preferenza: le ads richiedono consenso, degradano l'interfaccia
   e danneggiano il rapporto con le sale.

## 5. Vincoli non negoziabili

- **Nessun dato personale raccolto.** Niente account, niente email, niente profilazione.
- **Posizione trattata sul dispositivo.** L'app può chiedere la posizione per scegliere la
  città più vicina, ma al server arriva solo lo slug della città scelta, mai le coordinate.
- **Locandine servite dal nostro dominio.** L'IP di chi usa il sito non deve finire sui
  server di venti cinema diversi.
- **Nessuna terza parte non dichiarata.** Ogni servizio esterno (mappe, analisi, hosting) è
  elencato nella privacy policy con la sua funzione.
- **Rispetto delle fonti.** `robots.txt`, rate limiting, una run al giorno, User-Agent
  identificabile, rimozione immediata su richiesta di una sala (vedi `NOTICE`).
- **Nessun orario inventato.** Se una fonte non pubblica, quella sala resta vuota e lo dice.
- **Accessibilità AA** e leggibilità prima della decorazione.

### 5.1 Qualità strutturale

Il prodotto deve reggere il passaggio da 26 sale a 400, da un manutentore a zero, e da un giorno
di dati a un anno. Tre proprietà, con un modo per verificarle:

**Scalabile.** Il lavoro cresce con i dati, non con il catalogo. Nessuna entità che cresce
(cinema, film, piattaforme) scritta come lista nel codice; ogni query ha un filtro e un limite;
aggiungere una sala non richiede di toccare l'orchestrazione.

**Manutenibile.** Una regola vive in un posto solo. Un file, un compito (400 righe tipiche, 800
il tetto). I contratti si aggiornano nello stesso commit di chi li cambia. Nessun errore
inghiottito.

**Affidabile.** Ogni I/O ha un timeout, ogni job è rieseguibile senza effetti doppi, una fonte
rotta degrada in un conteggio visibile invece di fermare tutto, e lo stato incerto si mostra
incerto.

**Ogni componente ha un test automatico.** Un file nuovo senza test non entra: la tabella
componente → test → gate è in `AGENTS.md` §Test obbligatorio. Un bug corretto porta con sé il
test che lo avrebbe intercettato. Dettaglio operativo in `AGENTS.md` §Regola di blocco.

## 6. Definizione di "fatto" per la v1.0

La v1.0 è pubblicabile solo quando tutte queste condizioni sono vere, verificabili con un
comando o un controllo esplicito:

1. **Legale**: privacy policy, termini, note legali e contatti raggiungibili da ogni schermata
   dell'app e da ogni pagina web; titolare del trattamento dichiarato (persona fisica).
2. **Copertura**: almeno **300 sale** su almeno **15 regioni**, con la catena nazionale
   presente per intero, e un registro che dice per ogni sala se è coperta, esclusa o in attesa.
3. **Freschezza**: il dataset di produzione non è `is_stale`, la sentinella giornaliera è
   verde, e le sale mute sono un elenco noto e documentato, non una sorpresa.
4. **Scala**: la home apre sulla città giusta senza far scegliere nulla a chi ha già scelto,
   e la risposta dell'API per una città resta sotto i **500 KB**.
5. **Qualità**: accessibilità AA sulle schermate principali, zero errori in console, stati di
   caricamento, vuoto ed errore espliciti ovunque. **LCP: criterio rinegoziato con decisione
   esplicita del `2026-12-11`** (non raggiunto). La misura che vale è quella reale 4G applicata:
   **2,600 s** Playwright CDP (1,6/0,75 Mbps, latenza 150 ms, CPU 4×, primo avvio, peggiore di
   due run), con **3,043 s** Lighthouse mobile simulato dichiarato come **diagnostica più severa,
   non come gate**; primo paint reale senza throttling **0,40 s**; pavimento del bundle iniziale
   **2,736 s** (986 KB raw / 270 KB gzip).
6. **Misura**: la misura cookieless è predisposta e **spenta** (`ANALYTICS_SRC` vuota), nessun
   banner di consenso necessario. La scelta del fornitore (U3) non è stata fatta: per decisione
   esplicita del `2026-12-11` **si lancia senza misura attiva**, con il motivo scritto qui e nel
   diario; la privacy 1.2 dichiara che oggi non c'è alcuna misura attiva. Non si attiva nulla
   finché il fornitore non è scelto.
7. **Distribuzione**: `robots.txt`, `sitemap.xml`, meta e anteprima social corretti, PWA
   installabile con icona e nome.
8. **Documentazione**: `docs/index.md` racconta lo stato di oggi, `docs/stato-e-diario.md` ha
   la riga della sessione, i test contati nei documenti corrispondono a quelli reali.

## 7. Metriche che contano (prima dei soldi)

| Metrica | Perché | Soglia di salute |
|---|---|---|
| Sale con almeno uno spettacolo nella run | copertura reale, non dichiarata | ≥ 80% delle sale del registro |
| Fonti fresche su fonti tentate | qualità dello scraping | ≥ 85% |
| Aperture settimanali | qualcuno lo usa davvero | crescita, non numero assoluto |
| Ricerche senza risultati | buchi di catalogo o di titoli | < 5% |
| Click sui link di acquisto | unica metrica che può generare ricavo | misurabile dal primo giorno |

## 8. Principi di interfaccia

1. **La città è il contesto.** Chi apre l'app deve vedere la sua città, non l'Italia intera.
2. **Una domanda per schermata.** Home: cosa danno oggi. Dettaglio: quando e dove.
3. **Il dato è incerto e lo dice.** "Aggiornato alle 09:12" è meglio di un orario che sembra
   certo. Il banner di dati vecchi resta.
4. **Il buio è una scelta, non un difetto.** L'identità è cinematografica e scura; i contrasti
   però devono passare AA.
5. **Niente animazioni che ritardano.** Lo splash esiste, ma non deve mai diventare un ostacolo.

## 9. Decisioni registrate

| # | Decisione | Data |
|---|---|---|
| P1 | Il prodotto è nazionale, non solo Umbria; l'Umbria resta il banco di prova | 2026-12-08 |
| P2 | Ricavo: affiliazione ai botteghini + donazioni, mai pubblicità | 2026-12-08 |
| P3 | Web prima, store dopo, quando ci saranno i fondi | 2026-12-08 |
| P4 | Budget: zero euro al mese finché non entrano entrate | 2026-12-08 |
| P5 | Titolare del trattamento: persona fisica | 2026-12-08 |
| P6 | Analisi cookieless, nessun banner di consenso | 2026-12-08 |
| P7 | Locandine servite dal nostro dominio (proxy con cache) | 2026-12-08 |
| P8 | Funzioni utente: preferiti cinema, condivisione, calendario; niente account | 2026-12-08 |
| P9 | Geolocalizzazione solo per scegliere la città, coordinate mai inviate | 2026-12-08 |
| P10 | All'apertura: ultima città scelta, altrimenti posizione, altrimenti scelta manuale | 2026-12-08 |
| P11 | Lancio con ~300-400 sale e catene complete, non con il 100% delle sale italiane | 2026-12-08 |
| P12 | Dominio: si resta su `cineposto.fly.dev` finché non ci sono donazioni | 2026-12-08 |
| P13 | LCP: criterio rinegoziato per iscritto il `2026-12-11`; vale la misura reale 4G applicata (2,600 s Playwright CDP; 3,043 s Lighthouse come diagnostica più severa, non gate) | 2026-12-11 |
| P14 | Lancio senza misura attiva: fornitore U3 non scelto, `ANALYTICS_SRC` vuota, privacy 1.2 dichiara nessuna misura; decisione esplicita di lanciare così | 2026-12-11 |

## 10. Aperto dopo il lancio

U1 e U2 sono chiusi: l'indirizzo pubblico `cineposto@protonmail.com` e il titolare Andrea Cestelli
(Sansepolcro, AR) sono nella privacy 1.2 (`app/src/constants/legal.js:25-30`). Restano aperti:

| Cosa | Chi lo chiude | Dove finisce |
|---|---|---|
| Misura attiva (U3): scelta tra GoatCounter e Cloudflare Web Analytics, **RIMANDATA** per scelta del `2026-12-11`; si lancia senza misura | utente, dopo il lancio | `docs/briefs/v1-web-distribuzione/plan-brief.md` |
| Canale delle donazioni (U4): GitHub Sponsors o Ko-fi | utente, dopo il lancio | `docs/briefs/v1-ricavi/plan.md` |
| Dominio definitivo (P12), quando ci saranno donazioni | utente | `docs/briefs/v1-web-distribuzione/plan.md` |
| Account Apple e Google (U5) e 150 euro | utente, dopo i 150 euro | `docs/briefs/v1-store/plan.md` |

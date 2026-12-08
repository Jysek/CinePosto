# Brief - Fondamenta legali, prodotto e identità

> Deciso il `2026-12-08` (round 1 e 2 con l'utente). Verificato su `main` (`d82b111`).
> Contratto di prodotto: [../../product.md](../../product.md).

## Perché esiste questo ciclo

Oggi CinePosto è tecnicamente pubblicabile ma **legalmente nudo**: non esiste una privacy
policy, non esistono termini, non esiste un contatto, e dentro l'app non c'è nessun posto dove
leggerli. In UE questo blocca la pubblicazione: si può mettere online il codice, non si può
pubblicizzare il servizio. Questo ciclo chiude il buco e scrive il contratto di prodotto che
tutti i cicli successivi usano come riferimento.

## Decisioni chiuse (non si rinegoziano in esecuzione)

| # | Decisione | Fonte |
|---|---|---|
| L1 | Titolare del trattamento: **persona fisica**, Andrea Cestelli | round 2, domanda 6 |
| L2 | Nessun account, nessun dato personale raccolto, nessun cookie | `product.md` §5 |
| L3 | Analisi cookieless, quindi **nessun banner di consenso** | `product.md` §5, decisione P6 |
| L4 | Preferiti salvati in `AsyncStorage` sul dispositivo: funzionalità richiesta dall'utente, esente da consenso. Non è ancora esposta da nessuna schermata: i testi legali la citano solo da quando esiste (C2) | `product.md` §3 |
| L5 | Geolocalizzazione solo per scegliere la città, coordinate **mai** inviate al server. Predisposta per `v1-app-nazionale`, non implementata oggi: i testi legali non la citano (C1) | decisione P9 |
| L6 | I testi legali vivono in `app/src/constants/legal.js`; `docs/legal/` conserva la copia d'archivio con la stessa versione | questo brief |
| L7 | Contatto pubblico: **email gratuita** (nessun dominio, nessun costo) | decisione P4, P12 |

## Perimetro

Dentro: `docs/product.md`, `docs/legal/`, `app/src/constants/legal.js`,
`app/src/screens/LegalScreen.js`, `app/src/components/AppFooter.js`, `app/App.js`,
`app/app.json` (solo se serve una route/permesso), test Jest e smoke Playwright,
`docs/index.md`, `docs/stato-e-diario.md`.

Fuori: qualsiasi modifica a scraper e backend, il dominio, l'analisi, i contenuti di marketing.

## Cosa deve contenere la privacy policy (minimo GDPR)

1. Titolare del trattamento e contatto.
2. Categorie di dati: log tecnici del server (IP, user agent, data e ora). Preferiti e posizione
   compaiono solo quando la funzione esiste nell'app: oggi non esiste (referto `2026-12-08`, C1/C2).
3. Basi giuridiche: interesse legittimo per sicurezza e log. Consenso per la posizione e nessun
   consenso per i preferiti quando quelle funzioni saranno esposte.
4. Destinatari e responsabili: hosting, repository, mappe, CDN della mappa e host delle locandine
   caricati direttamente dal dispositivo.
5. Trasferimenti extra UE: dichiarare se esistono e con quale garanzia.
6. Conservazione: log entro la retention reale del fornitore (Fly.io, 7 giorni), dati di
   programmazione senza scadenza perché pubblici.
7. Diritti: accesso, rettifica, cancellazione, opposizione, reclamo al Garante.
8. Nessuna profilazione, nessuna decisione automatizzata, nessuna vendita di dati.
9. Minori: servizio non rivolto a minori di 14 anni, nessun dato raccolto.
10. Data di entrata in vigore e versione.

## Cosa devono contenere i termini d'uso

- Cosa è il servizio e cosa non è (aggregatore, non venditore di biglietti).
- Fonte dei dati, natura indicativa, nessuna garanzia di completezza.
- Marchi e locandine dei rispettivi titolari, nessuna affiliazione.
- Uso consentito e limiti (nessuno scraping del nostro sito, nessun uso commerciale dei dati).
- Limitazione di responsabilità e legge applicabile (Italia).

## Cosa devono contenere le note legali

- Chi è il titolare e come contattarlo.
- Procedura di rimozione per una sala: come chiedere la cancellazione e in quanto tempo.
- Crediti: autori originali, licenza MIT del codice, `NOTICE` per i dati.
- Elenco delle librerie di terze parti rilevanti (mappe).

## Decisioni della fase di correzione (referto `2026-12-08`)

| # | Decisione | Conseguenza se cambia |
|---|---|---|
| C1 | La geolocalizzazione non si implementa qui: si tolgono i due paragrafi dal testo. La funzione arriva con `v1-app-nazionale`, che riapre privacy e copia d'archivio | con un fix diverso servirebbe `expo-location`, un permesso e un test della funzione |
| C2 | I preferiti non si espongono qui: si toglie la promessa da privacy e termini. I preferiti cinema sono nel piano `v1-app-nazionale` | esporli ora significa una schermata nuova, test e una revisione del contratto d'uso |
| C3 | Retention log: si dichiara quella reale della piattaforma (Fly.io, 7 giorni), non un meccanismo applicativo che non esiste | se si aggiungesse un access log applicativo, il testo andrebbe riscritto |
| C4 | Destinatari: si nominano `unpkg.com` (CDN di MapLibre) e gli host delle locandine caricati dal dispositivo. Il proxy delle locandine resta obiettivo di `v1-backend-nazionale` | con il proxy attivo quegli host spariscono dal testo |
| C5 | I P2 del referto non si correggono in questo ciclo: si registrano in `docs/problemi-aperti.md` con prova | correggerli qui allarga il perimetro oltre i P0/P1 richiesti |
| C6 | Versione e data restano 1.0 e 8 dicembre 2026: il testo non è ancora pubblicato, quindi non serve un bump | dopo la pubblicazione ogni modifica sostanziale richiede un bump |

## Dipendenze

- **Nessuna tecnica.** Questo ciclo è il primo e non dipende da altri.
- Sblocca: la distribuzione (`v1-web-distribuzione`) e il lancio (`v1-qualita-lancio`).

## Rischi

| Rischio | Mitigazione |
|---|---|
| L'utente non ha ancora scelto l'email | il passo 4 resta bloccante; il resto del ciclo procede |
| Testo legale copiato da un modello sbagliato (per esempio con cookie che non usiamo) | checklist del §"Cosa deve contenere"; nessun riferimento a cookie |
| Duplicazione tra `legal.js` e `docs/legal/` | un test verifica che la versione dichiarata coincida |

## Criteri di accettazione

1. Dalla home si arriva a privacy, termini e note legali in due tap, sia su web sia su mobile.
2. Le tre pagine contengono il titolare e un contatto reale.
3. `npm test` verde, smoke Playwright verde, export web verde.
4. `docs/product.md` esiste ed è linkato da `docs/index.md`.

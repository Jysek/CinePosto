# Brief — Verifica della programmazione: siti delle sale vs app

> Verificato su `main` (`ad63ce1`) il `2026-11-30`. Classe `M`, stile `full`.
> Contesto: [`docs/panoramica.md`](../../panoramica.md), [`docs/scraper/copertura.md`](../../scraper/copertura.md),
> [`docs/backend/api.md`](../../backend/api.md) §4, [`docs/app/overview.md`](../../app/overview.md).
> Piano di esecuzione: [`plan.md`](plan.md).

## Obiettivo

Entro la finestra visibile nell'app (oggi + 6 giorni), ogni coppia **(film, orario)** che i siti
delle 8 sale integrate pubblicano per la propria sala deve comparire in produzione con la stessa
**data** e lo stesso **orario**, e ogni voce presente in produzione deve avere riscontro nel sito.
Nessun film fuso con un altro, nessuno sdoppiato, nessuna sala scambiata. Il risultato è un referto
con prove riproducibili e, per ogni difetto confermato, un fix alla causa con test di regressione.

## Fatti verificati il 2026-11-30 (07:54 Europe/Rome)

- Produzione: `https://cineposto.fly.dev` (web + API). `cineposto.me` non risolve.
- `GET /api/v1/dataset`: `latest_scraped_at = 2026-11-30T02:01:02Z`, `age_hours = 4.86`,
  `is_stale = false`, 318 spettacoli, 8 cinema. Fonti: Metropolis 9, Concordia 5, Zenith 16,
  Castello 20, PostModernissimo 17, The Space Corciano 82, The Space Terni 69, UCI 59.
- `GET /showings?date=2026-11-30` → 55 spettacoli.
- Finestra app: `getNext7Days()` in `app/src/utils/dates.js` = 7 date (oggi..+6). Lo scraper produce
  8 date (`get_week_dates`, oggi..+7): l'ottava non è visibile nell'app e non si giudica.
- Sale integrate (8): `postmodernissimo`, `the-space-corciano`, `the-space-terni`, `uci-perugia`,
  `cinema-zenith`, `nuovo-cinema-castello`, `cinema-teatro-concordia`, `cinema-metropolis`.
- Formati fonte (dal codice, non da ipotesi): PostModernissimo payload RSC/HTML della homepage;
  The Space API microservice per venue (fallback CineMap); UCI API `programming/{date}`; Zenith
  JSON-LD in homepage e `/programmazione-settimana/`; Castello JSON-LD in homepage; Concordia
  microdata `startDate`; Metropolis microdata sulle pagine `/films/<slug>/` scoperte dalla homepage.
- Limite noto: The Space risponde `403` Cloudflare dagli IP datacenter, `200` da rete residenziale
  (`docs/problemi-aperti.md`). In audit: prima il sito ufficiale, poi CineMap dichiarato «indiretto».
- Non esiste un referto di verifica precedente. `scraper/output/_prod_films_audit.json` è uno
  snapshot non tracciato di un ciclo passato: non è una prova di questo audit e non va committato.

## Decisioni chiuse (non si riaprono)

1. **Verità di riferimento**: il sito ufficiale della sala al momento dell'audit. CineMap si usa solo
   se il sito ufficiale è bloccato, e nel referto la voce è marcata «indiretto». Il backend non è
   mai la verità: è l'oggetto da verificare.
2. **App**: produzione `https://cineposto.fly.dev`, sia API sia web. Non il DB locale, non i JSON
   committati, che possono essere più vecchi.
3. **Finestra**: le 7 date dell'app (oggi..+6). Le date fuori finestra non si giudicano, compresa
   l'ottava prodotta dallo scraper.
4. **Momento**: una sola run, meglio in mattinata subito dopo la run delle 03:00. Se parte dopo le
   14:00 o `is_stale` è `true`, la giornata odierna si giudica solo per gli orari futuri e il
   referto dichiara la giornata «parziale»: i delta di oggi non diventano finding senza conferma.
5. **Orari**: confronto esatto `HH:MM` in `Europe/Rome`, nessuna tolleranza. Le fonti che espongono
   UTC (CineMap `startDate`) si convertono. Un orario **già passato** presente in app e sparito dal
   sito è informativo, non un errore: i siti tolgono il passato. Un orario **futuro** mancante è un
   difetto.
6. **Titoli**: il match automatico usa una chiave conservativa (minuscolo, accenti rimossi,
   punteggiatura ridotta, spazi compattati). Ogni coppia non combaciante si giudica a mano. Non si usa
   `fuzzy_match` per fondere: il falso positivo noto «Rocky II»/«Rocky» resta in `problemi-aperti.md`.
   Suffisso di sala, titolo troncato o film sbagliato sono finding (P2 se cosmetico, P1 se il film è
   un altro).
7. **Multi-sala**: più orari dello stesso film nella stessa data e sala si confrontano come insieme.
   La perdita della sala (`screen`) non è un difetto: il contratto attuale non la garantisce.
8. **«Tutti»**: per ogni coppia (sala, data) il referto dichiara quante voci ha il sito, quante
   l'app, e l'elenco esatto delle differenze. Una sala senza spettacoli sul sito e in app è coerente;
   una sala muta solo in app è un difetto.
9. **Mezzanotte**: si confronta la data etichettata dal sito. Uno spettacolo `00:15` sotto il giorno
   X deve stare in app nel giorno X; se il connettore lo sposta a X-1 è un P1, con test.
10. **Etica e volume**: una richiesta per pagina (Metropolis: una per pagina film linkata) e una per
    data sulle API (UCI 7, The Space 7 per venue, più il token), 1 req/s per host, UA
    `PROJECT_USER_AGENT`, nessun loop, nessuna pagina fuori dalla programmazione.
    L'audit è l'autorizzazione esplicita dell'utente per questa verifica: non diventa una pratica
    ricorrente e non entra in CI.
11. **Materiali**: script e snapshot grezzi restano in `%TEMP%\cineposto-verifica\<D>\`. Nel repo
    entra solo il referto `docs/reviews/verifica-programmazione-<D>.md` e, se servono, i fix.
12. **Chiusura di un difetto**: test rosso prima, verde dopo. La produzione si allinea alla run delle
    03:00 successiva: nessun `make scrape`, seed o deploy manuale senza richiesta esplicita.
13. **Sale non integrate**: le 11 sale note in `copertura.md` non si scrapano in questo ciclo. Il
    referto le cita come limite noto, non come finding.

## Vincoli

- Nessuna dipendenza nuova e nessun cambiamento al contratto JSON o API.
- Non si committano `scraper/output/_prod_films_audit.json`, snapshot, screenshot o script di audit.
- Italiano in commenti, commit, referto.
- Docker è opzionale: se il daemon è spento, si usa il fallback nativo da `scraper/`.
- Gate se si tocca codice: `make lint`, `make test`, `make test-scraper`, `make check-console`;
  `make check-app-web` se si tocca l'app.
- Documentazione allineata nello stesso commit del fix; riga di diario a fine sessione.

## Criteri di successo

1. Il referto ha una tabella per **tutte e 8** le sale, con conteggi sito/app e differenze esplicite.
2. **Zero** differenze non giudicate: ogni riga è «ok», «informativa» o un finding con prova.
3. Per ogni difetto confermato: test di regressione rosso sul codice vecchio, verde sul nuovo,
   oppure voce in `problemi-aperti.md` con prova e data.
4. UI web: i conteggi delle 7 date e delle 8 sale coincidono con l'API; almeno un dettaglio per sala
   mostra gli orari attesi; nessuna schermata vuota o errore in console.
5. Nessun falso positivo da orari già passati, fuso orario o titoli alternativi.
6. Gate verdi se il ciclo tocca codice; `docs/` e diario aggiornati.

## Esclusioni

- Non si aggiungono cinema non integrati e non si analizzano le 11 sale «da analizzare».
- Non si giudicano poster, trama, durata e regia: sono il ciclo `scraper-metadati-sale`. Del
  metadato si controlla solo che il titolo identifichi il film giusto.
- Non si riscrive il connettore per farlo piacere all'audit: si corregge solo la causa di un delta
  confermato.
- Non si esegue `make scrape`, non si fa seed o deploy in produzione, non si modifica la CI.
- Non si aggiornano le dipendenze.

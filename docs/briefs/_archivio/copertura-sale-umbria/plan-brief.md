# Brief — Copertura completa delle sale dell'Umbria

> Verificato su `main` (`eff6937`) il `2026-11-30`. Classe `L`, stile `full`.
> Contesto: [`docs/scraper/copertura.md`](../../scraper/copertura.md),
> [`docs/scraper/connettori/README.md`](../../scraper/connettori/README.md),
> [`docs/scraper/architecture.md`](../../scraper/architecture.md),
> [`docs/panoramica.md`](../../panoramica.md).
> Piano di esecuzione: [`plan.md`](plan.md).

## Obiettivo

Portare la copertura delle sale umbre da **8 a tutte le sale permanenti attive** (oggi 23,
secondo CineMap e ANEC), con un connettore per sala (o per famiglia parametrizzata), test a
fixture, registrazione nella run, monitoraggio in `healthcheck.py` e registro
[`copertura.md`](../../scraper/copertura.md) che descrive lo stato reale di oggi. In parallelo,
chiudere con prova le 7 voci ancora incerte (attive o chiuse), così che il registro non contenga
più "da verificare". Se una delle 7 risulta attiva, entra nel perimetro con la stessa procedura.

Le arene estive restano fuori (decisione Q1): sono stagionali e il registro le documenta come
escluse.

## Fatti verificati il 2026-11-30

- **CineMap** elenca 23 sale permanenti in 16 comuni umbri (più 3 arene: Frontone, Méliès
  Plein Air, Roccacinema). Tutte e 23 compaiono già in `copertura.md`: **nessuna sala attiva
  manca all'elenco rispetto a CineMap e ANEC** (OSM oggi non è interrogabile), ma lo stato di
  4 voci è sbagliato.
- **ANEC Umbria** elenca 15 sale associate; tutte sono dentro le 23. Le arene ANEC sono 11
  (Supercinema Clarici, Perugia, Cinelido Esperia, Frontone, Cinema in Giardino, Nido
  dell'Aquila, Nuova Arena Castello, Cinema in Piattaforma, Roccacinema, Spazio Collicola,
  Cinema con vista) e restano escluse.
- Voci marcate 🔵 in `copertura.md` che invece sono **attive e con programmazione**:
  Cinema Teatro Don Bosco (Gualdo Tadino), Cityplex Politeama Lucioli (Terni), Multisala Corso
  (Orvieto), Nuovo Cinema Carpine (Magione).
- Voci ancora da chiudere con prova: Cinema Pavone (Perugia), Cinema Eden (Città di Castello),
  Cinema Ed Lewis (Montone), Cinema Teatro Astra (San Giustino), Cinema Carovana (Norcia),
  Sala multimediale (Cascia), Palazzo del Monte Frumentario (Assisi).
- Raggiungibilità dei 13 siti ufficiali delle sale non integrate (una GET ciascuno, UA del
  progetto, 2026-11-30): tutti `200` tranne `cinematernipoliteama.it` (`000`) e Carpine (nessun
  sito). `educareallavitabuona.it` ora risponde (la scheda parlava di TLS 525).
- Tecnica già leggibile staticamente: **Esperia** (10 `ScreeningEvent` microdata) e **Nido
  dell'Aquila** (14) espongono `schema.org` microdata: riusano `SchemaOrgExtractor` senza nuovo
  parser. Gli altri siti non espongono `ScreeningEvent` nella pagina letta: la tecnica va
  determinata in ricognizione.
- CineMap espone le stesse sessioni come `ScreeningEvent` (`startDate` in UTC) e, nelle schede
  cinema, un `MovieTheater` JSON-LD con indirizzo e coordinate: è la fonte per indirizzi e
  `lat`/`lon` delle sale nuove e il ripiego dichiarato quando il sito ufficiale non è leggibile.
- **Overpass API** non raggiungibile il 2026-11-30 (endpoint pubblico e mirror in errore): la
  verifica OSM va ritentata in ricognizione e, se ancora giù, dichiarata non disponibile.
- Vincoli già nel codice che questo piano deve rispettare:
  - `scraper/tests/test_maps_place_url.py` fissa a **8** il numero di cinema e pretende una
    `maps_place_url` Google `/maps/place/` per ognuno;
  - `scraper/tests/test_main_exit.py` elenca a mano le classi dei connettori e attende
    `fresh_sources == 8`;
  - `scraper/healthcheck.py` controlla 7 endpoint; `scraper/report.py` conosce 3 sale;
  - `scripts/check-app-web.sh` dice "8 cinema"; `README.md`, `AGENTS.md`, `docs/` ripetono "8
    sale" e i conteggi 297/114/7.
- Gate attuali: 297 test scraper (1 `xfail`), 114 backend, 7 entrypoint job; `make lint` pulito.
- Produzione `https://cineposto.fly.dev` serve 8 sale; il seed legge `cinemas.json` e l'app
  legge l'API, quindi 15 sale nuove non richiedono codice app (colori e iniziali hanno già un
  ripiego deterministico).

## Decisioni chiuse (non si riaprono)

1. **Perimetro** — Domanda: "tutte le sale" include le arene? Risposta: no. Il piano copre
   **tutte le sale permanenti attive** (oggi 23) e chiude con prova le 7 voci incerte; le arene
   restano escluse e documentate. Conseguenza: nessun connettore stagionale, nessuna gestione
   "aperto solo d'estate" nell'app.
2. **Fonte** — Domanda: CineMap può essere fonte primaria? Risposta: no. **Sito ufficiale
   prima**, CineMap solo come ripiego **dichiarato** quando il sito ufficiale è irraggiungibile
   o non parsabile dopo un tentativo documentato (Lucioli e Carpine oggi ricadono qui).
   Conseguenza: i connettori CineMap sono etichettati `fonte indiretta` in codice e registro.
3. **Ricognizione live** — Domanda: si rilegge il markup? Risposta: sì, **una passata
   controllata**: `robots.txt` consultato, al massimo una GET per pagina, 1 req/s per host, UA
   `CinePosto/1.0 (+https://github.com/Jysek/CinePosto; 55837328+Jysek@users.noreply.github.com)`,
   nessun loop. I grezzi diventano fixture committate.
4. **Forma** — Domanda: un piano o più piani? Risposta: **un piano L unico**, eseguito in 2-3
   sessioni `/exec`, ognuna riparte dal primo `Stato: TODO`. Conseguenza: il contratto non si
   rinegozia a ogni ondata.
5. **"Coperta"** — Domanda: serve una programmazione reale? Risposta: connettore + test a
   fixture + **almeno una run con dati nella settimana di verifica**; una sala che in quella
   settimana non pubblica si registra "fonte verificata, nessuna programmazione osservata" con
   prova, senza bloccare il piano.
6. **Maps place URL** — Domanda: come si valorizza il campo per le 15 sale nuove? Risposta: si
   **cerca ogni cinema su Google Maps** e si copia la place URL del luogo corretto (nome +
   indirizzo verificati). L'invariante del test resta. Se una URL non è confermabile, la sala
   resta con coordinate (warning di `validate_output`) e la voce va in `problemi-aperti.md`:
   è l'unico ramo condizionale del piano.

## Vincoli

- Regole di `AGENTS.md`: italiano in codice e documenti, commit atomici, docs aggiornati nello
  stesso commit, nessuna dipendenza nuova, nessun Alembic, nessun `git push --force`.
- Scraping etico: `robots.txt`, 1 req/s per host, UA del progetto per i nuovi connettori,
  nessun ciclo. Il Gate V è l'**unica run completa**; le fixture dei connettori sono singole GET
  per pagina, non run.
- I connettori esistenti `postmodernissimo`, `thespace`, `uci` restano sul loro User-Agent
  Chrome: l'uniformazione è un ciclo separato, non un effetto collaterale di questo piano.
- `scrape()` non solleva per errori di rete/parsing: li raccoglie in `ScrapeResult.errors` con
  `make_error(...)`.
- Contratti JSON e API invariati: si aggiungono solo righe a `cinemas.json` e dati alle tabelle.
- Non si toccano `docs/iss/**`, i materiali d'esame, i brief e i referti storici.
- Gate: `make lint`, `make test`, `make test-scraper`, `make deploy-test`, `make check-console`;
  `make check-app-web` se cambia l'app (non previsto) o il testo della checklist.

## Criteri di successo

1. `copertura.md` ha **una riga ✅ per ogni sala attiva** (oggi 23) con connettore registrato,
   più le 7 voci chiuse in ⛔/🟠 con prova (file, URL, data); contatori, comuni e sezione arene
   coerenti.
2. Ogni nuova sala ha: costanti in `config.py`, voce in `CINEMA_LOCATIONS` con coordinate e
   `maps_place_url`, connettore, test che descrive il comportamento, fixture, scheda in
   `docs/scraper/connettori/`, riga registrata in `main.py`.
3. `test_main_exit.py` copre tutte le classi; `fresh_sources` atteso = numero di istanze reali;
   `test_maps_place_url.py` vale per tutti i cinema.
4. `healthcheck.py` controlla ogni fonte primaria (o CineMap per le sale indirette).
5. Gate V: una run live produce tutte le sale del registro, ognuna con film **oppure** "nessuna
   programmazione osservata" documentata; `errors.json` senza errori sistemici;
   `validate_output.py` pulito.
6. Seed su DB temporaneo: tutte le sale del registro, showings attribuiti alla sala giusta;
   export web con tutte le sale filtrabili; `make test` verde.
7. Conteggi dei test e "8 sale" aggiornati in `AGENTS.md`, `README.md`, `scraper/README.md`,
   `docs/panoramica.md`, `docs/development*.md`, `docs/app/overview.md`,
   `docs/backend/api.md`, `docs/scraper/architecture.md`,
   `docs/scraper/connettori/README.md`, `scripts/check-app-web.sh`.
8. Riga in `docs/stato-e-diario.md`; `docs/index.md` aggiornato dove la riga `connettori/*.md`
   elenca ancora le sei schede storiche; CI verde; nessun segreto, nessun `.db`, nessuna cache
   nel commit.

## Esclusioni

- Arene estive e rassegne stagionali (Q1).
- Migrazione degli UA storici e decisione sui titoli visibili per sala (P2 noto).
- Qualità dei metadati (poster, trama, durata, regia) oltre la pipeline esistente.
- Loghi e colori dedicati delle sale nuove: l'app ha già iniziali e colore deterministico;
  è un follow-up cosmetico.
- Deploy, seed in produzione e `make scrape` oltre al Gate V.
- Aggiornamenti di dipendenze, refactor non richiesti, modifiche alla CI.

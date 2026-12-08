# Brief — Chiusura al 100% dell'inventario delle sale umbre

> Verificato su `main` (`aeb835f`) il `2026-12-01`. Classe `L`, stile `full`.
> Contesto: [`docs/scraper/copertura.md`](../../scraper/copertura.md),
> [`docs/problemi-aperti.md`](../../problemi-aperti.md),
> [`docs/scraper/connettori/README.md`](../../scraper/connettori/README.md).
> Piano di esecuzione: [`plan.md`](plan.md).

## Obiettivo

Dimostrare, con prova datata, che l'inventario delle sale cinematografiche permanenti
dell'Umbria è completo: **ogni comune della regione ha una verifica scritta**, ogni sala
conosciuta ha uno stato, e le 4 voci oggi non implementabili sono chiuse in modo definitivo
(sala integrata oppure «non implementabile» con la prova). Se la ricognizione trova una sala
nuova con una fonte leggibile, entra nello stesso ciclo con connettore, test, scheda, run e
verifica dell'app. Se non ne trova, il risultato è la prova dell'assenza, non un lavoro vuoto.

Il registro dichiara 25 sale implementate e il codice ne registra 25: il dubbio da chiudere non
è «registro contro codice», è «entrambi contro la realtà».

## Fatti verificati il 2026-12-01

- `docs/scraper/copertura.md`: 25 sale permanenti attive, tutte implementate; 4 voci non
  implementabili (Assisi/Palazzo del Monte Frumentario, Cascia, Norcia/Carovana, Eden di Città
  di Castello); 9 voci escluse con motivazione; 75 comuni senza sala nota.
- `scraper/scraper/main.py` registra 25 istanze su 26 connettori (The Space, Clarici e CineGatti
  sono parametrizzati). Il conteggio del registro e quello del codice coincidono, verificato a
  mano il 2026-12-01.
- La terza fonte indipendente, OSM/Overpass, non era interrogabile il 2026-11-30 (endpoint
  pubblico e due mirror in timeout): è l'unico buco metodologico dichiarato, ancora in
  `problemi-aperti.md`.
- Fonti ufficiali non ancora usate: l'**elenco MiC delle sale storiche attive** (sesto
  aggiornamento, 3 novembre 2025) e gli **elenchi dei beneficiari del Piano per il potenziamento
  del circuito delle sale cinematografiche** (decreti 2024-2026). Sono registri pubblici
  consultabili una volta, senza scraping ripetuto.
- Gli aggregatori (ComingSoon, MYmovies) contano 17 cinema in provincia di Perugia e 4 in
  provincia di Terni: non elencano Sant'Angelo Cinematografo, Ed Lewis e Astra di San Giustino e
  trattano le multisala in modo incoerente. Servono come indizio, non come prova.
- `README.md` §Stato e roadmap è rimasto indietro: dice «8 su 30 sale note» mentre il registro ne
  dichiara 25 implementate. Va corretto in questo ciclo.
- Gate attuali: 415 test scraper (1 `xfail`), 114 backend, 7 entrypoint job; `make lint` pulito.
- I due debiti di qualità della fonte (San Giustino coperto da un campione di markup, Ed Lewis con
  elenco eventi non paginato) sono già in `problemi-aperti.md`: restano lì, rimandati a un piano
  dedicato.

## Decisioni chiuse (non si riaprono)

1. **Perimetro** — Domanda: le arene estive e i luoghi occasionali fanno parte di «tutte le
   sale»? Risposta: **no**. Perimetro = sale permanenti attive tutto l'anno. Le arene avranno
   uno **scope dedicato per la stagione, aperto almeno 30 giorni prima dell'apertura** (aprile-
   maggio), scritto come regola nel registro. Conseguenza: nessun connettore stagionale ora.
2. **Profondità della ricognizione** — Domanda: quanto scavare? Risposta: **registri pubblici
   incrociati** (CineMap, ANEC Umbria, elenco MiC delle sale storiche attive, beneficiari MiC del
   potenziamento sale, OSM ritentato) **più la spunta di ogni comune senza sala nota**, uno per
   uno, con fonte e data. Nessun contatto diretto a enti (niente email o PEC dal progetto).
3. **Voci non implementabili** — Domanda: cosa fare delle 4 voci senza fonte leggibile? Risposta:
   si cerca il sito ufficiale; **se non esiste, la voce resta «non implementabile» con prova
   datata**, senza connettore e senza fonte social fragile. Se il sito esiste ed è leggibile,
   la sala entra.
4. **Sale nuove** — Domanda: si integrano subito? Risposta: **sì, nello stesso ciclo**, con la
   stessa procedura delle altre (costanti, connettore, fixture, test, scheda, run, app). Una
   sala senza sito ufficiale ma pubblicata su CineMap entra come **fonte indiretta dichiarata**,
   come già avviene per Carpine e Lucioli; una sala senza né sito né programmazione su CineMap
   resta non implementabile con prova.
5. **Accesso live** — Domanda: si autorizza la finestra di richieste? Risposta: **sì, limitata**:
   una GET per pagina candidata, 1 req/s per host, User-Agent del progetto, `robots.txt`
   consultato, nessun loop; una sola run completa (Gate V) alla fine del ciclo.
6. **Definition of done** — Domanda: quando il piano è finito? Risposta: **registro con prova
   per ogni comune, più connettori, test, schede, run e verifica app** per ogni sala che entra.
   Non esiste una chiusura «solo inventario».
7. **Debiti vicini** — Domanda: si chiudono qui? Risposta: **no**, piano dedicato dopo questo.
   San Giustino (fixture campione) ed Ed Lewis (fonte non paginata) restano in
   `problemi-aperti.md` con la nota «rimandato: piano dedicato dopo la chiusura della
   copertura», così non si perdono.

## Vincoli

- Regole di `AGENTS.md`: italiano in codice e documenti, commit atomici, `docs/` aggiornata nello
  stesso commit, nessuna dipendenza nuova, nessun Alembic, nessun `git push --force`.
- Scraping etico: `robots.txt` prima di ogni host, 1 req/s, UA
  `CinePosto/1.0 (+https://github.com/Jysek/CinePosto; 55837328+Jysek@users.noreply.github.com)`,
  nessun ciclo. Le fonti social si leggono solo se pubbliche e senza login, e solo come prova,
  non come connettore.
- `scrape()` non solleva: gli errori vanno in `ScrapeResult.errors` con `make_error(...)`.
- Contratti JSON e API invariati: si aggiungono solo righe.
- Non si toccano `docs/iss/**`, i materiali d'esame, i brief e i referti storici.
- Il piano precedente (`docs/briefs/copertura-sale-umbria/`) è chiuso: non si riapre.

## Criteri di successo

1. `docs/scraper/copertura.md` contiene una **tabella dei 92 comuni** con fonte consultata, data
   ed esito per ognuno; nessun comune resta «non verificato».
2. Le 4 voci non implementabili sono chiuse con la prova del perché (URL tentato o assenza di
   sito, data), oppure integrate con connettore.
3. Le arene hanno una **regola stagionale scritta**: entrano in perimetro 30 giorni prima
   dell'apertura, con uno scope dedicato.
4. Ogni sala che entra ha: costanti in `config.py`, voce in `CINEMA_LOCATIONS` con coordinate e
   `maps_place_url`, connettore, test che descrive il comportamento, fixture reale, scheda in
   `docs/scraper/connettori/`, registrazione in `main.py`, controllo in `healthcheck.py`.
5. Gate V: una run live produce tutte le sale del registro, ognuna con film oppure «nessuna
   programmazione osservata»; `errors.json` senza errori sistemici; `validate_output.py` pulito;
   `make health-sources` senza fonti mute.
6. Seed su DB temporaneo e export web: tutte le sale filtrabili, nessuna schermata vuota.
7. Conteggi e testi allineati in `README.md` (drift «8 su 30»), `AGENTS.md`, `scraper/README.md`,
   `docs/panoramica.md`, `docs/development*.md`, `docs/app/overview.md`, `docs/backend/api.md`,
   `docs/scraper/architecture.md`, `docs/scraper/connettori/README.md`, `docs/index.md`,
   `scripts/check-app-web.sh`.
8. Riga in `docs/stato-e-diario.md`; `docs/problemi-aperti.md` aggiornato: voce OSM cancellata se
   risolta, debiti San Giustino/Ed Lewis annotati come rimandati.
9. Gate verdi: `make lint`, `make test`, `make test-scraper`, `make deploy-test`,
   `make check-console`, `make check-app-web`; CI verde; nessun segreto, `.db` o cache nel commit;
   `main` = `origin/main`.

## Esclusioni

- Arene estive e rassegne stagionali (Q1): solo la regola scritta, nessun codice.
- Qualità della fonte di San Giustino e di Ed Lewis (Q7): piano dedicato.
- Rassegne e festival (Umbria Film Festival, PerSo, Terni Film Festival): non sono sale.
- Migrazione degli User-Agent storici, titolo visibile per sala, arricchimento metadati: fuori.
- Deploy e seed in produzione oltre alla verifica del Gate V.
- Aggiornamenti di dipendenze e refactor non richiesti.

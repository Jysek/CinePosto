# Piano — Copertura completa delle sale dell'Umbria

> Verificato su `main` (`eff6937`) il `2026-11-30`. Classe `L`, stile `full`.
> Contratto e decisioni: [`plan-brief.md`](plan-brief.md). Origine: richiesta utente del
> 2026-11-30 («piano che copra tutte le sale dei cinema in Umbria, verificando se
> `copertura.md` ne manca qualcuna»).

## How to resume

Entry point: `/exec docs/briefs/copertura-sale-umbria/plan.md auto` (oppure il prompt in coda).
`auto` = `parallel` sulle ondate con file disgiunti, `single` per ricognizione, integrazione,
Gate V e chiusura.

- Blocco 0 = commit di contratto e piano. Nessun figlio parte prima che quel commit esista.
- Stato dei passi: `Select-String -Path docs\briefs\copertura-sale-umbria\plan.md -Pattern 'Stato: TODO'`.
- Gate del repo: `make lint`, `make test`, `make test-scraper`, `make deploy-test`,
  `make check-console`; `make check-app-web` solo se si tocca l'app o la checklist.
- Docker è opzionale: fallback nativo da `scraper/` (`python -m pytest tests/ -q`,
  `python -m ruff check scraper/ tests/`).
- Richieste live: ricognizione e anagrafica (passi 1-2), **una GET per pagina** per le fixture
  nei passi 3-17, e il Gate V (una run completa, una volta sola). 1 req/s per host,
  `robots.txt` consultato, UA `CinePosto/1.0 (+https://github.com/Jysek/CinePosto;
  55837328+Jysek@users.noreply.github.com)`, nessun loop.
- Trappola: The Space risponde `403` Cloudflare dagli IP datacenter; da rete residenziale
  `200`. Il ripiego CineMap resta dichiarato, non nascosto.
- Trappola: Overpass API era in errore il 2026-11-30. Ritentare una volta con un mirror; se
  ancora giù, dichiarare OSM non disponibile e usare CineMap + ANEC + siti ufficiali.
- Trappola: CineMap scrive `startDate` in UTC (`Z`). `scrape_cinemap` lo converte già in
  Europe/Rome: non riconvertirlo nei nuovi connettori.
- Trappola: in PowerShell `curl.exe` restituisce un array di righe e `.Length` conta le righe,
  non i caratteri. Non usarlo per misurare l'HTML.
- Primo blocco da eseguire: passo 1.

## Obiettivo

Portare da 8 a **tutte le sale permanenti attive** dell'Umbria (25: le 23 di CineMap più il
Cinema Teatro Astra di San Giustino e la Sala Cinema Ed Lewis di Montone, emerse al passo 1),
chiudendo con prova le 7 voci incerte del registro. Per ogni sala: costanti, `CINEMA_LOCATIONS`,
connettore, fixture, test, scheda tecnica, registrazione in `main.py`, controllo in
`healthcheck.py` e riga aggiornata in `docs/scraper/copertura.md`, tutto nello stesso arco di
lavoro.

## Perimetro delle 25 sale

Già integrate (8): PostModernissimo, The Space Corciano, The Space Terni, UCI Perugia,
Cinema Zenith, Nuovo Cinema Castello, Cinema Teatro Concordia, Cinema Metropolis.

Da integrare (17): sotto. Le 7 voci incerte non sono in questa tabella: il passo 1 le chiude in
"attiva da integrare" (rientra in una riga di questa tabella) oppure in ⛔ con prova. Esito del
passo 1: **San Giustino** e **Ed Lewis Montone** entrano (righe 16-17); **Pavone** è ⛔;
**Eden, Carovana, Cascia, Assisi** restano 🟠 documentati in `copertura.md`.

| # | Sala | Comune | Fonte primaria | Tecnica attesa (2026-11-30) | Ondata |
|---|---|---|---|---|---|
| 1 | Cinema Esperia | Bastia Umbra | cinemaesperiabastia.it | `schema.org` microdata, 10 `ScreeningEvent` | A |
| 2 | Cinema Nido dell'Aquila | Todi | cinemanidodellaquila.it | `schema.org` microdata, 14 `ScreeningEvent` | A |
| 3 | Nuovo Cinema Méliès | Perugia | cinegatti.it/sale/cinema-melies/ | `schema.org` microdata, 16 `ScreeningEvent` (l'`.asp` è `404`) | B |
| 4 | Sant'Angelo Cinematografo | Perugia | cinegatti.it/sale/cinema-sant-angelo/ | stessa piattaforma del Méliès | B |
| 5 | Multisala Politeama Clarici | Foligno | cinemaclarici.it | API ufficiale `/backend/movies.json` (SPA React) | C |
| 6 | Multisala Supercinema Clarici | Foligno | cinemaclarici.it | stessa API, chiave di sala distinta | C |
| 7 | Cinema Astra | Gubbio | cinemaastra.com | HTML WordPress con orari + `/movies/` | D1 |
| 8 | Nuovo Cinema Caporali | Castiglione del Lago | nuovocinemacaporali.it | `schema.org` microdata, 9 `ScreeningEvent` | D1 |
| 9 | Cinema Sala Frau | Spoleto | cinemasalafrau.it (senza `www`) | WordPress, `/category/in-programmazione/` + pagine film | D1 |
| 10 | Cinéma Sala Pegasus | Spoleto | CineMap (robots `Disallow: /`, sito privato) | `schema.org` `ScreeningEvent` via CineMap | D2 |
| 11 | Cinema Mario Monicelli | Narni | cinemanarni.com | HTML WordPress con tabella orari | D2 |
| 12 | Cinema Teatro Don Bosco | Gualdo Tadino | CineMap (Google Sites senza dati) | `schema.org` `ScreeningEvent` via CineMap | D2 |
| 13 | Multisala Corso | Orvieto | cinetusciavillage.it/mco | HTML CineTuscia, nessun dato strutturato | D3 |
| 14 | Cityplex Politeama Lucioli | Terni | CineMap (sito con DNS assente) | `schema.org` `ScreeningEvent` via CineMap | D3 |
| 15 | Nuovo Cinema Carpine | Magione | CineMap (nessun sito) | `schema.org` `ScreeningEvent` via CineMap | D3 |
| 16 | Cinema Teatro Astra | San Giustino | astrazioni.net | HTML WordPress con pagina `Programmazione` | E |
| 17 | Sala Cinema Ed Lewis | Montone | comune.montone.pg.it/eventi | eventi del Comune filtrati per «Ed Lewis» | E |

## Passi

- 0. Commit di contratto e piano | files: `docs/briefs/copertura-sale-umbria/plan-brief.md`, `docs/briefs/copertura-sale-umbria/plan.md` | done: commit atomico su `main`, albero pulito salvo `scraper/output/_prod_films_audit.json` non tracciato, nessun codice toccato | Stato: DONE
- 1. Ricognizione e registro: CineMap (23 schede cinema), ANEC (sale e arene), Overpass con un retry, una GET per sito ufficiale; chiusura delle 7 voci incerte con prova (URL, stato, data, motivo) | files: `docs/scraper/copertura.md` | done: ogni voce della tabella ha stato, fonte e prova; le 7 incerte sono chiuse in ✅/🟠/⛔ con motivazione; contatori, comuni e sezione arene coerenti; nessuna richiesta ripetuta | Stato: DONE
- 2. Costanti e anagrafica: blocchi `config.py` (nome, slug, URL, eventuale fallback CineMap) e voci `CINEMA_LOCATIONS` (indirizzo, città, `lat`/`lon` da CineMap `MovieTheater` o sito ufficiale, `website`, `maps_place_url` cercata su Google Maps per nome + indirizzo) per ogni sala del registro che va integrata | files: `scraper/scraper/config.py`, `docs/problemi-aperti.md` (solo per una place URL non confermabile) | done: una voce per ogni sala ✅ del registro; `lat`/`lon`/`website` valorizzati; ogni `maps_place_url` è `https://www.google.com/maps/place/...` verificata sul luogo giusto; `python -c "from scraper.config import CINEMA_LOCATIONS; print(len(CINEMA_LOCATIONS))"` uguale al numero di sale del registro | Stato: DONE
- 3. Connettore Esperia (ufficiale, microdata) | files: `scraper/scraper/connectors/cinema_esperia.py`, `scraper/tests/test_cinema_esperia.py`, `scraper/tests/fixtures/esperia_home.html`, `docs/scraper/connettori/cinema-esperia.md` | done: fixture reale; test che descrive film, date e orari attesi; `scrape()` non solleva e riporta errori in `ScrapeResult.errors`; nessuna classe CSS del tema nel parser | Stato: DONE
- 4. Connettore Nido dell'Aquila (ufficiale, microdata) | files: `scraper/scraper/connectors/cinema_nido_dell_aquila.py`, `scraper/tests/test_cinema_nido_dell_aquila.py`, `scraper/tests/fixtures/nido_home.html`, `docs/scraper/connettori/cinema-nido-dell-aquila.md` | done: come il passo 3, con il filtro per data delegato a `filter_films_to_dates` | Stato: DONE
- 5. Altre sale con `schema.org` scoperte al passo 1 | files: un connettore, un test, una fixture e una scheda per sala | done: ogni sala usa `SchemaOrgExtractor` senza parser duplicato | Stato: N/A
- 6. Famiglia cinegatti: Méliès e Sant'Angelo da un solo connettore parametrizzato | files: `scraper/scraper/connectors/cinegatti.py`, `scraper/tests/test_cinegatti.py`, `scraper/tests/fixtures/cinegatti_melies.*`, `scraper/tests/fixtures/cinegatti_angelo.*`, `docs/scraper/connettori/cinegatti.md` | done: entrambe le pagine producono film con date e orari; se gli orari arrivano solo via JS, la pagina resa è letta con `scraper/browser.py` una volta e il metodo è dichiarato nella scheda; due istanze distinte per slug | Stato: DONE
- 7. Famiglia clarici: Politeama e Supercinema da un solo connettore parametrizzato | files: `scraper/scraper/connectors/clarici.py`, `scraper/tests/test_clarici.py`, `scraper/tests/fixtures/clarici_*.html`, `docs/scraper/connettori/clarici.md` | done: la programmazione delle due sale è distinta e corretta; nessuna fusione fra le due sale; metodo (HTML o pagina resa) dichiarato | Stato: DONE
- 8. Connettore Cinema Astra (Gubbio) | files: `scraper/scraper/connectors/cinema_astra_gubbio.py`, `scraper/tests/test_cinema_astra_gubbio.py`, `scraper/tests/fixtures/astra_*.html`, `docs/scraper/connettori/cinema-astra-gubbio.md` | done: fixture reale, test su film/date/orari, errori non fatali, scheda con l'insidia del sito | Stato: DONE
- 9. Connettore Nuovo Cinema Caporali | files: `scraper/scraper/connectors/cinema_caporali.py`, `scraper/tests/test_cinema_caporali.py`, `scraper/tests/fixtures/caporali_*.html`, `docs/scraper/connettori/cinema-caporali.md` | done: come il passo 8 | Stato: DONE
- 10. Connettore Cinema Sala Frau | files: `scraper/scraper/connectors/cinema_sala_frau.py`, `scraper/tests/test_cinema_sala_frau.py`, `scraper/tests/fixtures/sala_frau_*.html`, `docs/scraper/connettori/cinema-sala-frau.md` | done: come il passo 8 | Stato: DONE
- 11. Connettore Cinema Sala Pegasus | files: `scraper/scraper/connectors/cinema_sala_pegasus.py`, `scraper/tests/test_cinema_sala_pegasus.py`, `scraper/tests/fixtures/pegasus_*.html`, `docs/scraper/connettori/cinema-sala-pegasus.md` | done: come il passo 8 | Stato: DONE
- 12. Connettore Cinema Mario Monicelli | files: `scraper/scraper/connectors/cinema_monicelli.py`, `scraper/tests/test_cinema_monicelli.py`, `scraper/tests/fixtures/monicelli_*.html`, `docs/scraper/connettori/cinema-monicelli.md` | done: come il passo 8; sala comunale, verificare che il sito non mostri solo eventi | Stato: DONE
- 13. Connettore Cinema Teatro Don Bosco | files: `scraper/scraper/connectors/cinema_don_bosco.py`, `scraper/tests/test_cinema_don_bosco.py`, `scraper/tests/fixtures/don_bosco_*.html`, `docs/scraper/connettori/cinema-don-bosco.md` | done: come il passo 8; se la fonte torna TLS 525, il connettore riporta l'errore e prova CineMap come ripiego dichiarato | Stato: DONE
- 14. Connettore Multisala Corso (Orvieto) | files: `scraper/scraper/connectors/cinema_multisala_corso.py`, `scraper/tests/test_cinema_multisala_corso.py`, `scraper/tests/fixtures/multisala_corso_*.html`, `docs/scraper/connettori/cinema-multisala-corso.md` | done: come il passo 8 | Stato: DONE
- 15. Connettore CineMap per Politeama Lucioli, fonte indiretta dichiarata | files: `scraper/scraper/connectors/cinemap_primary.py`, `scraper/tests/test_cinemap_primary.py`, `scraper/tests/fixtures/cinemap_lucioli.html`, `docs/scraper/connettori/politeama-lucioli.md` | done: `scrape_cinemap` riusato senza duplicare il parser; scheda e docstring dichiarano "fonte indiretta: sito ufficiale `000`"; test su fixture reale con conversione UTC | Stato: DONE
- 16. Connettore CineMap per Nuovo Cinema Carpine, fonte indiretta dichiarata | files: `scraper/scraper/connectors/cinemap_primary.py`, `scraper/tests/test_cinemap_primary.py`, `scraper/tests/fixtures/cinemap_carpine.*`, `docs/scraper/connettori/nuovo-cinema-carpine.md` | done: come il passo 15; una pagina senza eventi produce `[]` senza eccezioni e viene registrata come "nessuna programmazione osservata" | Stato: DONE
- 17. Altri ripieghi CineMap per siti ufficiali risultati illeggibili | files: `scraper/scraper/config.py`, una scheda per sala | done: ogni ripiego ha la prova del fallimento ufficiale e la data; nessun ripiego preventivo | Stato: DONE
- 18. Integrazione nella run: import e istanze in `main.py`, classi in `test_main_exit.py` con `fresh_sources` atteso, conteggio in `test_maps_place_url.py`, endpoint in `healthcheck.py` (UA del progetto per le fonti nuove), `CINEMA_ORDER` in `report.py` derivato da `CINEMA_LOCATIONS` | files: `scraper/scraper/main.py`, `scraper/tests/test_main_exit.py`, `scraper/tests/test_maps_place_url.py`, `scraper/healthcheck.py`, `scraper/report.py` | done: `make test-scraper` verde; nessuna classe nuova sfugge al monkeypatch dei test; healthcheck copre ogni fonte primaria o il suo ripiego; `python -c "import scraper.main"` riesce | Stato: DONE
- 19. Gate V — una run live completa, una volta sola, autorizzata dal piano | files: `scraper/output/films.json`, `scraper/output/showings.json`, `scraper/output/movies.json`, `scraper/output/cinemas.json` | done: `cinemas.json` contiene tutte le sale ✅ del registro; ognuna ha film **oppure** "nessuna programmazione osservata" documentata; `errors.json` senza errori sistemici nuovi; `validate_output.py` pulito; `make health-sources` senza fonti mute | Stato: DONE
- 20. Seed, API e app con gli output del Gate V: seed su DB temporaneo, export web e filtro per sala; aggiornare il testo della checklist | files: `scripts/check-app-web.sh` | done: `make test` verde; seed su DB temporaneo → tutte le sale del registro; `npx expo export --platform web`; filtro con tutte le sale e nessuna schermata vuota; nessun codice app nuovo | Stato: DONE
- 21. Chiusura: registro e schede allineati (tutte ✅, incerte chiuse, ondate riscritte), conteggi "8 sale" e test aggiornati, diario, problemi aperti, gate finali, push su `origin/main` | files: `docs/scraper/copertura.md`, `docs/scraper/connettori/README.md`, `docs/scraper/architecture.md`, `docs/panoramica.md`, `docs/app/overview.md`, `docs/backend/api.md`, `README.md`, `scraper/README.md`, `AGENTS.md`, `docs/development.md`, `docs/development-windows.md`, `docs/index.md`, `docs/stato-e-diario.md`, `docs/problemi-aperti.md` | done: un lettore di `docs/index.md` capisce quante sale si coprono oggi (riga `connettori/*.md` aggiornata); ogni documento vivo ha `> Verificato su <sha> (<data>).`; `make lint`, `make test`, `make test-scraper`, `make deploy-test`, `make check-console`, `make check-app-web` verdi; nessun segreto/`output` spurio nel commit; `main` = `origin/main` | Stato: DONE
- 22. Connettore Cinema Teatro Astra (San Giustino), entrato nel perimetro al passo 1 | files: `scraper/scraper/connectors/cinema_astra_san_giustino.py`, `scraper/tests/test_cinema_astra_san_giustino.py`, `scraper/tests/fixtures/astra_san_giustino_*.html`, `docs/scraper/connettori/cinema-astra-san-giustino.md` | done: fixture reale della pagina `Programmazione`; test su film/date/orari; `scrape()` non solleva e riporta gli errori in `ScrapeResult.errors` | Stato: DONE
- 23. Connettore Sala Cinema Ed Lewis (Montone), entrato nel perimetro al passo 1 | files: `scraper/scraper/connectors/cinema_ed_lewis.py`, `scraper/tests/test_cinema_ed_lewis.py`, `scraper/tests/fixtures/ed_lewis_*.html`, `docs/scraper/connettori/cinema-ed-lewis.md` | done: fixture reale dell'elenco eventi del Comune; il connettore tiene solo gli eventi «Ed Lewis»/cinema, scarta le date fuori finestra e una settimana senza eventi produce `[]` senza eccezioni; la scheda dichiara la fragilità della fonte | Stato: DONE

## Criteri di giudizio di una sala

| Esito | Quando | Dove si scrive |
|---|---|---|
| ✅ | Connettore + test a fixture + almeno una run con dati nella settimana di verifica | riga in `copertura.md`, scheda in `connettori/` |
| ✅ con nota | Fonte leggibile ma senza programmazione nella settimana: connettore pronto, zero film attesi | riga con "nessuna programmazione osservata (data)" |
| ✅ indiretta | Sito ufficiale irraggiungibile/illeggibile dopo un tentativo documentato; CineMap usato come ripiego | riga e scheda con "fonte indiretta CineMap" e la prova del fallimento |
| 🟠 | Fonte nota ma non ancora implementabile (né sito né CineMap leggibili) | riga con tecnica e prossimo passo |
| ⛔ | Sala chiusa, non cinematografica o fuori Umbria, con prova da almeno due fonti | riga in "Escluse con motivazione" |

Regole: nessun orario inventato, nessuna data fuori dalla finestra `get_week_dates`, nessun
accesso fuori dalla programmazione pubblica. Un errore di rete non è un ⛔.

## Lanes

- **lane A — schema.org** (passi 3-4): Esperia e Nido dell'Aquila. File disgiunti; entrambi
  riusano `SchemaOrgExtractor`. Consegna connettore, test, fixture, scheda.
- **lane B — cinegatti** (passo 6): Méliès + Sant'Angelo, un connettore parametrizzato. File
  disgiunti.
- **lane C — clarici** (passo 7): Politeama + Supercinema, un connettore parametrizzato. File
  disgiunti.
- **lane D1 — individuali 1** (passi 8-10): Astra Gubbio, Caporali, Sala Frau.
- **lane D2 — individuali 2** (passi 11-13): Pegasus, Monicelli, Don Bosco.
- **lane D3 — CineMap e Orvieto** (passi 14-16): Multisala Corso, Lucioli, Carpine.
- **lane E — ingressi dal passo 1** (passi 22-23): Cinema Teatro Astra di San Giustino, Sala
  Ed Lewis di Montone.
- **padre**: passi 0-2 (contratto, ricognizione, `config.py`), integrazione di ogni ondata
  (`main.py`, riga in `copertura.md`, commit), passi 17-21 (integrazione, Gate V, seed/app,
  chiusura). Unico proprietario di `config.py`, `main.py`, `copertura.md` e dei test condivisi.
- **shared**: `scraper/scraper/config.py` (scritto prima delle lane), `scraper/scraper/main.py`,
  `scraper/tests/test_main_exit.py`, `scraper/tests/test_maps_place_url.py`,
  `scraper/healthcheck.py`, `scraper/report.py`, `docs/scraper/copertura.md`,
  `scripts/check-app-web.sh`, i documenti di chiusura.
- Regola: nessuna lane tocca `config.py` o `copertura.md`; ogni lane scrive solo i propri file.
  Il padre integra e committa a fine ondata, poi lancia la successiva.

## Prompt equivalente

```text
Esegui docs/briefs/copertura-sale-umbria/plan.md dal primo passo con Stato: TODO.
Leggi prima plan-brief.md. Rispetta i limiti delle richieste live (una GET per pagina,
1 req/s per host, UA del progetto, nessun loop). Non committare scraper/output/_prod_films_audit.json,
snapshot o script temporanei. Esegui make scrape una sola volta, nel passo 19.
```

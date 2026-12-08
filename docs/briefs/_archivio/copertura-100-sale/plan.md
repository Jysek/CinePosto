# Piano — Chiusura al 100% dell'inventario delle sale umbre

> Verificato su `main` (`aeb835f`) il `2026-12-01`. Classe `L`, stile `full`.
> Contratto e decisioni: [`plan-brief.md`](plan-brief.md). Origine: richiesta utente del
> 2026-12-01 («piano che copra tutte le sale dei cinema in Umbria, verificando se
> `copertura.md` ne manca qualcuna»).

## How to resume

Entry point: `/exec docs/briefs/copertura-100-sale/plan.md auto`.
`auto` = `parallel` solo per le lane dei connettori (una sala nuova = una lane, file disgiunti);
tutto il resto è `single` (ricognizione, registro, integrazione, Gate V, chiusura).

- Blocco 0 = commit di contratto e piano. Nessun figlio parte prima che quel commit esista.
- Stato dei passi: `Select-String -Path docs\briefs\copertura-100-sale\plan.md -Pattern '\| Stato: TODO'`.
- Gate del repo: `make lint`, `make test`, `make test-scraper`, `make deploy-test`,
  `make check-console`; `make check-app-web` nel passo 10.
- Docker opzionale: fallback nativo da `scraper/` (`python -m pytest tests/ -q`,
  `python -m ruff check scraper/ tests/`).
- Richieste live: autorizzate e limitate ai passi 1-3 (una GET per pagina candidata, 1 req/s per
  host, `robots.txt` consultato, UA `CinePosto/1.0 (+https://github.com/Jysek/CinePosto;
  55837328+Jysek@users.noreply.github.com)`, nessun loop) e al passo 9 (una sola run completa).
- Trappola: Overpass era in errore il 2026-11-30. Due tentativi con mirror; se ancora giù si
  dichiara OSM non disponibile e si chiude con le altre fonti (la voce in `problemi-aperti.md`
  si aggiorna, non si duplica).
- Trappola: il filtro per comune è la parte lunga. Una ricerca per comune, esito scritto subito;
  non si torna due volte sullo stesso comune.
- Trappola: The Space risponde `403` Cloudflare dagli IP datacenter; da rete residenziale `200`.
  Il ripiego CineMap resta dichiarato.
- Trappola: CineMap scrive `startDate` in UTC (`Z`); `scrape_cinemap` converte già in Europe/Rome.
- Primo blocco da eseguire: passo 1.

## Obiettivo

Chiudere l'inventario: **92 comuni con una verifica scritta**, 4 voci non implementabili chiuse
con prova, arene fuori perimetro con una regola stagionale esplicita, e ogni sala nuova con fonte
leggibile integrata nello stesso ciclo. Esito ammesso: «nessuna sala nuova» — ma con la prova,
comune per comune, che non ce ne sono.

## Stato di partenza

| Cosa | Oggi |
|---|---|
| Sale permanenti nel registro | 25, tutte implementate |
| Istanze reali in `main.py` | 25 (26 connettori, 3 parametrizzati) |
| Voci non implementabili | 4 (Assisi/Monte Frumentario, Cascia, Norcia/Carovana, Eden) |
| Voci escluse con motivazione | 9 |
| Comuni senza sala nota | 75 su 92, mai spuntati uno per uno |
| Terza fonte indipendente (OSM) | non interrogabile il 2026-11-30 |
| Drift documentale aperto | `README.md` dice «8 su 30 sale note» |

## Passi

- 0. Commit di contratto e piano | files: `docs/briefs/copertura-100-sale/plan-brief.md`, `docs/briefs/copertura-100-sale/plan.md`, `docs/problemi-aperti.md` (nota «rimandato» sui due debiti di fonte) | done: commit atomico su `main`, albero pulito salvo `scraper/output/_prod_films_audit.json` non tracciato, nessun codice toccato | Stato: DONE (`8c7dd44`)
- 1. Ricognizione dai registri pubblici: CineMap (sitemap e schede cinema), ANEC Umbria, elenco MiC delle sale storiche attive, beneficiari MiC del Piano di potenziamento sale, OSM/Overpass con due tentativi; per ogni fonte URL, data, esito HTTP e numero di sale; tabella di confronto fra l'unione delle fonti e il registro | files: `docs/scraper/copertura.md`, `docs/problemi-aperti.md` (solo se OSM resta giù) | done: ogni fonte ha la sua riga con prova; ogni sala dell'unione è mappata a una riga del registro o a un candidato con nome, comune e fonte; il conteggio delle fonti non contraddice il riepilogo | Stato: DONE (`b27f93f`)
- 2. Spunta dei 75 comuni senza sala nota, uno per uno (sito del Comune, Google Maps, elenchi provinciali, rassegna stampa locale), con esito scritto subito; se emerge una sala, entra nella tabella dei candidati del passo 1 | files: `docs/scraper/copertura.md` | done: tabella dei 92 comuni con fonte, data ed esito; zero comuni senza verifica; i candidati sono elencati con la prossima azione | Stato: DONE (`d6524e6`)
- 3. Chiusura delle 4 voci non implementabili: verifica del sito ufficiale (incluso `cinemaeden.it` da confermare) e, senza sito, chiusura con prova datata «non implementabile»; una sala con sito leggibile passa ai passi 4-8 | files: `docs/scraper/copertura.md`, `docs/problemi-aperti.md` (solo per una fonte che sparisce) | done: ogni voce ha esito definitivo con prova; nessuna voce resta «da verificare» | Stato: DONE (`d6524e6`)
- 4. Perimetro e regola stagionale: riscrittura della sezione perimetro del registro (sale permanenti; arene con scope dedicato aperto 30 giorni prima dell'apertura), riepilogo e conteggi coerenti con i passi 1-3 | files: `docs/scraper/copertura.md` | done: un lettore capisce cosa è coperto, cosa è escluso e quando tornano le arene; i contatori tornano con la tabella | Stato: DONE (`98bb5d6`)
- 5. (condizionale) Anagrafica delle sale nuove che entrano: blocchi in `config.py` (nome, slug, URL, eventuale ripiego CineMap) e voci in `CINEMA_LOCATIONS` (indirizzo, città, `lat`/`lon`, `website`, `maps_place_url` verificata su Google Maps) | files: `scraper/scraper/config.py`, `scraper/tests/test_maps_place_url.py` | done: una voce per ogni sala nuova; `python -c "from scraper.config import CINEMA_LOCATIONS; print(len(CINEMA_LOCATIONS))"` uguale al numero di sale del registro; ogni place URL punta al luogo giusto. Nessuna sala nuova: `N/A` | Stato: DONE (`fc7b5b2`)
- 6. (condizionale) Un connettore per sala nuova: sito ufficiale prima; CineMap solo come ripiego dichiarato se il sito non esiste o non è leggibile dopo un tentativo documentato | files: un connettore, un test, una fixture e una scheda per sala | done: fixture reale, test che descrive film/date/orari attesi, nessuna classe CSS del tema nel parser, errori non fatali in `ScrapeResult.errors`, scheda con la tecnica e l'insidia del sito. Nessuna sala nuova: `N/A` | Stato: DONE (`827aae6`)
- 7. (condizionale) Integrazione nella run: import e istanze in `main.py`, classi in `test_main_exit.py` con `fresh_sources` atteso, conteggio in `test_maps_place_url.py`, endpoint in `healthcheck.py`, ordine in `report.py` derivato da `CINEMA_LOCATIONS` | files: `scraper/scraper/main.py`, `scraper/tests/test_main_exit.py`, `scraper/tests/test_maps_place_url.py`, `scraper/healthcheck.py`, `scraper/report.py` | done: `make test-scraper` verde; `python -c "import scraper.main"` riesce; ogni fonte nuova è controllata. Nessuna sala nuova: `N/A` | Stato: DONE (`2a8dcce`)
- 8. (condizionale) Fixture e test dei connettori esistenti restano invariati: nessuna riscrittura dei campioni di San Giustino e Ed Lewis (rimandati, Q7) | files: — | done: nessun file toccato. Sempre `N/A` salvo una sala nuova: `N/A` | Stato: DONE (nessun file toccato per San Giustino e Ed Lewis)
- 9. Gate V: una run live completa, una volta sola | files: `scraper/output/films.json`, `scraper/output/showings.json`, `scraper/output/movies.json`, `scraper/output/cinemas.json` | done: `cinemas.json` contiene tutte le sale del registro; ognuna ha film oppure «nessuna programmazione osservata» documentata; `errors.json` senza errori sistemici nuovi; `validate_output.py` pulito; `make health-sources` senza fonti mute | Stato: DONE (`347b4a1`)
- 10. Seed, API e app con gli output del Gate V: seed su DB temporaneo, export web, filtro per sala; nessun codice app nuovo previsto | files: `scripts/check-app-web.sh` | done: `make test` verde; seed su DB temporaneo con tutte le sale; `npx expo export --platform web` pulito; il filtro elenca tutte le sale e nessuna schermata resta vuota | Stato: DONE (nessun file toccato)
- 11. Chiusura documentale: registro, schede connettore, conteggi e testi allineati; corretto il drift `README.md` («8 su 30»); voce OSM cancellata se risolta; debiti San Giustino/Ed Lewis annotati come rimandati; riga di diario | files: `docs/scraper/copertura.md`, `docs/scraper/connettori/README.md`, `docs/scraper/architecture.md`, `docs/panoramica.md`, `docs/app/overview.md`, `docs/backend/api.md`, `docs/index.md`, `docs/development.md`, `docs/development-windows.md`, `docs/stato-e-diario.md`, `docs/problemi-aperti.md`, `README.md`, `scraper/README.md`, `AGENTS.md` | done: ogni documento vivo ha `> Verificato su <sha> (<data>).`; i conteggi di test e sale tornano in tutti i file citati; `docs/index.md` descrive il registro aggiornato; la riga di diario esiste | Stato: DONE (`5911d3e`)
- 12. Push su `origin/main` a gate verdi e albero pulito | files: — | done: `make lint`, `make test`, `make test-scraper`, `make deploy-test`, `make check-console`, `make check-app-web` verdi; CI verde; `main` = `origin/main`; nessun segreto, `.db`, cache o snapshot nel commit | Stato: DONE (`6eb0063`, CI verde)

## Criteri di giudizio di una sala

| Esito | Quando | Dove si scrive |
|---|---|---|
| Implementata | Sito ufficiale leggibile, oppure CineMap come ripiego dichiarato perché il sito manca o non è leggibile | riga nel registro, connettore + scheda |
| Implementata, senza programmazione | Fonte leggibile ma settimana senza eventi: connettore pronto, zero film attesi | riga con «nessuna programmazione osservata (data)» |
| Non implementabile | Nessun sito ufficiale e nessuna programmazione su CineMap; resta documentata con la prova | riga del registro con URL tentati e data |
| Esclusa | Sala chiusa, non cinematografica o fuori Umbria, con prova da almeno due fonti | sezione «Escluse con motivazione» |

Regole: nessun orario inventato, nessuna data fuori dalla finestra `get_week_dates`, nessun
accesso fuori dalla programmazione pubblica. Un errore di rete non è un'esclusione.

## Lanes

- **Una lane per sala nuova** (passo 6), solo se il passo 3 o il passo 2 produce candidati con
  fonte leggibile: un `worker` per sala, con connettore + test + fixture + scheda. File disgiunti.
- **Una lane per famiglie di sale nuove** che condividono la piattaforma (stesso CMS, stesso
  schema.org, stesso ripiego CineMap): un solo connettore parametrizzato, come per CineGatti e
  Clarici.
- **padre**: passi 0-5, 7, 9-12 e l'integrazione di ogni lane al confine d'onda. Unico
  proprietario di `config.py`, `main.py`, `copertura.md`, `healthcheck.py`, `report.py`.
- **shared**: `scraper/scraper/config.py` (scritto prima delle lane), `scraper/scraper/main.py`,
  `scraper/tests/test_main_exit.py`, `scraper/tests/test_maps_place_url.py`,
  `scraper/healthcheck.py`, `scraper/report.py`, `docs/scraper/copertura.md`,
  `scripts/check-app-web.sh`, i documenti di chiusura.
- Regola: nessuna lane tocca i file shared; ogni lane scrive solo i propri. Se il passo 1-3 non
  trova sale nuove, le lane non esistono e tutto il piano è `single`.

## Prompt equivalente

```text
Esegui docs/briefs/copertura-100-sale/plan.md dal primo passo con Stato: TODO.
Leggi prima plan-brief.md. Rispetta i limiti delle richieste live (una GET per pagina,
1 req/s per host, UA del progetto, robots.txt, nessun loop). Esegui make scrape una sola
volta, nel passo 9. Non committare scraper/output/_prod_films_audit.json, snapshot o script
temporanei.
```

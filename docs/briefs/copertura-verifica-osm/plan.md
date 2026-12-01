# Piano — Doppio check dell'inventario sale umbre (OSM + MiC giugno 2026)

> Verificato su `main` (`736ba7b`) il `2026-12-01`. Classe `M`, stile `full`.
> Contratto e decisioni: [`plan-brief.md`](plan-brief.md). Origine: richiesta utente del
> `2026-12-01` («piano che copra tutte le sale dei cinema in Umbria; non sono sicuro che
> `copertura.md` le copra tutte; rifai anche il vecchio piano per un doppio check»).

## How to resume

Entry point: `/exec docs/briefs/copertura-verifica-osm/plan.md single`.

- Blocco 0 = commit di contratto e piano. Nessun altro passo parte prima.
- Stato dei passi: `Select-String -Path docs\briefs\copertura-verifica-osm\plan.md -Pattern 'Stato:[ ]TODO'`
  (bash: `grep -E 'Stato: +TODO' docs/briefs/copertura-verifica-osm/plan.md`).
- Gate: `make lint`, `make test`, `make test-scraper`, `make deploy-test`,
  `make check-console`; `make check-app-web` nel passo 8.
- Docker opzionale: fallback nativo da `scraper/` (`python -m pytest tests/ -q`,
  `python -m ruff check scraper/ tests/`).
- OSM: usare `https://maps.mail.ru/osm/tools/overpass/api/interpreter` con due tentativi
  massimi, UA del progetto, 1 req/s, nessun loop; se cade, dichiarare «OSM non disponibile»
  e proseguire con le altre fonti.
- La run live è **una sola**, nel passo 7, oggi come eccezione esplicita: non rilanciarla.
- Non committare `scraper/output/_prod_films_audit.json`, snapshot o script temporanei.
- Primo blocco da eseguire: passo 1.

## Obiettivo

Rifare la verifica del ciclo precedente con prove nuove e indipendenti, aggiornare la
fonte MiC a giugno 2026 e riconciliare OSM con il registro. Esito ammesso: «nessuna sala
nuova» con la tabella che lo dimostra; se emerge una sala con fonte leggibile, entra nello
stesso ciclo.

## Stato di partenza

| Cosa | Oggi |
|---|---|
| Sale permanenti nel registro | 26, tutte implementate |
| Comuni spuntati | 92 (19 con sala, 73 senza) |
| Voci non implementabili con prova | 3 + Palazzo del Frumentario (non è una sala) |
| Escluse con motivazione | 11 |
| Arene fuori perimetro | 12 |
| Piano precedente `copertura-100-sale` | tutto `DONE` |
| OSM | raggiungibile via `maps.mail.ru`; 47 elementi, 24 in Umbria |
| Fonte MiC usata dal registro | 6° aggiornamento 3/11/2025 (da aggiornare a giugno 2026) |
| Run live di oggi | già una in produzione; la seconda è un'eccezione autorizzata |

## Passi

- 0. Commit di contratto e piano | files: `docs/briefs/copertura-verifica-osm/plan-brief.md`, `docs/briefs/copertura-verifica-osm/plan.md` | done: commit atomico su `main`, `git status --porcelain` pulito salvo `scraper/output/_prod_films_audit.json` non tracciato, nessun codice toccato | Stato: DONE
- 1. Doppio check CineMap: sitemap e schede cinema umbre con una GET per pagina e UA del progetto; confronto con le 26 sale del registro; scrivere la riga nella sezione «Doppio check 2026-12-01» | files: `docs/scraper/copertura.md` | done: la riga riporta URL, data, esito HTTP e numero di sale; il conteggio non contraddice il registro; ogni differenza è spiegata | Stato: DONE
- 2. Doppio check ANEC e aggiornamento MiC: una GET alla sitemap ANEC; sostituire la riga MiC con l'elenco **giugno 2026** (`Elenco-Sale-Storiche-Attive_06-26.pdf`, 19 pagine, 21 righe `11-UMBRIA`) e annotare le 2 arene | files: `docs/scraper/copertura.md` | done: la tabella cita il PDF giugno 2026 con data e 21 righe; 19 permanenti tutte in registro; 2 arene marcate fuori perimetro | Stato: DONE
- 3. Query OSM una tantum su `maps.mail.ru` (fallback `overpass-api.de`) per nodi+way+relation `amenity=cinema` in Umbria; registrare endpoint, data, tentativi ed esito | files: `docs/scraper/copertura.md` | done: la sezione OSM riporta endpoint, data e numero di elementi; se tutti gli endpoint falliscono, il passo chiude con «OSM non disponibile» datato e la voce resta in `problemi-aperti.md` | Stato: DONE
- 4. Riconciliare OSM: tabella elemento → riga del registro / escluso / non implementabile / candidato; nominare le 5 sale del registro assenti da OSM (Esperia, Nido dell'Aquila, Don Bosco, Carpine, Ridotto) e il nome OSM «Cinema Corso» = Multisala Corso di Orvieto | files: `docs/scraper/copertura.md` | done: 24 elementi umbri mappati (21 registro + Pavone + Cascia + Eden), zero «da verificare»; nessun candidato nuovo, oppure candidato annotato con nome, comune e fonte | Stato: DONE
- 5. Riverifica delle 4 voci non implementabili e delle 2 arene del MiC giugno 2026: una GET al sito ufficiale dove esiste, esito datato; confermare Cascia cantiere, Impero di Norcia chiuso, Eden senza fonte, Palazzo del Frumentario non sala; arene fuori perimetro | files: `docs/scraper/copertura.md` | done: ogni voce ha esito definitivo datato; nessuna resta «da verificare»; nessun connettore scritto | Stato: DONE
- 6. (condizionale) Se il doppio check trova una sala nuova con fonte leggibile: costanti in `config.py`, voce in `CINEMA_LOCATIONS`, connettore + test + fixture, scheda in `docs/scraper/connettori/`, registrazione in `main.py`, controllo in `healthcheck.py`, ordine in `report.py`, test di conteggio in `test_maps_place_url.py` e `test_main_exit.py`. Nessuna sala nuova: `N/A` | files: `scraper/scraper/config.py`, `scraper/scraper/main.py`, `scraper/healthcheck.py`, `scraper/report.py`, `scraper/tests/test_main_exit.py`, `scraper/tests/test_maps_place_url.py`, `scraper/scraper/connectors/<slug>.py`, `scraper/tests/test_<slug>.py`, `scraper/tests/fixtures/<slug>.html`, `docs/scraper/connettori/<slug>.md` | done: `N/A` oppure `make test-scraper` verde, fixture reale, scheda con la tecnica, sala nel healthcheck e nel filtro dell'app | Stato: TODO
- 7. Run live del 2026-12-01, una sola volta ed eccezione esplicita alla regola una-run-al-giorno: `make scrape`; registrare cinema, film, spettacoli, errori e sale senza programmazione; `validate_output.py` e `make health-sources` | files: `scraper/output/films.json`, `scraper/output/showings.json`, `scraper/output/movies.json`, `scraper/output/cinemas.json` | done: la run è eseguita una volta con data e ora reali; i conteggi sono nel diario; `errors.json` assente o senza errori sistemici; `validate_output.py` pulito; nessuna fonte muta nuova oltre le sale già note | Stato: TODO
- 8. Seed e app con gli output della run: seed su DB temporaneo, `npx expo export --platform web`, filtro per sala; `make test` verde | files: `scripts/check-app-web.sh` (solo se il controllo va aggiornato) | done: seed con 26 cinema; export pulito; il filtro elenca tutte le sale e nessuna schermata resta vuota | Stato: TODO
- 9. Chiusura documentale: sezione «Doppio check 2026-12-01», riepilogo e intestazioni allineati; voce OSM cancellata da `problemi-aperti.md` se risolta; riga di diario con l'eccezione della run e l'esito; conteggi in `README.md`/`AGENTS.md` solo se cambiano | files: `docs/scraper/copertura.md`, `docs/problemi-aperti.md`, `docs/stato-e-diario.md`, `docs/index.md` (solo se cambia il riepilogo), `README.md` (solo se cambiano i conteggi), `AGENTS.md` (solo se cambiano i conteggi) | done: ogni documento vivo ha `> Verificato su <sha> (<data>).`; la voce OSM è sparita se risolta; la riga di diario nomina l'eccezione; nessun conteggio vecchio | Stato: TODO
- 10. Gate e push: `make lint`, `make test`, `make test-scraper`, `make deploy-test`, `make check-console`, `make check-app-web`; CI verde; push su `origin/main` | files: — | done: tutti i gate verdi; CI verde; `main` = `origin/main`; nessun segreto, `.db`, cache o file non tracciato nel commit | Stato: TODO

## Criteri di giudizio di una sala

| Esito | Quando | Dove si scrive |
|---|---|---|
| Implementata | Fonte leggibile (sito ufficiale o CineMap dichiarato) | riga del registro, connettore + scheda |
| Implementata, senza programmazione | Fonte leggibile ma settimana senza eventi | riga con «nessuna programmazione osservata (data)» |
| Non implementabile | Nessun sito ufficiale e nessuna programmazione su CineMap | riga con URL tentati e data |
| Esclusa | Sala chiusa, non cinematografica o fuori Umbria, con prova da almeno due fonti | sezione «Escluse con motivazione» |

Regole: un errore di rete non è un'esclusione; la presenza in OSM non prova che la sala sia
attiva (Pavone, Eden e Cascia sono taggate ma chiuse/non attive); nessun orario inventato.

## Lanes

Nessuna lane: tutto `single`. I file sono condivisi (`copertura.md`, `problemi-aperti.md`,
`stato-e-diario.md`) e il lavoro è documentale; il passo 6, se scatta, è comunque un solo
`worker` sulla sala nuova. Non esistono file disgiunti da parallelizzare.

## Prompt equivalente

```text
Esegui docs/briefs/copertura-verifica-osm/plan.md dal primo passo non ancora concluso.
Leggi prima plan-brief.md. Non riaprire le decisioni chiuse.
OSM: usa https://maps.mail.ru/osm/tools/overpass/api/interpreter, massimo due tentativi,
UA del progetto, 1 req/s, nessun loop; se cade, dichiara «OSM non disponibile».
La run live è una sola, nel passo 7, oggi come eccezione autorizzata: non rilanciarla.
Non committare scraper/output/_prod_films_audit.json, snapshot o script temporanei.
Non toccare i materiali d'esame, i brief storici e i file .env. Niente push --force,
niente push su upstream.
```
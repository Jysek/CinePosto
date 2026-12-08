# Piano - Registro nazionale delle sale

> Verificato su main (`d82b111`) il `2026-12-08`. Classe L, stile full.
> Contratto e decisioni: [plan-brief.md](plan-brief.md). Origine: richiesta utente del `2026-12-08`.

## How to resume

1. **Entry point**: `/exec docs/briefs/v1-registro-sale/plan.md single`. Le lane condividono lo
   script di ingest: in parallelo si sporcherebbero.
2. **Stato**: `grep '| Stato: TODO' docs/briefs/v1-registro-sale/plan.md`.
3. **Gate**: `make lint` (ruff su `scraper/` e `tests/`), `make test-scraper`. Il backend non è
   coinvolto: `make test` è `N/A`. Nessuna run live di scraping.
4. **Trappole**: Overpass va interrogato una regione alla volta e con cache su
   `scraper/data/raw/`; senza rete i passi 1-4 usano la cache e restano eseguibili. Il file
   grezzo MiC può essere grande: non committarlo se supera 5 MB, committa il normalizzato.
5. **Limiti**: se il dataset MiC non è raggiungibile, il registro parte da OSM (solo `amenity=cinema`)
   e lo dichiara con `source: osm`; il ciclo non si blocca.
6. **Primo blocco**: passo 1.

## Regole di blocco

Un bug reale ferma il ciclo. Un passo si chiude `DONE` solo con gate verde e nessun P0/P1 aperto;
un bug trovato durante il lavoro si corregge **prima** di passare al passo successivo, con un test
di regressione che senza il fix fallisce. Ogni componente nuovo o modificato ha il suo test
automatico: senza test il passo è rosso. Regole complete e tabella per area: `AGENTS.md`
§Regola di blocco e §Test obbligatorio per componente.

## Passi

- 0. Committare brief e piano | files: `docs/briefs/v1-registro-sale/plan-brief.md`, `docs/briefs/v1-registro-sale/plan.md` | done: `git log -1 --name-only` elenca i due file | Stato: DONE
- 1. Individuare il dataset dell'anagrafica sale cinematografiche su dati.gov.it, salvarne una copia in `scraper/data/raw/` e registrare URL, licenza e data di accesso in `docs/scraper/copertura.md` | files: `scraper/data/raw/mic-sale.*`, `docs/scraper/copertura.md` | done: esiste un file in `scraper/data/raw/` e `grep -c "dati.gov.it\|licenza" docs/scraper/copertura.md` ≥ 2 | Stato: TODO
- 2. Scrivere lo scheletro di `scraper/tools/ingest_cinemas.py`: legge il grezzo MiC, normalizza i campi dello schema, scrive `scraper/data/cinemas_master.json` | files: `scraper/tools/ingest_cinemas.py`, `scraper/data/cinemas_master.json` | done: `python -m scraper.tools.ingest_cinemas --source mic` esce 0 e il JSON è valido | Stato: TODO
- 3. Aggiungere l'arricchimento OSM via Overpass, una regione alla volta, con cache su disco | files: `scraper/tools/ingest_cinemas.py`, `scraper/data/raw/osm-*.json` | done: `python -m scraper.tools.ingest_cinemas --source osm --region Umbria` non fa richieste se la cache esiste | Stato: TODO
- 4. Fondere MiC e OSM: dedup per nome normalizzato + città + distanza < 150 m, campi `mic_id` e `osm_id` | files: `scraper/tools/ingest_cinemas.py` | done: nessuna coppia di voci ha stessa città e distanza < 150 m e nome identico | Stato: TODO
- 5. Classificare ogni sala con `status` (`covered`, `pending`, `excluded`, `seasonal`) e `source`; le 26 attuali diventano `covered` | files: `scraper/data/cinemas_master.json`, `scraper/tools/ingest_cinemas.py` | done: nel JSON il conteggio di `covered` è 26 e nessuna voce ha `status` vuoto | Stato: TODO
- 6. Test dello schema e dei conteggi: campi obbligatori, venti regioni, nessuna coordinata nulla, nessuno slug duplicato | files: `scraper/tests/test_registry.py` | done: `make test-scraper` verde con i nuovi test | Stato: TODO
- 7. Test di regressione sulle 26 sale attuali: slug, nome, città e coordinate entro 50 m da `CINEMA_LOCATIONS` | files: `scraper/tests/test_registry.py` | done: il test nomina tutte e 26 e passa | Stato: TODO
- 8. Comando di validazione: `python -m scraper.tools.ingest_cinemas --check` esce 1 se il registro è incoerente | files: `scraper/tools/ingest_cinemas.py` | done: con una voce rotta a mano il comando esce 1 e dice quale | Stato: TODO
- 9. Riscrivere `docs/scraper/copertura.md`: tabella per regione con totale, coperte, in attesa, escluse, e la regola di espansione | files: `docs/scraper/copertura.md` | done: la tabella ha 20 righe e i numeri tornano con il JSON | Stato: TODO
- 10. Documentare il registro in `docs/scraper/architecture.md` e linkarlo dall'indice | files: `docs/scraper/architecture.md`, `docs/index.md` | done: `grep -c "cinemas_master" docs/scraper/architecture.md docs/index.md` ≥ 2 | Stato: TODO
- 11. Riga di diario e gate finale | files: `docs/stato-e-diario.md` | done: `make lint` e `make test-scraper` verdi, diario aggiornato | Stato: TODO

## Criteri di giudizio

- **Sala senza coordinate**: non entra nel registro, resta in `scraper/data/raw/` e si annota in
  `docs/scraper/copertura.md` come "da verificare". Mai coordinate inventate.
- **Sala chiusa**: `excluded` con nota e data, non cancellata.
- **Duplicato dubbio**: resta `pending` con nota, non si fonde a caso.
- **Fonte non raggiungibile**: il registro usa ciò che ha e lo dichiara in `source`; il ciclo non
  si blocca, il documento dice cosa manca.

## Lanes

Nessuna lane: il ciclo è monolitico sullo stesso script e sullo stesso file dati. Tutto `single`.
`shared`: `docs/scraper/copertura.md` e `docs/index.md`, scritti solo nell'ultima parte (passi 9-11).

## Prompt equivalente

```text
Esegui docs/briefs/v1-registro-sale/plan.md in modalità single.
Leggi il brief: le decisioni sono chiuse (MiC + OSM, status espliciti, 26 slug invariati).
Non lanciare scraping sui siti dei cinema: questo ciclo non li tocca.
Overpass: una regione alla volta, con cache in scraper/data/raw/, nessun loop.
Gate: make lint e make test-scraper. Il backend è N/A.
Non committare file grezzi oltre 5 MB: committa il normalizzato e dichiara la fonte.
Aggiorna docs/scraper/copertura.md con i numeri veri, non stimati.
```

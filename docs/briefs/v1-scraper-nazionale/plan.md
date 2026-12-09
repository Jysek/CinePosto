# Piano - Scraper alla scala nazionale

> Verificato su main (`d82b111`) il `2026-12-08`. Classe L, stile full.
> Contratto e decisioni: [plan-brief.md](plan-brief.md). Origine: richiesta utente del `2026-12-08`.

## How to resume

1. **Entry point**: `/exec docs/briefs/v1-scraper-nazionale/plan.md auto`. La lane connettori
   scrive classi nuove; la lane registro le collega. Il collegamento è un passo di integrazione,
   non un lavoro parallelo.
2. **Stato**: `grep '| Stato: TODO' docs/briefs/v1-scraper-nazionale/plan.md`.
3. **Gate**: `make lint`, `make test-scraper`. `make deploy-test` solo se si tocca
   `deploy/fly_entrypoint.py` (in questo ciclo non si tocca). `make canary` è **live**: si lancia
   solo su richiesta esplicita, una volta.
4. **Trappole**: i test usano fixture, non rete. Se un passo richiede una GET reale, va eseguita
   una volta, con User-Agent reale e 1 req/s, e il risultato salvato come fixture. Non eseguire
   la run completa `make scrape` in questo ciclo.
5. **Limiti**: se una piattaforma risponde 403 o richiede login, resta `pending` nel documento
   delle piattaforme e non si scrive il connettore. Non si aggirano protezioni.
6. **Primo blocco**: passo 1.

## Regole di blocco

Un bug reale ferma il ciclo. Un passo si chiude `DONE` solo con gate verde e nessun P0/P1 aperto;
un bug trovato durante il lavoro si corregge **prima** di passare al passo successivo, con un test
di regressione che senza il fix fallisce. Ogni componente nuovo o modificato ha il suo test
automatico: senza test il passo è rosso. Regole complete e tabella per area: `AGENTS.md`
§Regola di blocco e §Test obbligatorio per componente.

## Passi

- 0. Committare brief e piano | files: `docs/briefs/v1-scraper-nazionale/plan-brief.md`, `docs/briefs/v1-scraper-nazionale/plan.md` | done: `git log -1 --name-only` elenca i due file | Stato: DONE
- 1. Creare `registry.py`: legge `scraper/data/cinemas_master.json`, espone `covered_cinemas()`, `connectors_for(region|chain)`, e la mappa classe → slug | files: `scraper/scraper/registry.py` | done: `python -c "from scraper.registry import covered_cinemas; print(len(covered_cinemas()))"` stampa 26 | Stato: DONE
- 2. Derivare `CINEMA_LOCATIONS` dal registro, lasciando il dizionario attuale come fallback finché tutte le 26 non sono nel file | files: `scraper/scraper/config.py`, `scraper/scraper/registry.py` | done: le 26 sale hanno gli stessi valori di oggi (test di regressione del ciclo registro ancora verde) | Stato: DONE
- 3. Sostituire la lista di 26 istanze in `main.py` con l'iterazione sul registro; conservare ordine e log per sala | files: `scraper/scraper/main.py` | done: `python -m scraper.main --list` elenca 26 sale e `--once` senza rete produce lo stesso numero di risultati di oggi | Stato: DONE
- 4. Aggiungere `--only-region`, `--only-chain`, `--budget-seconds`: uscita pulita, risultati parziali scritti, motivo nel log | files: `scraper/scraper/main.py` | done: con `--budget-seconds 1` il processo esce 0 e scrive `output/.run/` con lo stato | Stato: DONE
- 5. Checkpoint per connettore: ogni connettore scrive il proprio risultato appena finisce, così una run interrotta non perde tutto | files: `scraper/scraper/main.py`, `scraper/scraper/registry.py` | done: interrompendo a metà, una seconda run riparte dalle sale mancanti | Stato: DONE
- 6. Rate limit per host: 1 richiesta al secondo condivisa tra connettori che puntano allo stesso dominio | files: `scraper/scraper/http.py` (o il modulo HTTP esistente), `scraper/tests/test_rate_limit.py` | done: un test con orologio finto dimostra l'attesa tra due richieste allo stesso host | Stato: DONE
- 7. Parametrizzare The Space su N sale del registro, con il ripiego CineMap per ciascuna | files: `scraper/scraper/connectors/thespace.py`, `scraper/tests/test_thespace_multi.py` | done: due sale diverse producono due `ScrapeResult` distinti con slug corretti | Stato: DONE
- 8. Parametrizzare UCI su N sale del registro | files: `scraper/scraper/connectors/uci.py`, `scraper/tests/test_uci_multi.py` | done: due cinema UCI producono spettacoli con `cinema_slug` diversi | Stato: DONE
- 9. Censimento delle piattaforme: su un campione di 50 sale del registro, una GET alla home, UA reale, 1 req/s; scrivere dominio, schema e quante sale condividono la piattaforma | files: `docs/scraper/piattaforme.md`, `scraper/data/platform_census.json` | done: il documento elenca le piattaforme ordinate per numero di sale, con la data del censimento | Stato: DONE
- 10. Connettore della piattaforma con più sale (la prima del censimento), con fixture committate e test di struttura | files: `scraper/scraper/connectors/platform_<nome>.py`, `scraper/tests/test_platform_<nome>.py`, `scraper/tests/fixtures/` | done: un test verde con almeno 3 sale e 5 film; `ruff check` pulito | Stato: DONE
- 11. Connettore della seconda piattaforma, stesso schema | files: `scraper/scraper/connectors/platform_<nome2>.py`, `scraper/tests/test_platform_<nome2>.py` | done: test verde e almeno 2 sale | Stato: DONE
- 12. Integrare i nuovi connettori nel registro (passo di proprietà della lane registro) e aggiornare il canarino perché copra tutte le sale coperte | files: `scraper/scraper/registry.py`, `scraper/scraper/canary.py` | done: `make test-scraper` verde e il canarino offline include le nuove sale | Stato: TODO
- 13. Schede connettore e architettura aggiornate, con la regola delle piattaforme | files: `docs/scraper/connettori/README.md`, `docs/scraper/architecture.md`, `docs/scraper/copertura.md` | done: ogni connettore nuovo ha la sua scheda con URL, tecnica, fixture e data di verifica | Stato: TODO
- 14. Diario e gate finale | files: `docs/stato-e-diario.md` | done: `make lint` e `make test-scraper` verdi, nessuna run live non autorizzata | Stato: TODO

## Criteri di giudizio

- **Piattaforma**: si scrive il connettore solo se le 4 condizioni del brief sono vere; altrimenti
  resta `pending` nel censimento con il motivo.
- **Sala**: se il connettore non trova orari, il risultato è una lista vuota con
  `errors`/conteggi, non un'eccezione. La sala resta muta e visibile.
- **Run**: una run parziale non è un successo. Il seed non parte se la run non è completa e
  valida (regola di `deploy/fly_entrypoint.py`).
- **Fixture**: contengono solo dati pubblici di programmazione, nessun dato personale, e sono
  redatte se contengono nomi di persone.

## Lanes

- **lane-registro** — passi 1, 2, 3, 4, 5, 6, 12, 14.
  File: `scraper/scraper/registry.py`, `scraper/scraper/config.py`, `scraper/scraper/main.py`,
  `scraper/scraper/http.py`, `scraper/tests/test_registry_dispatch.py`,
  `scraper/tests/test_rate_limit.py`.
- **lane-connettori** — passi 7, 8, 9, 10, 11.
  File: `scraper/scraper/connectors/thespace.py`, `scraper/scraper/connectors/uci.py`,
  `scraper/scraper/connectors/platform_*.py`, i loro test e `scraper/tests/fixtures/`,
  `scraper/data/platform_census.json`.
- **lane-docs** — passo 13.
  File: `docs/scraper/connettori/README.md`, `docs/scraper/architecture.md`,
  `docs/scraper/copertura.md`.
- **shared** — `scraper/scraper/registry.py` (possiede lane-registro, che esegue il passo 12 di
  integrazione), `scraper/scraper/canary.py` (lane-registro), `docs/scraper/copertura.md`
  (lane-docs). Nessuna lane tocca i file di un'altra.

## Prompt equivalente

```text
Esegui docs/briefs/v1-scraper-nazionale/plan.md. Leggi prima il brief: le decisioni sono chiuse.
Regola d'oro: i test usano fixture, non rete. Nessuna run completa `make scrape`.
Le GET reali ammesse sono solo quelle del censimento (passo 9), una volta, 1 req/s, UA reale,
e il risultato diventa fixture o file committato.
Non aggirare 403, login o Cloudflare: una piattaforma bloccata resta `pending` nel documento.
Il registro è l'unico posto dove si dichiara chi è coperto: main.py non deve più contenere
una lista di 26 istanze.
Gate: make lint, make test-scraper. `make canary` solo se l'utente lo autorizza esplicitamente.
Aggiorna docs/stato-e-diario.md e committa a blocchi atomici.
```

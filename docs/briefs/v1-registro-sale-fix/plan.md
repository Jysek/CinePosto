# Piano - Chiusura P0/P1 del registro sale (review 2026-12-08-2)

> Verificato su `main` (`e4dbac3`) il `2026-12-08`. Classe M, stile full.
> Contratto: [referto 2026-12-08-2](../../reviews/v1-registro-sale-2026-12-08-2.md)
> (conferma del [referto 2026-12-08](../../reviews/v1-registro-sale-2026-12-08.md)).
> Origine: richiesta utente del `2026-12-08` («fixxa tutti i P0 e P1»).

## How to resume

1. **Entry point**: `Esegui docs/briefs/v1-registro-sale-fix/plan.md in modalità single`.
   Le due lane dell'ondata 1 stanno sullo stesso albero: git lo tocca solo il padre.
2. **Stato**: `grep '| Stato: TODO' docs/briefs/v1-registro-sale-fix/plan.md`.
3. **Gate**: `make lint`; `make test-scraper`; CI scraper
   `docker compose run --rm scraper python -m pytest tests/ --cov --cov-fail-under=60`;
   `docker compose run --rm scraper python -m scraper.tools.ingest_cinemas --check`.
   Il backend e l'app sono `N/A` (nessun file toccato).
4. **Dati**: la rigenerazione usa solo `scraper/data/raw/`, nessuna rete.
   `docker compose run --rm scraper python -m scraper.tools.ingest_cinemas --source all`
   scrive `scraper/data/cinemas_master.json` sul bind mount `./scraper:/app`.
5. **Trappole**: `registry_merge.py` è l'unico file che fonde MiC e OSM; non va scritto in
   parallelo a un altro writer. `docs/scraper/copertura.md` si scrive **dopo** la
   rigenerazione, copiando i numeri del `meta` del JSON, mai a mano.
6. **Primo blocco**: 0 (commit di questo piano). Nessun figlio parte prima.

## Brief

**Obiettivo**: chiudere tutti i P0/P1 del referto `v1-registro-sale-2026-12-08-2.md` e
riportare il registro a uno stato pubblicabile, senza scraping live.

**Vincoli**: cache locale in `scraper/data/raw/`; slug delle 26 sale manuali invariati;
nessuna coordinata inventata; ogni fix ha un test di regressione che fallisce sul codice
pre-fix; P2 fuori perimetro.

**Decisioni chiuse**:

| # | Domanda | Risposta |
|---|---|---|
| F1 | Il fallback MiC→OSM cerca in tutta la regione? | No. Resta solo il match nella città dichiarata; gli altri MiC restano `unmatched`. `--check` rifiuta un `osm_id` di un'altra città. |
| F2 | Pavone (Perugia) resta `pending`? | No: override manuale e datato a `excluded`, nota «attività cinematografica cessata (verifica 2026-12-01)»; Umbria in attesa 0, escluse 2. |
| F3 | `raw_elements` conta i record normalizzati? | No: conta gli elementi grezzi dei 20 file (1.465); `records` resta 1.373. |
| F4 | `Cinelux` contiene `Lux`? | No: il contenimento è tra insiemi di token, non tra stringhe concatenate. |
| F5 | Un OSM senza comune eredita città/provincia dal nome MiC? | No: `_nearest_mic` sparisce; si usa solo il percorso deferred con `_nearest_anchor` e le soglie 3 km / 15 km. |
| F6 | La riga `LUX,BORGOSESIA,VICENZA,07-VENETO` entra nel registro? | No. Il PDF giugno 2026 conferma la riga incoerente (Borgosesia è in Piemonte): resta fuori dal registro, dichiarata in `meta.incoherent_mic` e in `copertura.md`; nessuna coordinata inventata. |
| F7 | `lookup_city`/`lookup_cap` possono ripiegare su un'altra regione? | No: `_filter_by_region` restituisce solo la regione richiesta; fuori regione = `None`. |
| F8 | Basta il test MiC-only esistente? | No: test controllati di `build_registry` con MiC+OSM sintetici (match in città, omonimo in altra città, ambiguità, stagionalità). |

**Criteri di successo**: zero voci `source=mic` con `osm_id` di un'altra città; `--check`
rosso su città fuori regione e su match cross-city; Pavone `excluded` con nota; OSM
`raw_elements` = 1.465 e `records` = 1.373; i falsi positivi di `name_score` sotto
`MATCH_SCORE_UNIQUE_MIN`; `lookup_city(comuni, "Lissone", "Umbria") is None` e
`lookup_cap(comuni, "20851", "Umbria") is None`; tabelle di `copertura.md` uguali al `meta`;
gate verde.

**Esclusioni**: gli 8 P2 del referto (KeyError in `--check`, MiC assente in `--source all`,
`source` nel brief, path in `docs/index.md`, mojibake, test stagionale, `clean_city`,
intestazioni di verifica) non si correggono qui: restano tracciati nel referto e vanno in un
piano successivo. Niente connettori, backend, app, scraping live.

## Amendment 2026-12-09 (approvato)

**F9 — Soglia del registro**: il fix P0/P1 scarta i match MiC→OSM senza prova di città.
Il registro onesto passa da 1.141 a **849 sale** su 20 regioni (26 coperte, 796 in attesa,
8 escluse, 19 stagionali). Dei 416 match MiC persi, 337 avevano un OSM senza `addr:city`,
55 un OSM con città diversa, 2 sono match nella stessa città persi dal nuovo `name_score` e
22 sono voci che la vecchia fusione contava come MiC ma che il nuovo registro non associa più
(restano OSM-only o cambiano slug). Tolte le 2 righe incoerenti, l'aumento di `unmatched_mic`
è 414 (275 → 689). Su decisione dell'utente del `2026-12-09`, `MIN_REGISTRY_SIZE` scende a 800
e l'obiettivo 1.000+ resta per un ciclo con una fonte di geocoding dei comuni. La condizione
di uscita della release v1.0 (300 sale su 15 regioni) resta rispettata.

**Criteri di successo aggiornati**: registro ≥ 800 sale verificate su 20 regioni; per il
resto restano validi i criteri sopra.

**Nota gate**: nella sessione Docker non era disponibile. I gate sono stati eseguiti con gli
equivalenti locali del CI: `ruff check` e `ruff format --check` su `scraper/` e `tests/`,
`pytest tests/` (612 test), `pytest --cov --cov-fail-under=60` (87,90%) e
`python -m scraper.tools.ingest_cinemas --check` verde. La CI resta il gate ufficiale.

## Passi

- 0. Committare questo piano | files: `docs/briefs/v1-registro-sale-fix/plan.md` | done: `git log -1 --name-only` elenca il piano | Stato: DONE
- 1. Correggere il livello dati: contenimento per token, `_filter_by_region` senza fallback, helper `city_regions`, costante `ENTRY_OVERRIDES`, conteggi grezzi OSM | files: `scraper/scraper/tools/registry_data.py`, `scraper/scraper/tools/registry_sources.py` | done: `make lint` verde; smoke test delle cinque funzioni | Stato: DONE
- 2. Correggere la fusione: niente fallback di regione, niente `_nearest_mic`, override Pavone, `meta.incoherent_mic`, validatori `--check` per città/regione e MiC/OSM | files: `scraper/scraper/tools/registry_merge.py` | done: `make lint` verde; `--check` sul master vecchio segnala le incoerenze note | Stato: DONE
- 3. Rigenerare il registro dalla cache | files: `scraper/data/cinemas_master.json` | done: `--source all` exit 0, `--check` exit 0, zero match cross-city, Umbria in attesa 0 ed escluse 2, `raw_elements=1465` | Stato: DONE
- 4. Aggiungere i test di regressione controllati | files: `scraper/tests/test_registry.py` | done: `make test-scraper` verde; il test dell'omonimo in altra città fallisce sul codice pre-fix | Stato: DONE
- 5. Allineare la documentazione ai numeri nuovi | files: `docs/scraper/copertura.md`, `docs/scraper/architecture.md`, `docs/release-v1.md`, `docs/stato-e-diario.md` | done: tabelle uguali a `meta`, 1.465/1.373 nel testo, board `v1-registro-sale` DONE, riga di diario | Stato: DONE
- 6. Gate finale e review | files: nessuno | done: lint, test scraper, coverage CI e `--check` verdi; review senza P0/P1 | Stato: DONE

## Review

- `reviewer` (correttezza e dati): **PASS**, zero P0/P1; un P2 nuovo (mojibake nell'appendice
  Umbria di `copertura.md`) registrato in `problemi-aperti.md`.
- `reviewer-contract`: **NO BLOCK**, zero P0/P1; chiusi i P2 di processo (registro dei P2,
  convenzione delle intestazioni, board/passo 6, aritmetica F9).

## Lanes

**Ondata 1** (parallela, albero condiviso, git vietato ai figli):

- Lane A: `scraper/scraper/tools/registry_data.py`, `scraper/scraper/tools/registry_sources.py`
  (passo 1). Interfaccia pubblica da rispettare: `city_regions(comuni, city) -> set[str]`,
  `ENTRY_OVERRIDES: dict[str, dict]` con chiave `osm_id`, meta OSM con `by_region`,
  `records_by_region`, `missing_regions`.
- Lane B: `scraper/scraper/tools/registry_merge.py` (passo 2). Usa l'interfaccia di Lane A;
  non tocca i file di A.

**Ondata 2**: Lane C: `scraper/tests/test_registry.py` (passo 4), dopo A+B e la
rigenerazione del passo 3, perché legge il master dal disco.

**Ondata 3** (padre): passo 3 (dati) e passo 5 (docs), poi passo 6. `shared`:
`scraper/data/cinemas_master.json`, `docs/scraper/copertura.md`,
`docs/scraper/architecture.md`, `docs/release-v1.md`, `docs/stato-e-diario.md`; nessun figlio
li tocca.

**Commit**: uno per piano (blocco 0), uno per codice+test+master rigenerato (passi 1-4), uno
per documentazione e board (passo 5). Un commit deve passare i test da solo.

## Prompt equivalente

```text
Esegui docs/briefs/v1-registro-sale-fix/plan.md in modalità single.
Contratto: i due referti in docs/reviews/; le decisioni F1-F8 sono chiuse.
Non lanciare scraping live: usa solo la cache in scraper/data/raw/.
Gate: make lint, make test-scraper, coverage CI, --check.
Rigenera cinemas_master.json prima dei test che lo leggono.
P2 del referto fuori perimetro: non correggerli.
```

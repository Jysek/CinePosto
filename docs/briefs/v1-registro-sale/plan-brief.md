# Brief - Registro nazionale delle sale

> Deciso il `2026-12-08`. Verificato su `main` (`d82b111`).
> Contratto di prodotto: [../../product.md](../../product.md). Decisione P11.

## Perché esiste questo ciclo

Oggi le sale sono **codice**: 26 voci scritte a mano in `CINEMA_LOCATIONS`
(`scraper/scraper/config.py`) e 26 connettori importati uno per uno in
`scraper/scraper/main.py`. A 26 sale funziona; a 400 no. Prima di scrivere un solo connettore
nazionale serve **l'elenco delle sale come dato**, con la sua provenienza, e una regola per
dire quali sono coperte, quali in attesa e quali escluse.

Questo ciclo non scrapa nessun cinema. Costruisce il registro.

## Decisioni chiuse

| # | Decisione | Fonte |
|---|---|---|
| R1 | Il registro è un file dati versionato, non un dizionario Python | `product.md` §6.2 |
| R2 | Fonti incrociate: **anagrafica MiC** (elenco legale) + **OpenStreetMap** (coordinate, contatti) | round 2, domanda 4 |
| R3 | Ordine di espansione: catene nazionali, poi capoluoghi, poi il resto | round 2, domanda 3 |
| R4 | Obiettivo v1.0: ~300-400 sale su ≥ 15 regioni, catene complete | round 2, domanda 2 |
| R5 | Gli slug delle 26 sale attuali **non cambiano**: sono chiavi stabili in DB e doc | questo brief |
| R6 | Ogni sala ha uno stato esplicito: `covered`, `pending`, `excluded`, `seasonal` | `scraper/copertura.md` oggi lo fa in prosa |
| R7 | Le arene estive restano fuori perimetro con la regola stagionale già scritta | `docs/scraper/copertura.md` |

## Perimetro

Dentro: `scraper/data/cinemas_master.json` (nuovo), `scraper/tools/ingest_cinemas.py` (nuovo),
`scraper/data/raw/` (cache dei sorgenti), `scraper/tests/test_registry.py` (nuovo),
`docs/scraper/copertura.md`,
`docs/scraper/architecture.md`, `docs/index.md`.

Fuori: connettori nuovi, refactor di `main.py` (ciclo successivo), backend, app.

## Schema della voce

Campi obbligatori: `slug`, `name`, `city`, `province`, `region`, `lat`, `lon`, `status`.
Campi opzionali: `address`, `website`, `phone`, `chain`, `mic_id`, `osm_id`, `source`,
`verified_at`, `note`. `source` dice da dove viene la voce (`mic`, `osm`, `manual`), `verified_at`
la data dell'ultima verifica umana.

## Criteri di accettazione

1. `scraper/data/cinemas_master.json` esiste, è valido, e contiene almeno **1.000 sale** su
   tutte le 20 regioni italiane.
2. Le 26 sale attuali sono presenti con lo stesso slug e gli stessi dati di oggi: un test lo
   verifica confrontando nome, città e coordinate a meno di 50 metri.
3. Ogni sala ha `status` e `source`. Nessuna sala ha coordinate mancanti.
4. Il file si rigenera con un comando, senza rete obbligatoria (cache dei sorgenti in
   `scraper/data/raw/`).
5. `docs/scraper/copertura.md` dice quante sale ci sono per regione e quante sono coperte.

## Rischi

| Rischio | Mitigazione |
|---|---|
| Il dataset MiC cambia nome o URL | il passo 1 registra URL, licenza e data nel documento; il file grezzo è salvato in `scraper/data/raw/` |
| Overpass è lento o rate-limited | una query per regione, cache su disco, nessun loop; se risponde 429 si riprende dopo |
| Duplicati tra MiC e OSM (stessa sala, nome diverso) | dedup su `normalize(name)` + distanza < 150 m + città uguale; i casi dubbi restano `pending` con nota |
| Coordinare 1.000 sale con dati incompleti | meglio una sala in meno con coordinate giuste che una in più sbagliata: senza lat/lon non entra |
| Le sale chiuse restano nell'elenco | `status: excluded` con `note: chiusa` e data; non si cancellano, si dichiarano |

## Dipendenze

- Non dipende da nessun ciclo.
- Sblocca `v1-scraper-nazionale` (che legge il registro) e `v1-backend-nazionale` (che importa
  `province`).

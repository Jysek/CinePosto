# Piano — Metadati dalle sale

Contratto: `docs/briefs/scraper-metadati-sale/plan-brief.md`. Classe `L`.
Branch: `fix/scraper-metadati-sale`. Lingua: italiano.

## How to resume

- Stato: `git status --porcelain`; se ci sono modifiche, sono il blocco in corso.
- Primo TODO: `grep '| Stato: TODO' docs/briefs/scraper-metadati-sale/plan.md`.
- Gate (dalla radice): `make lint`, `make test`, `make test-scraper`.
- Trappole: su Windows `make` usa Git Bash; Docker Desktop deve essere avviato.
  I test dello scraper usano `responses`: ogni GET nuovo va registrato o mockato.
- Non eseguire `make scrape`: i test usano fixture; la produzione rigenera da sola.
- Non committare `scraper/output/_prod_films_audit.json`.
- Primo blocco: 1 (CineMap), poi 2/3/4/5 in parallelo, 6 backend, 7-8 docs.

## Passi

- 0. Branch `fix/scraper-metadati-sale` + commit di `plan-brief.md` e `plan.md` | files: docs/briefs/scraper-metadati-sale/plan-brief.md,docs/briefs/scraper-metadati-sale/plan.md | done: branch creato, commit presente, albero pulito salvo l'audit non tracciato | Stato: DONE
- 1. CineMap: pagina film JSON-LD per ogni film, cache per slug condivisa fra Terni e Corciano, poster/trama/generi/regia/durata/anno; errore non fatale per pagina | files: scraper/scraper/connectors/cinemap.py,scraper/scraper/connectors/thespace.py,scraper/tests/test_cinemap.py,scraper/tests/test_thespace.py | done: un film CineMap esce con source_poster e description dal JSON-LD Movie; la seconda sala non rifà la richiesta sullo stesso slug; pagina rotta non solleva | Stato: TODO
- 2. metadata.py: `source_poster` promosso a `poster` prima dell'arricchimento, niente `description` da Wikidata, `P18` solo con nome file da locandina | files: scraper/scraper/metadata.py,scraper/tests/test_metadata.py | done: film con solo source_poster non interroga Wikidata per il poster; description Wikidata non scritta; P18 con filename non-poster scartato | Stato: TODO
- 3. PostMod: scarta `content` non-trama (prezzo, <40 char) e ricade sulla pagina dettaglio | files: scraper/scraper/connectors/postmodernissimo.py,scraper/tests/test_postmodernissimo.py,scraper/tests/test_postmodernissimo_description.py | done: content `$23` scartato e sostituito dal testo del dettaglio; sinossi vera intatta | Stato: TODO
- 4. Zenith/Castello/Concordia: trama dalla pagina film (primo `article p`, poi `og:description`) con helper condiviso; una richiesta per film | files: scraper/scraper/connectors/schema_org.py,scraper/scraper/connectors/base.py,scraper/scraper/connectors/cinema_zenith.py,scraper/scraper/connectors/nuovo_cinema_castello.py,scraper/scraper/connectors/cinema_teatro_concordia.py,scraper/tests/test_schema_org.py,scraper/tests/test_cinema_zenith.py,scraper/tests/test_nuovo_cinema_castello.py,scraper/tests/test_cinema_teatro_concordia.py | done: una trama one-liner viene sostituita dal primo `article p`; senza `article p` si usa `og:description`; errore pagina non fatale | Stato: TODO
- 5. UCI: descrizione pulita (paragrafi separati, via prefisso e coda), titolo senza «C.A.», regia/durata dalla pagina film | files: scraper/scraper/connectors/uci.py,scraper/scraper/normalizer.py,scraper/tests/test_uci.py,scraper/tests/test_normalizer.py | done: «Mustang C.A.» → «Mustang»; descrizione senza «CONTENUTO ALTERNATIVO» né coda; durata/regia lette da `PT*`/`director` | Stato: TODO
- 6. Backend: sinossi in testo semplice al confine del seed, confronto su testo semplice (la riga con tag viene sostituita anche se più corta), titolo aggiornato quando la chiave naturale non cambia, campi vuoti che non sovrascrivono | files: backend/app/seed_from_json.py,backend/app/repositories/film_repo.py,backend/tests/test_repositories.py,backend/tests/test_seed_identity.py | done: seed di `<p>trama</p>` salva `trama`; riga HTML esistente sostituita da testo semplice più corto; titolo aggiornato a chiave invariata; None non sovrascrive | Stato: TODO
- 7. `.wikidata_cache.json` fuori dal contesto Docker | files: .dockerignore | done: `scraper/.wikidata_cache.json` elencato/escluso; build del contesto non lo include | Stato: TODO
- 8. Docs: architecture, connettori (README + the-space-terni, postmodernissimo, cinema-zenith, nuovo-cinema-castello, cinema-teatro-concordia), schema-mapping, problemi-aperti, stato-e-diario | files: docs/scraper/architecture.md,docs/scraper/connettori/README.md,docs/scraper/connettori/the-space-terni.md,docs/scraper/connettori/postmodernissimo.md,docs/scraper/connettori/cinema-zenith.md,docs/scraper/connettori/nuovo-cinema-castello.md,docs/scraper/connettori/cinema-teatro-concordia.md,docs/backend/schema-mapping.md,docs/problemi-aperti.md,docs/stato-e-diario.md,docs/index.md | done: la doc descrive il comportamento nuovo, le voci risolte sono rimosse da problemi-aperti, diario aggiornato | Stato: TODO
- 9. Gate (`make lint`, `make test`, `make test-scraper`), review, push sul branch | files: nessuno | done: gate verdi, review senza P0/P1 aperti, push su `origin/fix/scraper-metadati-sale` | Stato: TODO

## Lanes

- A = passo 1: `scraper/scraper/connectors/cinemap.py`, `scraper/scraper/connectors/thespace.py`, `scraper/tests/test_cinemap.py`, `scraper/tests/test_thespace.py`.
- B = passo 2: `scraper/scraper/metadata.py`, `scraper/tests/test_metadata.py`.
- C = passo 4: `scraper/scraper/connectors/schema_org.py`, `scraper/scraper/connectors/base.py`, `scraper/scraper/connectors/cinema_zenith.py`, `scraper/scraper/connectors/nuovo_cinema_castello.py`, `scraper/scraper/connectors/cinema_teatro_concordia.py`, test dei tre connettori + `test_schema_org.py`.
- D = passi 3+5: `scraper/scraper/connectors/postmodernissimo.py`, `scraper/scraper/connectors/uci.py`, `scraper/scraper/normalizer.py`, relativi test.
- E = passo 6: `backend/app/seed_from_json.py`, `backend/app/repositories/film_repo.py`, relativi test.
- F = passi 7+8: `.dockerignore` + doc dei connettori/architettura/schema-mapping/problemi-aperti (tranne i file shared).
- shared (padre): `docs/briefs/**`, `docs/stato-e-diario.md`, `docs/index.md`.

# Piano — sprint a fiducia dati: fonti della programmazione affidabili

> Verificato su `main` (`9aa2809`) il `2026-12-05`. Classe `L`, stile `full`.

> Contratto e decisioni: [plan-brief.md](plan-brief.md). Origine: richiesta utente del `2026-12-05`
> (ciclo `sprint-a-fiducia-dati`, preparato da `/brief`; decisioni 14-20 chiuse con l'utente nella
> stessa data).

## How to resume

1. **Entry point**: `/exec docs/briefs/sprint-a-fiducia-dati/plan.md single`. I passi sono in
   ordine: i documenti condivisi viaggiano nello stesso commit del codice e la run live è una sola.
   Le lane sono confini di proprietà, non un'onda parallela.
2. **Stato**: `Select-String -Path docs/briefs/sprint-a-fiducia-dati/plan.md -Pattern '^- \d+\. .*Stato: TODO'`;
   si parte dal primo `TODO` la cui condizione è vera. `N/A` non è un blocco.
3. **Gate**, nell'ordine: `make check-console`; `make lint`; poi il comando esatto della CI
   `docker compose run --rm scraper python -m pytest tests/ --cov --cov-report=term-missing --cov-fail-under=60`;
   `docker compose run --rm scraper python validate_output.py`; una sola `make scrape`.
   Backend e app: `N/A` (nessun file toccato), ma la CI li esegue comunque.
4. **Trappole**: PowerShell su Windows (niente `head`, niente `&&` tra comandi separati);
   Docker Desktop deve essere acceso; `make scrape` è live e si esegue **una volta**, senza loop;
   non committare `.wikidata_cache.json`, `scraper.log`, `scraper/output/cache/`,
   `scraper/output/history/`, `.env*`, `*.db`, fixture temporanee o screenshot. I tre
   `scraper/output/*.json` sono già sporchi e vanno sostituiti solo dalla run autorizzata.
5. **Limiti**: Astra San Giustino fino a 3 GET ufficiali; Ed Lewis un probe `?page=2` più al
   massimo 5 pagine; Sant'Angelo 1 GET; The Space 1-2 GET read-only da Fly. Una sola `make scrape`.
   Se una fonte non risponde, si chiude con la prova e `N/A`, mai con dati inventati. Wikidata si
   prova solo con mock, nessuna rete nei test.
6. **Primo passo**: il passo 0 (commit del contratto) è già `DONE`; il primo `TODO` è il passo 1
   (sonde live).

## Passi

- 0. Commit del contratto: piano e brief, path espliciti, nessun file di codice | files: docs/briefs/sprint-a-fiducia-dati/plan.md, docs/briefs/sprint-a-fiducia-dati/plan-brief.md | done: `git show --stat HEAD` elenca solo i due file e `git status --short` non mostra altri file del ciclo | Stato: DONE
- 1. Sonde live mirate e salvataggio delle fixture grezze: Astra fino a 3 URL, Ed Lewis `load-url?page=2`, Sant'Angelo 1 GET; scrive la sezione «Esiti delle sonde» in coda a questo piano con URL, status ed esito | files: docs/briefs/sprint-a-fiducia-dati/plan.md, scraper/tests/fixtures/astra_san_giustino_eventi_<data>.html, scraper/tests/fixtures/cinegatti_santangelo_<data>.html, scraper/tests/fixtures/ed_lewis_eventi_<data>.html, scraper/tests/fixtures/ed_lewis_eventi_<data>_page2.html | done: per ogni sonda la sezione riporta URL, status e esito (righe eventi, eventi distinti, `ScreeningEvent` presente o assente); le fixture scelte esistono con il suffisso della data; `Select-String -Path docs/briefs/sprint-a-fiducia-dati/plan.md -Pattern 'Esiti delle sonde'` trova la riga; commit con solo piano e fixture | Stato: DONE
- 2. Onda 0: costanti condivise in `config.py` secondo gli esiti (URL di Astra scelto, limiti di paginazione Ed Lewis se il probe passa, `SOURCE_SILENCE_DAYS = 14`, `SOURCE_CADENCE` per le 26 sale) e test del registro | files: scraper/scraper/config.py, scraper/tests/test_config.py | done: `docker compose run --rm scraper python -m pytest tests/test_config.py -q` verde e il test verifica 26 chiavi di `SOURCE_CADENCE` uguali a `CINEMA_LOCATIONS`, `SOURCE_SILENCE_DAYS == 14` e i valori nuovi decisi dalla sonda; commit con solo i due file | Stato: DONE
- 3. Dedup: guardia anti-sequel per numeri romani e per `part`, `parte`, `capitolo`, `episodio`, `chapter`, `episode` più numero; rimuove lo `xfail`, corregge il caso Dune, conserva gli alias Cars e «La notte fragole» | files: scraper/scraper/normalizer.py, scraper/tests/test_normalizer.py, scraper/tests/test_title_aliases.py, docs/problemi-aperti.md, docs/scraper/architecture.md | done: `docker compose run --rm scraper python -m pytest tests/test_normalizer.py tests/test_title_aliases.py -q` verde; `Select-String -Path scraper/tests/test_title_aliases.py -Pattern 'xfail'` non trova nulla; i test dedicati affermano `fuzzy_match("Dune", "Dune Part Two") == False`, `fuzzy_match("Rocky II", "Rocky") == False` e `fuzzy_match("Il Padrino Parte II", "Il Padrino") == False`; la voce «Un sequel con numero romano» non è più in `docs/problemi-aperti.md`; commit con codice, test e documenti | Stato: DONE
- 4. Wikidata: normalizza i suffissi di riedizione per la sola query (titolo intero, poi variante senza `- N° anniversario`, `(RIED. …)`, `4K`), porta la cache a v2 conservando i hit e scartando i miss, test offline con mock | files: scraper/scraper/metadata.py, scraper/tests/test_metadata.py, docs/problemi-aperti.md, docs/scraper/architecture.md | done: `docker compose run --rm scraper python -m pytest tests/test_metadata.py -q` verde; un test con `requests` mockato prova che un titolo con coda di riedizione viene cercato nella variante normalizzata e ottiene un `wikidata_id`; un test prova che un miss scritto nel formato v1 viene ricercato una volta e un hit v1 resta in cache; la voce «L'arricchimento Wikidata» non è più in `docs/problemi-aperti.md`; commit con codice, test e documenti | Stato: DONE
- 5. Melies D+7: legge la prosa «Giorno N [& giorno M] proiezioni/spettacolo ore HH.MM - …» dentro la scheda film, associa al film per `meta[itemprop=name]` e risolve i giorni nella finestra richiesta; un caso ambiguo si scarta con log; intestazione del documento aggiornata | files: scraper/scraper/connectors/cinegatti.py, scraper/tests/test_cinegatti.py, docs/scraper/connettori/cinegatti.md, docs/problemi-aperti.md | done: `docker compose run --rm scraper python -m pytest tests/test_cinegatti.py -k prosa -q` verde; il test sulla fixture `cinegatti_melies_2026-12-03.html` con finestra `2026-12-04..2026-12-11` trova `2026-12-11` con `["15:00", "16:00", "18:00", "21:00"]` e nessuno showing fuori dai giorni nominati; la voce «Melies: il giorno D+7» non è più in `docs/problemi-aperti.md`; commit con codice, test e documenti | Stato: DONE
- 6. Sant'Angelo: sostituisce la fixture con quella datata della sonda, aggiorna il test della settimana vuota (lista vuota, zero errori) e dichiara «settimana vuota legittima, nessuna fonte sostitutiva» nel documento del connettore, con intestazione aggiornata | files: scraper/tests/test_cinegatti.py, scraper/tests/fixtures/cinegatti_santangelo_<data>.html, docs/scraper/connettori/cinegatti.md | done: `docker compose run --rm scraper python -m pytest tests/test_cinegatti.py -q` verde; `Select-String -Path scraper/tests/test_cinegatti.py -Pattern 'cinegatti_santangelo_<data>'` trova la fixture datata; il test verifica `films == []` e `errors == []`; commit con test, fixture e documento | Stato: DONE
- 7. Astra San Giustino: il connettore resta su `ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL` (`https://www.astrazioni.net/programmazione/`, oggi vuota → sala occasionale); adatta il parser al markup reale usando come fixture dichiarata `astra_san_giustino_eventi_2026-12-05.html` (archivio 2025, solo per il parser) e dichiara nel registro che la programmazione corrente del 2026-12-05 era vuota in 2 pagine su 3 e che l'archivio è fermo al 2025; intestazione del documento aggiornata | files: scraper/scraper/connectors/cinema_astra_san_giustino.py, scraper/tests/test_cinema_astra_san_giustino.py, scraper/tests/fixtures/astra_san_giustino_eventi_<data>.html, docs/scraper/connettori/cinema-astra-san-giustino.md, docs/problemi-aperti.md | done: il test legge titolo, data e orario dalla fixture datata (archivio 2025 dichiarato) e `Select-String -Path scraper/tests/test_cinema_astra_san_giustino.py -Pattern 'VIEW_ROW_SAMPLE'` non trova il campione (o lo trova solo in un caso unitario dichiarato); `docker compose run --rm scraper python -m pytest tests/test_cinema_astra_san_giustino.py -q` verde; la voce nel registro riporta data, i tre status e il limite (programmazione corrente vuota, archivio fermo al 2025); commit con codice, test, fixture e documenti | Stato: DONE
- 8. Ed Lewis: se il probe `load-url?page=2` mostra eventi diversi, usa l'attributo `load-url` della pagina per leggere fino a `ED_LEWIS_MAX_PAGES` pagine e `ED_LEWIS_MAX_EVENTS` eventi, deduplica per id e tiene la pagina 1 se una pagina successiva fallisce; se il parametro è ignorato, non cambia il parser e aggiorna il limite con la prova; intestazione del documento aggiornata | files: scraper/scraper/connectors/cinema_ed_lewis.py, scraper/tests/test_cinema_ed_lewis.py, scraper/tests/fixtures/ed_lewis_eventi_<data>.html, scraper/tests/fixtures/ed_lewis_eventi_<data>_page2.html, docs/scraper/connettori/cinema-ed-lewis.md, docs/problemi-aperti.md | done: ramo paginato: un test fonde due blocchi, scarta i duplicati e si ferma al tetto; `docker compose run --rm scraper python -m pytest tests/test_cinema_ed_lewis.py -q` verde; ramo ignorato: test invariato verde e la voce del registro riporta l'esito del probe e il limite; commit con codice, test, fixture e documenti | Stato: DONE
- 9. Canarino offline, parte 1: crea `source_canary.py` con il record della sala, i marcatori delle quattro fonti toccate (Astra, Ed Lewis, CineGatti/Melies, CineGatti/Sant'Angelo) e `silence_days()` che legge gli snapshot `movies_*.json`; test del calcolo dei giorni e delle quattro voci | files: scraper/scraper/source_canary.py, scraper/tests/test_source_canary.py | done: `docker compose run --rm scraper python -m pytest tests/test_source_canary.py -q` verde; un test prova 0 giorni con spettacoli oggi, N giorni con l'ultimo spettacolo N giorni fa e `None` quando la history è più corta di `SOURCE_SILENCE_DAYS`; commit con i due file nuovi | Stato: DONE
- 10. Canarino offline, parte 2: completa le 26 voci, marcatore strutturale per ogni slug, conteggi attesi solo dove esiste una fixture (PostModernissimo e UCI solo marcatore), test che riusa il parser o l'estrattore già usato dal test del connettore | files: scraper/scraper/source_canary.py, scraper/tests/test_source_canary.py | done: `docker compose run --rm scraper python -m pytest tests/test_source_canary.py -q` verde; il test afferma `set(entries) == set(CINEMA_LOCATIONS)` con 26 voci, un marcatore per ogni voce e, per ogni voce con fixture, il conteggio atteso ricavato dalla fixture; commit con i due file | Stato: DONE
- 11. Canarino live: `python -m scraper.canary` con una GET per URL unico, controllo del marcatore, lettura della history, esito «sano / struttura rotta / mute da N giorni / non valutabile» ed exit 1 solo su struttura rotta o fonte `settimanale` silenziosa oltre `SOURCE_SILENCE_DAYS`; target `make canary`; documentazione del comando locale e su Fly | files: scraper/scraper/canary.py, scraper/tests/test_canary.py, Makefile, docs/scraper/architecture.md, docs/development.md, docs/scraper/copertura.md | done: `docker compose run --rm scraper python -m pytest tests/test_canary.py -q` verde con risposte e history mockate (rotto esce 1, settimanale silenzioso esce 1, occasionale silenzioso esce 0, history corta stampa «non valutabile» ed esce 0); `make -n canary` stampa il comando `python -m scraper.canary`; `make check-console` verde; `Select-String -Path docs/development.md -Pattern 'make canary'` trova la riga; commit con codice, test, Makefile e documenti | Stato: DONE
- 12. The Space: prova read-only dalla produzione con `fly ssh console -a cineposto` (1-2 richieste: GET alla pagina venue e, se serve, lo stesso POST auth del registro, senza effetti collaterali), registra status e `CF-RAY`; se `fly ssh` non riesce, legge l'esito dell'ultimo job con `fly logs`; scrive il verdetto «ufficiale leggibile» o «CineMap ripiego accettato» con i campi non valutabili e le intestazioni aggiornate | files: docs/scraper/copertura.md, docs/problemi-aperti.md, docs/scraper/connettori/the-space-terni.md | done: i tre documenti riportano la data e la prova (status e `CF-RAY` oppure `200` dalla sonda); se CineMap resta, è chiamato «ripiego accettato» e i campi non esposti sono elencati; se nessuna prova è disponibile, la voce resta aperta con `N/A` e il motivo; commit solo documenti | Stato: DONE
- 13. Baseline di produzione prima della run: `make health-sources`, registra data, `latest_scraped_at`, `stale` e i conteggi per sala nella sezione «Esiti delle sonde» del piano | files: docs/briefs/sprint-a-fiducia-dati/plan.md | done: la sezione contiene i conteggi delle 26 sale e l'elenco delle sale a zero; commit solo del piano | Stato: DONE
- 14. Gate statici: `make check-console`, `make lint` e il comando pytest della CI con coverage; corregge solo ciò che il gate segnala | files: — | done: i tre comandi escono 0 e `git status --short` non mostra file inattesi | Stato: DONE
- 15. Run live autorizzata: `make scrape` una sola volta, senza seed e senza deploy | files: — | done: il comando esce 0, `scraper/output/films.json`, `movies.json` e `showings.json` hanno il nuovo `generated_at`; la run ha aggiornato anche `cinemas.json` (solo `generated_at`, decisione del padre) | Stato: DONE
- 16. Validazione dell'esito: `validate_output.py` e conteggi locali per sala contro la baseline; nessuna sala `settimanale` nuova a zero | files: — | done: `docker compose run --rm scraper python validate_output.py` esce 0 e il report locale mostra le 26 sale, con le sale a zero confrontate con la baseline; se la validazione fallisce o compare un errore sistemico nuovo, il passo si chiude `N/A` con il motivo e i JSON non si committano; esito 2026-12-05: 0 errori, 23 sale con spettacoli, le tre sale a zero sono le stesse della baseline (`occasionale`) | Stato: DONE
- 17. Commit dei tre JSON se il passo 16 è verde: solo `films.json`, `movies.json`, `showings.json`, path espliciti | files: scraper/output/films.json, scraper/output/movies.json, scraper/output/showings.json | done: `git show --stat HEAD` elenca solo i tre file e `git diff --name-only HEAD~1 HEAD` non contiene `NOTICE`, `.env*`, `data/**` o materiale d'esame; se il passo 16 è `N/A`, questo passo è `N/A` e i JSON restano non committati; commit `8c2971b` con quattro file: i tre JSON più `cinemas.json` (solo `generated_at`) | Stato: DONE
- 18. Documenti di chiusura: riga di diario, conteggi finali in copertura, voci residue in problemi-aperti, intestazioni `Verificato su` dei documenti condivisi portate all'ultimo commit di codice o JSON; verifica anche le intestazioni delle schede connettore già scritte nei passi 5-8 e 12 | files: docs/stato-e-diario.md, docs/scraper/copertura.md, docs/problemi-aperti.md, docs/scraper/architecture.md, docs/development.md | done: `Select-String -Path docs/stato-e-diario.md -Pattern '<data della sessione>'` trova la riga; ogni documento toccato, schede connettore comprese, ha in testa `> Verificato su <sha> (<data>)` con lo sha dell'ultimo commit di codice o JSON; nessuna voce risolta resta in `docs/problemi-aperti.md`; commit solo documenti condivisi | Stato: DONE
- 19. Controllo finale e riga di consegna: verifica che ogni `files` citato esista o sia dichiarato nuovo, che `grep 'Stato: TODO'` restituisca solo i passi rimasti, che nessun file non condiviso sia in due lane e che la riga `/exec` punti al piano | files: docs/briefs/sprint-a-fiducia-dati/plan.md | done: `Select-String -Path docs/briefs/sprint-a-fiducia-dati/plan.md -Pattern '^- \d+\. .*Stato: TODO'` non trova passi non giustificati; `Test-Path docs/briefs/sprint-a-fiducia-dati/plan.md` è vero; la riga finale è `/exec docs/briefs/sprint-a-fiducia-dati/plan.md single`; verificate 34 path citati, lane disgiunte e suite scraper verde (555 test) | Stato: DONE

## Esiti delle sonde

Da compilare nel passo 1 e nel passo 13: una riga per sonda, con URL, status, data e decisione.
Nessun dato inventato: una sonda vuota è un esito, non un errore.

Sonde del `2026-12-05` con User-Agent `CinePosto/1.0 (+https://github.com/Jysek/CinePosto; 55837328+Jysek@users.noreply.github.com)`, massimo 1 richiesta/secondo. Budget usato: 6 GET (3 Astra, 2 Ed Lewis, 1 Sant'Angelo).

| # | Sonda | URL | Status | Esito | Decisione |
|---|---|---|---|---|---|
| 1 | Astra | `https://www.astrazioni.net/programmazione/` | 200 (22.016 byte) | Contenitore `view-eventi-astra` presente, 0 `views-row`, 0 `ScreeningEvent`: nessuna riga di evento datato. | Scartata: non è la pagina con gli eventi. |
| 2 | Astra | `https://www.astrazioni.net/programmazione/cinema` | 200 (22.316 byte) | Contenitore `view-eventi-astra` presente, 0 `views-row`, 0 `ScreeningEvent`. | Scartata: non è la pagina con gli eventi. |
| 3 | Astra | `https://www.astrazioni.net/programmazione/archivio` | 200 (31.736 byte grezzi) | 8 intestazioni `h3` datate (dal `07/11/2025` al `16/12/2025`), 8 eventi distinti (4 con etichetta `Cinema`), orari in `property="dc:date"`, 0 `ScreeningEvent`. | Fixture dichiarata `astra_san_giustino_eventi_2026-12-05.html` (31.706 byte), solo per esercitare il parser sul markup reale: è l'archivio 2025, il connettore resta su `/programmazione/`. Chiave Google Maps redatta in `REDACTED_GOOGLE_MAPS_KEY` (convenzione delle fixture esistenti). |
| 4 | Ed Lewis | `https://comune.montone.pg.it/eventi` | 200 (92.602 byte grezzi) | 6 eventi incorporati in `:contents`, `load-url="https://comune.montone.pg.it/menu/2619123/carica"`, `total="207"`, 0 `ScreeningEvent`. | Fixture `ed_lewis_eventi_2026-12-05.html` (92.587 byte) salvata con la chiave Google Maps redatta in `REDACTED_GOOGLE_MAPS_KEY`. |
| 5 | Ed Lewis | `https://comune.montone.pg.it/menu/2619123/carica?page=2` | 200 (136.819 byte, JSON `{"data":[...]}`) | 6 eventi, 0 in comune con la pagina 1 (titoli diversi: `C.r.e.a.`, `Pasqua tra Umbria e Toscana...`, `Corso Iconografia`, ...), 0 `ScreeningEvent`. | Il parametro `page` è rispettato: il passo 8 usa la paginazione entro `ED_LEWIS_MAX_PAGES`/`ED_LEWIS_MAX_EVENTS`. Fixture `ed_lewis_eventi_2026-12-05_page2.html` salvata. |
| 6 | Sant'Angelo | `https://www.cinegatti.it/sale/cinema-sant-angelo/` | 200 (129.764 byte) | 0 `ScreeningEvent`, selettore dei giorni (`sabato 5` … `venerdì 11`) senza schede film: settimana vuota. | Settimana vuota legittima, nessun dato inventato. Fixture `cinegatti_santangelo_2026-12-05.html` salvata. |

> Nota del passo 1: tutte e quattro le fixture datate sono committate. Le due pagine che incorporavano chiavi Google Maps lato client sono state redatte sostituendo solo il valore della chiave con `REDACTED_GOOGLE_MAPS_KEY` (stessa convenzione di `astra_san_giustino_programmazione.html` e `ed_lewis_eventi.html`), senza riformattare l'HTML: 0 match di `AIza[0-9A-Za-z_\-]{35}` in tutte le fixture, markup degli eventi intatto.

> Decisioni del padre (2026-12-05):
> 1. **Fixture**: redigere la chiave Google Maps e committare le fixture datate, come già fa il repo.
> 2. **Astra**: il connettore resta su `https://www.astrazioni.net/programmazione/` (pagina ufficiale corrente, oggi vuota → sala occasionale, canarino sulla struttura); `astra_san_giustino_eventi_2026-12-05.html` (archivio 2025) serve solo a esercitare il parser sul markup reale ed è dichiarata come tale.

### Baseline di produzione prima della run (passo 13)

Equivalente di `make health-sources`, `GET https://cineposto.fly.dev/api/v1/dataset` del `2026-12-05`, status 200:
`latest_scraped_at = 2026-12-05T08:05:03Z`, `is_stale = false`, `showings = 1129`, 26 fonti.

| Sala (slug) | Showings |
|---|---:|
| `cinema-teatro-astra-san-giustino` | 0 |
| `sant-angelo-cinematografo` | 0 |
| `cinema-ed-lewis` | 0 |
| `cinema-ridotto-assisi` | 3 |
| `cinema-don-bosco` | 5 |
| `nuovo-cinema-carpine` | 6 |
| `cinema-monicelli` | 9 |
| `cinema-astra-gubbio` | 9 |
| `cinema-nido-dell-aquila` | 11 |
| `cinema-sala-frau` | 12 |
| `cinema-sala-pegasus` | 14 |
| `cinema-melies` | 16 |
| `cinema-metropolis` | 18 |
| `cinema-teatro-concordia` | 20 |
| `multisala-corso` | 23 |
| `cinema-caporali` | 24 |
| `cinema-esperia` | 31 |
| `multisala-supercinema-clarici` | 32 |
| `multisala-politeama-clarici` | 38 |
| `cinema-zenith` | 41 |
| `nuovo-cinema-castello` | 44 |
| `postmodernissimo` | 50 |
| `politeama-lucioli` | 81 |
| `uci-perugia` | 140 |
| `the-space-terni` | 159 |
| `the-space-corciano` | 175 |

**Sale a zero:** `cinema-teatro-astra-san-giustino`, `sant-angelo-cinematografo`, `cinema-ed-lewis` — le tre sorgenti del ciclo, tutte con cadenza `occasionale` o settimana vuota legittima. Nessuna sala `settimanale` era a zero.

## Rami condizionali

- **Astra, tre pagine vuote**: il passo 7 non sostituisce la fixture, aggiorna la voce del registro
  con i tre status e il limite; il canarino copre la struttura.
- **Ed Lewis, `?page=2` ignorato o rotto**: il passo 8 non cambia il parser, aggiorna la voce con
  l'esito del probe e il limite «prima pagina soltanto».
- **The Space, `fly ssh` non disponibile**: il passo 12 usa l'esito dell'ultimo job di produzione;
  se non c'è, chiude `N/A` con il motivo e la voce resta aperta.
- **Run o validazione rossa**: i passi 16 e 17 si chiudono `N/A`, i JSON restano non committati e
  il motivo va nel diario; non si ripete la run in loop.
- **History corta sul canarino**: «non valutabile», exit 0; non è un guasto della fonte.

## Criteri di giudizio

| Esito | Dove si scrive |
|---|---|
| Riga reale trovata (Astra) | fixture datata, test del connettore, scheda del connettore, voce rimossa da `problemi-aperti.md` |
| Nessun evento (Astra, Sant'Angelo) | scheda del connettore e `problemi-aperti.md` con data e status; nessun orario inventato; canarino sulla struttura |
| Ed Lewis paginato / parametro ignorato | scheda Ed Lewis e `problemi-aperti.md` con il tetto raggiunto o il limite dichiarato |
| The Space ufficiale leggibile / CineMap ripiego / non valutabile | `copertura.md`, `problemi-aperti.md`, scheda The Space, con data e prova |
| Canarino sano / struttura rotta / silenzioso / non valutabile | output di `make canary`, `development.md` e `copertura.md` |
| Dedup: fuso / non fuso | nomi dei test in `test_normalizer.py` e `test_title_aliases.py`; voce rimossa dal registro |

## Lanes

Esecuzione `single`: un passo per volta, nell'ordine. Le lane qui sotto sono i confini di
proprietà; nessun file è toccato da due lane nello stesso passo.

- **L0 — config** (passo 2): `scraper/scraper/config.py`, `scraper/tests/test_config.py`.
- **L1 — dedup** (passo 3): `scraper/scraper/normalizer.py`,
  `scraper/tests/test_normalizer.py`, `scraper/tests/test_title_aliases.py`.
- **L2 — Wikidata** (passo 4): `scraper/scraper/metadata.py`, `scraper/tests/test_metadata.py`.
- **L3 — CineGatti** (passi 5-6): `scraper/scraper/connectors/cinegatti.py`,
  `scraper/tests/test_cinegatti.py`, `scraper/tests/fixtures/cinegatti_santangelo_<data>.html`.
- **L4 — Astra** (passo 7): `scraper/scraper/connectors/cinema_astra_san_giustino.py`,
  `scraper/tests/test_cinema_astra_san_giustino.py`,
  `scraper/tests/fixtures/astra_san_giustino_eventi_<data>.html`.
- **L5 — Ed Lewis** (passo 8): `scraper/scraper/connectors/cinema_ed_lewis.py`,
  `scraper/tests/test_cinema_ed_lewis.py`, `scraper/tests/fixtures/ed_lewis_eventi_<data>*.html`.
- **L6 — canarino** (passi 9-11): `scraper/scraper/source_canary.py`,
  `scraper/scraper/canary.py`, `scraper/tests/test_source_canary.py`,
  `scraper/tests/test_canary.py`, `Makefile`.
- **L7 — The Space** (passo 12): solo documenti.

`shared:` `docs/problemi-aperti.md` (L1, L2, L3, L4, L5, L7, chiusura), 
`docs/scraper/architecture.md` (L1, L2, L6), `docs/scraper/copertura.md` (L6, L7, chiusura),
`docs/development.md` (L6, chiusura), `docs/stato-e-diario.md` (chiusura),
`scraper/output/*.json` (chiusura).
L'esecuzione è seriale: un file condiviso ha un solo scrittore per passo, mai due in parallelo.

## Prompt equivalente

```text
Lavora in CinePosto (Windows, PowerShell). Esegui docs/briefs/sprint-a-fiducia-dati/plan.md
partendo dal primo passo con "Stato: TODO"
(Select-String -Path docs/briefs/sprint-a-fiducia-dati/plan.md -Pattern '^- \d+\. .*Stato: TODO').
Un passo per volta, verifica il criterio "done" prima di passare al successivo.

Regole:
- Rispetta il budget delle GET live: Astra max 3 URL, Ed Lewis un probe ?page=2 piu' al massimo
  5 pagine, Sant'Angelo 1 GET, The Space 1-2 GET read-only da Fly. Una sola `make scrape`.
- Non fare seed, deploy, push su upstream, force-push o amend su commit pubblicati.
- Non committare .env*, *.db, .wikidata_cache.json, scraper.log, output/cache/,
  output/history/, node_modules, dist, screenshot o script temporanei.
- I tre scraper/output/*.json si committano solo dopo `validate_output.py` pulito e i conteggi
  locali confrontati con la baseline; altrimenti restano non committati e lo scrivi nel diario.
- Non inventare orari o date: una settimana vuota e' un esito, non un errore.
- Committa un passo per volta, path espliciti con git add, documenti condivisi nello stesso
  commit del codice che li rende veri.
- Gate: make check-console; make lint; docker compose run --rm scraper python -m pytest tests/
  --cov --cov-report=term-missing --cov-fail-under=60;
  docker compose run --rm scraper python validate_output.py.
- Aggiorna docs/stato-e-diario.md e le intestazioni "Verificato su <sha> (<data>)" dei
  documenti toccati nel passo 18.
```

Esecuzione: `/exec docs/briefs/sprint-a-fiducia-dati/plan.md single`

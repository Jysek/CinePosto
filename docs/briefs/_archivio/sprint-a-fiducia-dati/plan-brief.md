# Brief — Sprint a fiducia dati: fonti della programmazione affidabili

> Verificato su `main` (`9aa2809`) il `2026-12-05`. Classe `L`, stile `full`.
> Contesto: [`docs/scraper/copertura.md`](../../scraper/copertura.md),
> [`docs/scraper/architecture.md`](../../scraper/architecture.md),
> [`docs/problemi-aperti.md`](../../problemi-aperti.md).

## Obiettivo

Chiudere i debiti che rendono inaffidabili le fonti della programmazione: Astra San Giustino,
Ed Lewis e Sant'Angelo smettono di essere «sale mute senza spiegazione»; il D+7 del Melies
annunciato in prosa entra in app; la dedup non fonde più un sequel con il primo film; i titoli
urlati trovano l'entità Wikidata. Ogni fonte guadagna un canarino che distingue «sito rotto» da
«sala che non pubblica». The Space/CineMap resta un ripiego solo se la prova dalla produzione
dice che la fonte ufficiale non è leggibile.

## Fatti verificati

- **Repo e albero.** `git rev-parse --short HEAD` → `4297a45`; `git status --porcelain` →
  solo `M scraper/output/films.json`, `M scraper/output/movies.json`, `M scraper/output/showings.json`
  (run precedente, non entra nel commit del brief). Nessuna cartella
  `docs/briefs/sprint-a-fiducia-dati/` esisteva.
- **Astra San Giustino, fixture reale vuota.** La pagina registrata il 2026-11-30 contiene il
  contenitore `view-eventi-astra` (`scraper/tests/fixtures/astra_san_giustino_programmazione.html:312`)
  ma zero `views-row`; il ramo positivo usa un campione inline, non una riga reale
  (`scraper/tests/test_cinema_astra_san_giustino.py:45`). Il debito è in
  `docs/problemi-aperti.md:91`.
- **Astra San Giustino, altre pagine del sito.** La navigazione della stessa fixture espone
  `href="/programmazione/cinema"`, `href="/programmazione/archivio"`,
  `href="/programmazione/teatro"`, `href="/programmazione/corsi"`: esistono pagine ufficiali
  alternative a `/programmazione/` (`Select-String ... -Pattern 'href="/programmazione(/[^"]*)?"'`).
- **Ed Lewis, prima pagina soltanto.** La fixture contiene
  `load-url="https://comune.montone.pg.it/menu/2619123/carica" total="205"`
  (`scraper/tests/fixtures/ed_lewis_eventi.html:696`); il parser legge solo l'attributo
  `:contents` (`scraper/scraper/connectors/cinema_ed_lewis.py:144-156`), cioè i 6 eventi
  incorporati. Il debito è in `docs/problemi-aperti.md:95`.
- **Melies, D+7 già nella fixture.** La fixture del 2026-12-03 contiene
  «Giovedì 10 & venerdì 11 proiezioni ore 15.00 - 16.00 - 18.00 - 21.00» in prosa
  (`scraper/tests/fixtures/cinegatti_melies_2026-12-03.html:724`). Il debito è in
  `docs/problemi-aperti.md:99`.
- **Sant'Angelo, settimana vuota.** La fixture non contiene `ScreeningEvent`
  (`Select-String -Path scraper/tests/fixtures/cinegatti_santangelo.html -Pattern 'ScreeningEvent'`
  → 0 match); le due sale condividono l'adattatore `CineGattiConnector`
  (`scraper/scraper/connectors/cinegatti.py:1-14`) e il connettore distingue view vuota da
  markup rotto.
- **Numeri romani.** `_ROMAN_NUM_SUFFIX` è definito (`scraper/scraper/normalizer.py:14`) ma
  non usato; `_is_numbered_sequel` toglie solo le cifre arabe
  (`scraper/scraper/normalizer.py:134-147`). `test_non_fonde_sequel_con_numeri_romani` è
  `xfail` (`scraper/tests/test_title_aliases.py:125-133`); `test_fuzzy_substring_match` afferma
  oggi che `fuzzy_match("Dune", "Dune Part Two")` è `True`
  (`scraper/tests/test_normalizer.py:77-79`).
- **Wikidata, cache senza versione.** `scraper/.wikidata_cache.json` = 7.151 byte e 17
  sentinelle `__NOT_FOUND__`; la chiave è `normalize_title(title).lower()`
  (`scraper/scraper/metadata.py:129-133`), la sentinella è `_MISS_SENTINEL`
  (`scraper/scraper/metadata.py:32`), la ricerca non normalizza i suffissi di riedizione
  (`scraper/scraper/metadata.py:149-180`). `enrich_film` tenta titolo e titolo normalizzato
  (`scraper/scraper/metadata.py:298-300`). Il debito è in `docs/problemi-aperti.md:30`.
- **The Space, ordine delle fonti.** Il connettore prova l'API ufficiale, poi il ripiego CineMap,
  poi il browser (`scraper/scraper/connectors/thespace.py:112-135`). Il 403 Cloudflare dagli IP
  datacenter e la prova con `CF-RAY` sono in `docs/problemi-aperti.md:59-79`.
- **Canarino solo HTTP.** `healthcheck.py` considera sano ogni status `< 400`
  (`scraper/healthcheck.py:71-87`) ed esegue 25 controlli di endpoint
  (`scraper/healthcheck.py:119-155`); non guarda il contenuto. `make health-sources` legge
  `sources[]` dal dataset di produzione (`Makefile:99-100`), senza soglia di silenzio.
- **Fixture datate già in uso.** Esistono `esperia_home_2026-12-03.html` e
  `cinegatti_melies_2026-12-03.html`: il pattern «fixture datata» è già adottato nel repo.
- **Registro delle sale.** L'elenco ordinato delle 26 sale è `CINEMA_LOCATIONS`
  (`scraper/scraper/config.py`, usato da `scraper/report.py:17-23`).

## Decisioni chiuse il 2026-12-05

1. **Rete.** Domanda: quanto accesso live è autorizzato? Risposta: GET mirate più una run
   completa finale. Conseguenza: Astra ed Ed Lewis si possono chiudere con prove reali; una sola
   `make scrape` è il gate, senza loop e senza seed o deploy.
2. **The Space/CineMap.** Domanda: ripiego accettato o limite? Risposta: prima si cerca una fonte
   ufficiale leggibile da produzione; se non c'è, CineMap resta ripiego accettato e dichiarato.
   Conseguenza: nessun aggregatore terzo, nessuna spesa; i campi non esposti restano «non
   valutabili».
3. **Canarino.** Domanda: che cosa è? Risposta: due livelli. Conseguenza: test offline per fonte
   sui fixture in CI più un controllo live strutturale (selettore, JSON-LD o contenitore
   presente); una fonte a zero spettacoli con struttura intatta è sana.
4. **Numeri romani.** Domanda: quanto ampia è la guardia? Risposta: suffisso romano diretto più
   `parte|capitolo|episodio` seguito da numero arabo o romano. Conseguenza: `Rocky II` non si
   fonde con `Rocky`; il test `xfail` diventa passante e il caso `Dune`/`Dune Part Two` viene
   corretto; gli alias Cars e «La notte fragole» restano.
5. **Wikidata.** Domanda: come si agganciano titoli urlati e riedizioni? Risposta: normalizzare i
   suffissi di riedizione prima della ricerca e versionare la cache. Conseguenza: i 17 miss
   attuali vengono ricercati una volta dopo il cambio; gli alias restano finché un test non
   dimostra il contrario.
6. **Melies D+7.** Domanda: che tipo di prosa si legge? Risposta: pattern stretto «Giorno N
   [& giorno M] proiezioni/spettacolo ore HH.MM - ...». Conseguenza: gli stessi orari vanno a
   ogni giorno nominato e presente nella finestra; un caso ambiguo si scarta con log, senza
   inventare orari.
7. **Sant'Angelo.** Domanda: difetto o settimana vuota? Risposta: settimana vuota legittima.
   Conseguenza: nessuna fonte sostitutiva; fixture rinfrescata e canarino, nessun dato inventato.
8. **Fixture.** Domanda: sostituire o affiancare? Risposta: fixture datata nuova; la vecchia resta
   solo se copre un comportamento diverso. Conseguenza: la prova porta la data e il repo non
   accumula file morti.
9. **Astra San Giustino.** Domanda: dove si cerca la riga vera? Risposta: fino a 3 GET ufficiali
   (`/programmazione/`, `/programmazione/cinema`, `/programmazione/archivio`). Conseguenza: il
   parser migra sulla pagina che elenca davvero eventi datati; le righe dell'archivio diventano
   la fixture reale; se sono vuote tutte e tre, il limite è dichiarato con prova e il canarino
   copre la fonte.
10. **Ed Lewis.** Domanda: quante pagine? Risposta: un probe su `?page=2`; se funziona, fino a
    5 pagine / 30 eventi. Conseguenza: al massimo 5 richieste in più per run; se il parametro è
    ignorato o la finestra non compare, il limite è dichiarato con la prova.
11. **The Space, prova dalla produzione.** Domanda: da dove si testa la raggiungibilità? Risposta:
    una sonda read-only da Fly, 1-2 GET alla pagina venue o all'API ufficiale. Conseguenza:
    nessun aggregatore terzo e nessuno scrape; se `fly ssh` non è disponibile, si legge l'esito
    del prossimo job di produzione.
12. **Silenzio nel canarino.** Domanda: una fonte sana ma a zero da settimane è un guasto?
    Risposta: sì, con cadenza attesa per sala (`settimanale` / `occasionale`) in `config.py`.
    Conseguenza: solo le sale che dovrebbero pubblicare avvisano dopo `SOURCE_SILENCE_DAYS = 14`;
    Ridotto, Frau e le sale occasionali non producono falsi allarmi.
13. **Run completa.** Domanda: cosa resta nel repo? Risposta: una `make scrape`, commit dei JSON
    solo se `validate_output.py` è pulito e non ci sono errori sistemici nuovi; nessun seed e
    nessun deploy. Conseguenza: i tre JSON già modificati vengono sostituiti dall'esito della
    run autorizzata; il ripiego CineMap si valida al prossimo job di produzione, non da un IP
    residenziale.
14. **Numeri romani e «Part Two».** Domanda: come si riconosce un sequel con numero romano o con
    «Part»? Risposta: suffisso romano diretto più il marcatore
    `part|parte|capitolo|episodio|chapter|episode` seguito da numero arabo, romano o parola
    inglese da one a ten. Conseguenza: `Rocky II` non si fonde con `Rocky`,
    `fuzzy_match("Dune", "Dune Part Two")` è `False`, il test `xfail` diventa passante; gli
    alias Cars e «La notte fragole» restano.
15. **Wikidata, forma della query.** Domanda: quali suffissi di riedizione si tolgono? Risposta:
    la coda `- N° anniversario` (anche `20MO`), `(RIED. …)` e `4K`; la ricerca prova il titolo
    intero e poi la variante senza coda; la cache v2 conserva i hit e riscarica solo i miss.
    Conseguenza: i 17 miss attuali vengono ricercati una volta; la chiave di cache resta
    `normalize_title(title).lower()`; dedup e output non cambiano.
16. **Perimetro del canarino offline.** Domanda: tutte le 26 sale anche senza fixture? Risposta:
    sì, una voce per slug con marcatore strutturale; i conteggi attesi solo dove esiste una
    fixture nel repo. PostModernissimo e UCI restano a solo marcatore, senza nuove GET.
    Conseguenza: la struttura è coperta 26/26; i conteggi coprono le fonti con fixture e la
    differenza è dichiarata nel test.
17. **Cadenza attesa per sala.** Domanda: quali sale sono `occasionale`? Risposta: Astra San
    Giustino, Ed Lewis, Ridotto Assisi e Sala Frau; tutte le altre `settimanale`. Conseguenza:
    `SOURCE_SILENCE_DAYS = 14` avvisa solo le 22 settimanali; le 4 occasionali restano coperte
    dalla struttura ma non producono falsi allarmi.
18. **Ruolo di `make health-sources`.** Domanda: il criterio 10 lo usa come gate della run?
    Risposta: è baseline prima del ciclo; il gate è una `make scrape` locale più
    `validate_output.py`, e l'effetto in produzione si osserva al job delle 09:00. Conseguenza:
    nessun deploy nel ciclo; il criterio 10 si legge «nessuna nuova sala muta introdotta»,
    verificata sui JSON locali contro la baseline.
19. **Fixture di Sant'Angelo.** Domanda: la decisione 7 chiede la fixture rinfrescata ma il
    budget elenca solo Astra, Ed Lewis e The Space. Risposta: una GET mirata in più per
    Sant'Angelo, dentro il budget delle «GET mirate». Conseguenza: la fixture datata sostituisce
    quella del 2026-11-30 e la sala resta coperta dal canarino.
20. **Modo di esecuzione.** Domanda: lane parallele o passi in ordine? Risposta: passi in ordine
    (`single`), perché i documenti condivisi (`problemi-aperti.md`, `copertura.md`,
    `architecture.md`, `stato-e-diario.md`) vanno scritti nello stesso commit del codice e la
    run live è una sola. Conseguenza: le lane restano confini di proprietà, non onda parallela.

## Vincoli

- Regole di `AGENTS.md`: italiano in codice, test, commit e documenti; commit atomici; mai
  `--force`; mai push su `upstream`.
- Etica delle fonti: User-Agent del progetto, massimo 1 richiesta/secondo per host, nessun loop.
  Budget del ciclo: Astra San Giustino fino a 3 GET ufficiali, Ed Lewis un probe più al massimo 5
  pagine, Sant'Angelo 1 GET, The Space 1-2 richieste read-only da Fly. Una sola `make scrape`,
  eccezione esplicita alla regola «una run al giorno».
- Nessuna nuova dipendenza e nessuna spesa: Wikidata è gratuita e già limitata; niente proxy,
  licenze CloakBrowser o aggregatori a pagamento.
- Nessun cambio al contratto JSON o API, al DB, al backend o all'app. Nessuna modifica a
  `NOTICE`, `.env`, `data/**` o al materiale d'esame.
- Le fixture non contengono segreti (`scraper/tests/test_fixtures_no_secrets.py`).
- Documentazione aggiornata nello stesso commit del codice; ogni documento vivo porta
  l'intestazione `> Verificato su <commit> (<data>).`.
- Niente scraping di social o WhatsApp per Ed Lewis; la fonte resta l'elenco eventi comunale.

## Criteri di successo

1. Il test di Astra San Giustino usa una fixture **reale e datata** e legge titolo, data e orario
   dal ramo positivo; il campione sintetico sparisce o resta solo come caso unitario dichiarato.
   Prova: `grep -n "VIEW_ROW_SAMPLE" scraper/tests/test_cinema_astra_san_giustino.py` e nome
   della fixture con la data.
2. Ed Lewis: un test dimostra la fusione di due blocchi e la copertura della finestra, oppure
   `docs/problemi-aperti.md` riporta l'esito del probe e il limite. Prova: `make test-scraper` e
   la voce nel registro dei problemi.
3. Melies: il parser sulla fixture `cinegatti_melies_2026-12-03.html` con finestra
   `2026-12-04..2026-12-11` produce il giorno `2026-12-11` con
   `["15:00", "16:00", "18:00", "21:00"]` e nessuno showing fuori dai giorni nominati. Prova:
   `pytest scraper/tests/test_cinegatti.py -k prosa`.
4. Dedup: `match_cross_source("Rocky II", "Rocky")` è `False`,
   `fuzzy_match("Il Padrino Parte II", "Il Padrino")` è `False`,
   `fuzzy_match("Dune", "Dune Part Two")` è `False`; il test `xfail` è rimosso e i casi Cars e
   «La notte fragole» restano verdi. Prova: test dedicati, zero `xfail` su quella voce.
5. Wikidata: un test offline (mock, nessuna rete) prova che un titolo con suffisso di riedizione
   viene cercato nella forma normalizzata e ottiene un `wikidata_id`; un test della cache prova
   che un miss scritto con una versione precedente viene ricercato una volta. Prova:
   `make test-scraper` senza rete.
6. Canarino offline: una voce per ciascuna delle 26 sale, con marcatore strutturale e conteggi
   attesi dalla fixture; `EXPECTED_SOURCES = 26` e il conteggio coincide con `CINEMA_LOCATIONS`.
   Prova: test dedicato e `make test-scraper`.
7. Canarino live: `python scraper/healthcheck.py` (o `make canary`) stampa per ogni fonte esito
   strutturale e «mute da N giorni»; esce `1` su struttura rotta o su una fonte `settimanale`
   silenziosa oltre `SOURCE_SILENCE_DAYS`. Prova: test con risposte mockate e una prova manuale
   documentata.
8. The Space: `docs/scraper/copertura.md` e `docs/problemi-aperti.md` portano il verdetto con
   data e prova (status e `CF-RAY` oppure `200` dalla sonda); se CineMap resta, è chiamato
   «ripiego accettato» e i campi non valutabili sono elencati. Prova: `grep` delle due voci.
9. Documenti nello stesso ciclo: ogni connettore toccato ha la sua scheda in
   `docs/scraper/connettori/` aggiornata o creata; `copertura.md`, `architecture.md`,
   `problemi-aperti.md` e `stato-e-diario.md` sono aggiornati nello stesso commit. Prova:
   `git show --stat` del commit di codice.
10. Gate: `make lint` verde, `make test-scraper` verde, una `make scrape` eseguita una sola volta,
    `python scraper/validate_output.py` pulito, `make health-sources` senza nuove fonti mute
    oltre quelle note. `git diff --name-only` non contiene `NOTICE`, `.env`, `data/**` o
    materiale d'esame, e nessuna dipendenza nuova entra nei requirements.

## Esclusioni

- Backend, app, schema del DB e contratto JSON/API: restano invariati.
- Nuove sale, arene, rassegne e festival: fuori perimetro.
- Rimozione di CineMap, aggregatori terzi (MyMovies, Comingsoon, ...), social, WhatsApp e proxy o
  licenze a pagamento: non sono fonti di questo ciclo.
- Parser generico della prosa CineGatti: si legge solo il pattern deciso; il resto resta non
  valutabile.
- Rimozione automatica di `TITLE_ALIASES`: si rivaluta solo quando l'arricchimento Wikidata
  sarà dimostrato sufficiente.
- Refactor non richiesti, aggiornamento dipendenze e modifiche alla CI al di fuori di quanto
  serve al canarino.
- Seed, deploy, scritture in produzione e crawl completo delle 205 pagine di Ed Lewis.
- App nativa su device o emulatore.

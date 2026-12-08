# Piano — Verifica della programmazione: siti delle sale vs app

> Verificato su `main` (`ad63ce1`) il `2026-11-30`. Classe `M`, stile `full`.
> Contratto e decisioni: [`plan-brief.md`](plan-brief.md). Origine: richiesta utente del
> 2026-11-30 («verifica se i film, gli orari e il resto dei siti dei cinema sono giusti e tutti
> nella mia app»).

## Obiettivo

Confrontare la programmazione pubblicata dai siti delle 8 sale integrate con quella servita in
produzione (`https://cineposto.fly.dev`) nella finestra di 7 date dell'app, e con quella resa
dall'app web. Produrre un referto con prova di ogni differenza; correggere alla causa i soli
difetti confermati, con test di regressione.

## Decisioni operative

Le 13 decisioni chiuse sono nel [`plan-brief.md`](plan-brief.md). In sintesi per chi esegue:

1. Verità = sito ufficiale; CineMap solo come ripiego dichiarato.
2. App = produzione, API + web.
3. Finestra = oggi..+6 (Europe/Rome, calcolata all'esecuzione).
4. Run unica, in mattinata; dopo le 14:00 la giornata odierna è «parziale».
5. Orari esatti `HH:MM`; gli orari passati sono informativi, i futuri mancanti sono difetti.
6. Titoli: match conservativo, ogni delta si giudica a mano, niente `fuzzy_match`.
7. Multi-sala: confronto come insieme; `screen` assente non è un difetto.
8. «Tutti» = elenco esatto delle differenze per ogni coppia (sala, data), non solo i totali.
9. Mezzanotte: si rispetta la data etichettata dal sito.
10. Una richiesta per pagina e una per data sulle API, 1 req/s per host, UA del progetto, nessun loop.
11. Script e snapshot in `%TEMP%`, nel repo solo referto e fix.
12. Test rosso prima, verde dopo; produzione alla run delle 03:00 successiva.
13. Sale non integrate fuori ambito.

## Criteri di successo

- Tabella per tutte e 8 le sale: voci sito, voci app, mancanti, extra, orari diversi, titoli
  diversi, date non pubblicate dal sito.
- Zero righe non giudicate: ogni delta è «ok», «informativo» o un finding con prova.
- UI web: conteggi delle 7 date e delle 8 sale uguali all'API; un dettaglio per sala con gli orari
  attesi; nessuna schermata vuota o errore nuovo in console.
- Ogni fix ha un test che fallisce sul codice vecchio e passa sul nuovo; gate verdi.
- `docs/reviews/verifica-programmazione-<D>.md` committato, con intestazione
  `> Verificato su <sha> (<data>).`; riga in `docs/stato-e-diario.md`.

## Esclusioni

- Cinema non integrati e analisi delle 11 sale «da analizzare».
- Poster, trama, durata, regia (ciclo `scraper-metadati-sale`), salvo il titolo come identità.
- `make scrape`, seed e deploy in produzione senza richiesta esplicita.
- Modifiche alla CI, dipendenze nuove, refactor non richiesti dal fix.

## Materiali dell'audit (fuori dal repo)

Directory di lavoro: `%TEMP%\cineposto-verifica\<D>\` (`<D>` = data di esecuzione `YYYY-MM-DD`).

```
preflight.json          # salute, latest_scraped_at, finestra, decisione go/no-go
app.json                # risposte grezze /cinema, /dataset, /showings?date_from&date_to
app_tuples.json         # [{cinema, date, film, time}] normalizzati
fonti/<sala>/...        # HTML/JSON grezzi, uno per pagina letta
fonti-A.json            # tuple estratte: PostMod, UCI, The Space x2
fonti-B.json            # tuple estratte: Zenith, Castello, Concordia, Metropolis
ui/                     # screenshot e ui.json
diff.md                 # tabella per sala + delta
```

Schema di una tupla (uguale per tutte le fonti):

```json
{
  "cinema_slug": "postmodernissimo",
  "source_url": "https://www.postmodernissimo.com/",
  "fetched_at": "2026-11-30T08:10:00+01:00",
  "extraction": "jsonld | microdata | api | rendered | cinemap",
  "film_title": "Fjord",
  "date": "2026-11-30",
  "time": "16:15"
}
```

Nessuno di questi file si committa.

## Metodo di estrazione per sala

| Sala | Pagina da leggere | Estrazione indipendente | Note |
|---|---|---|---|
| PostModernissimo | `https://www.postmodernissimo.com/` | Playwright: testo visibile della programmazione + screenshot; il payload RSC serve solo a confermare | Non usare il parser del connettore come verità |
| The Space Corciano | `https://www.thespacecinema.it/cinema/corciano/al-cinema` e API `showings/cinemas/{id}/films?showingDate=` | JSON dell'API (`result[].showingGroups[].sessions[]`); se `403`, JSON-LD CineMap | Venue 1027; CineMap «indiretto» |
| The Space Terni | come sopra, venue 1006 | come sopra | Stesso trattamento |
| UCI Perugia | API `.../api/theatres/uci-cinemas-perugia/programming/{date}` | JSON grezzo (`screens[].shows[]`); una chiamata per data | 7 chiamate, 1/s |
| Cinema Zenith | `https://cinemazenith.it/` (fallback `/programmazione-settimana/`) | JSON-LD `ScreeningEvent` con `startDate` e `workPresented.name` | Parser locale, non `schema_org.py` |
| Nuovo Cinema Castello | `https://www.nuovocinemacastello.it/` | JSON-LD `ScreeningEvent` | Idem |
| Cinema Teatro Concordia | `https://www.cineconcordia.it/` | microdata `[itemprop=startDate]` + `workPresented` | Idem |
| Cinema Metropolis | homepage + ogni `/films/<slug>/` linkata | microdata `startDate` + titolo | ~10 richieste, una per film |

Regole comuni: una GET per pagina e una per data sulle API, `timeout` 20 s, un solo retry sul 5xx,
`sleep` 1 s per host, snapshot grezzo prima di ogni parsing. Se una pagina non copre una data, la si
marca «non pubblicata» e non si inventano orari.

## Passi

- 0. Brief e piano committati su `main` | files: docs/briefs/verifica-programmazione/plan-brief.md,docs/briefs/verifica-programmazione/plan.md | done: commit atomico, albero pulito salvo `scraper/output/_prod_films_audit.json` non tracciato | Stato: DONE
- 1. Preflight: salute e freschezza della produzione, calcolo di D e della finestra, decisione go/no-go | files: `%TEMP%\cineposto-verifica\<D>\preflight.json` | done: `GET /health` = `{"status":"ok"}`; `GET /api/v1/dataset` registra `latest_scraped_at`, `age_hours`, `is_stale`, `sources[]`; D e `date_to = D+6` scritti nel preflight; se `is_stale` o ora > 14:00, il preflight dichiara la giornata «parziale» | Stato: DONE
- 2. Snapshot dell'app: una chiamata al range di 7 date, più `/cinema` e `/dataset`; normalizzazione in tuple e conteggi per sala/data | files: `%TEMP%\cineposto-verifica\<D>\app.json,app_tuples.json` | done: il numero di tuple per data/sala coincide con i `showings[]` ricevuti; la somma della finestra è inferiore al totale `dataset` solo per l'ottava data, e la differenza è spiegata nel file | Stato: DONE
- 3. Fonti, lane A: PostModernissimo, UCI, The Space Corciano e Terni | files: `%TEMP%\cineposto-verifica\<D>\fonti\...`, `fonti-A.json` | done: 4/4 sale con almeno una tupla per ogni data pubblicata; ogni tupla ha `source_url`, `fetched_at`, `extraction`; nessuna pagina letta due volte; The Space ufficiale o CineMap dichiarato | Stato: DONE
- 4. Fonti, lane B: Zenith, Castello, Concordia, Metropolis | files: `%TEMP%\cineposto-verifica\<D>\fonti\...`, `fonti-B.json` | done: 4/4 sale con tuple; le date non pubblicate sono elencate; Metropolis ha una richiesta per film linkato, non per la sitemap storica | Stato: DONE
- 5. Diff e giudizio: match per (sala, data, chiave titolo), confronto degli insiemi di orari, classificazione e verifica manuale di ogni delta sui grezzi | files: `%TEMP%\cineposto-verifica\<D>\diff.md` | done: tabella per sala; ogni delta è «confermato» o «falso positivo» con motivo; controlli trasversali eseguiti (fusi/sdoppiati, mezzanotte, sala scambiata, titolo con suffisso) | Stato: DONE
- 6. Passata UI su `https://cineposto.fly.dev` con Playwright | files: `%TEMP%\cineposto-verifica\<D>\ui\...`, `ui.json` | done: per ognuna delle 7 date il numero di card della `MovieGrid` = film distinti dell'API per quella data; per ognuna delle 8 sale il filtro mostra gli stessi film dell'API; un dettaglio per sala mostra gli orari attesi per la data selezionata; 3 ricerche trovano il film; screenshot salvati; errori console nuovi annotati | Stato: DONE
- 7. Referto | files: `docs/reviews/verifica-programmazione-<D>.md` | done: verdetto, metodo (ora, `latest_scraped_at`, fonti indirette), tabella per sala, finding P0/P1/P2 con prova (`URL`, orario, percorso snapshot) e, se c'è codice, `file:riga`; limiti dichiarati; un lettore può riprodurre ogni finding | Stato: DONE
- 8. Fix dei soli difetti confermati, uno per commit logico: test di regressione dal payload salvato, causa nel connettore/backend/app, ri-diff offline della sola sala/data colpita | files: `scraper/scraper/connectors/<sala>.py`,`scraper/tests/<test>.py` (o backend/app secondo la causa) | done: test rosso sul codice vecchio e verde sul nuovo; il ri-diff offline non mostra più il delta; documenti dell'area aggiornati nello stesso commit | Stato: DONE
- 9. Chiusura: problemi aperti, diario, conteggi dei test, gate, push | files: docs/problemi-aperti.md,docs/stato-e-diario.md,AGENTS.md,README.md,docs/panoramica.md,docs/development*.md (solo se i conteggi cambiano) | done: `make lint`, `make test`, `make test-scraper`, `make check-console` verdi (+ `make check-app-web` se tocco l'app); nessun segreto/snapshot nel commit; `main` = `origin/main`; il referto dice che la produzione si allinea alla run delle 03:00 | Stato: DONE

## Criteri di giudizio dei delta

| Classe | Significato | Gravità |
|---|---|---|
| `mancante` | (film, data, orario) futuro sul sito e assente in app | P1; P0 se riguarda un'intera sala o un'intera data |
| `extra` | voce in app che il sito non pubblica per quella data | P1 se la data è pubblicata dal sito; altrimenti «non valutabile» |
| `orario` | stesso film e data, insieme di orari diverso | P1 |
| `titolo` | stesso film riconoscibile, titolo diverso/troncato/suffisso | P2, P1 se il film è un altro |
| `fuso` | due film del sito in una sola scheda dell'app | P1 |
| `sdoppiato` | un film del sito in due schede dell'app | P1 |
| `sala` | voci attribuite alla sala sbagliata (es. Corciano ↔ Terni) | P0 |
| `data` | orario sotto la data sbagliata, in particolare dopo mezzanotte | P1 |
| `informativo` | orario passato sparito dal sito, oppure data non pubblicata dal sito | nessuna |

Un `extra` su una data che il sito non pubblica non è un difetto: lo scraper può averla letta in una
run precedente. Va marcato «non valutabile» e citato nel limite del referto.

## Lanes

- **lane fonti-A** — `worker`: PostModernissimo, UCI, The Space Corciano e Terni (passo 3). Scrive
  solo in `%TEMP%\cineposto-verifica\<D>\`; consegna `fonti-A.json` e i grezzi.
- **lane fonti-B** — `worker`: Zenith, Castello, Concordia, Metropolis (passo 4). Scrive solo nella
  stessa directory, file disgiunti; consegna `fonti-B.json` e i grezzi.
- **lane app-UI** — `worker`: snapshot API e passata Playwright sulla produzione (passi 2 e 6).
  Consegna `app.json`, `app_tuples.json`, `ui.json` e gli screenshot.
- **padre** — preflight (1), schema degli snapshot, merge, diff e giudizio (5), referto (7), fix (8),
  chiusura (9), commit a confini logici. I fix sono sequenziali per non sovrapporre file.
- **shared** — nessun file di repo condiviso. La directory temporanea e lo schema delle tuple sono
  il contratto fra le lane: il padre li crea prima di lanciarle. `scraper/output/_prod_films_audit.json`
  resta non tracciato.

## How to resume

Entry point canonico: `/exec docs/briefs/verifica-programmazione/plan.md auto` (`auto` sceglie
`parallel` solo se le lane sono davvero disgiunte; altrimenti `single`). Il prompt sotto è
equivalente se `/exec` non è disponibile.

Prompt da incollare in una sessione nuova:

```text
Esegui docs/briefs/verifica-programmazione/plan.md dal primo passo con Stato: TODO.
Leggi prima plan-brief.md. Non eseguire make scrape, seed o deploy.
Non committare snapshot, screenshot o scraper/output/_prod_films_audit.json.
```

- Stato dei passi: `Select-String -Path docs\briefs\verifica-programmazione\plan.md -Pattern 'Stato: TODO'`.
- `D` va calcolata all'esecuzione in `Europe/Rome`, non copiata da questo piano.
- Gate del repo: `make lint`, `make test`, `make test-scraper`, `make check-console`; per l'app
  `make check-app-web`. Fallback nativo da `scraper/`: `python -m pytest tests/ -q`,
  `python -m ruff check scraper/ tests/`.
- Produzione: `https://cineposto.fly.dev`; `cineposto.me` non risolve. La home è l'export web Expo
  servito dallo stesso uvicorn.
- Trappola d'ambiente: PowerShell può mostrare `Citt��` o `Ǹ` in console anche su dati UTF-8 sani.
  Scrivere e leggere JSON con `encoding="utf-8"` e giudicare il contenuto, non l'anteprima.
- Trappola d'ambiente: The Space risponde `403` Cloudflare da datacenter e `200` da rete
  residenziale. Se il browser prende la challenge, si usa CineMap e si marca «indiretto»; non si
  insiste con retry.
- Trappola d'ambiente: il daemon Docker può essere spento. Per l'audit bastano Python nativo e
  Playwright; i gate Docker si eseguono dopo, quando serve.
- Trappola d'ambiente: la Home mostra una card per **film**, non per spettacolo. I conteggi UI vanno
  confrontati con i `film.id` distinti dell'API, non con il numero di righe `showings[]`; contare la
  griglia (`MovieGrid`), non il carosello `SwipeableHero`, che ripete gli stessi film.
- Trappola d'ambiente: `GET /showings` senza `date` vale 8 giorni; con `date` vale un giorno. Per
  l'audit usare sempre `date_from=D&date_to=D+6`.
- Primo blocco: passo 1, poi lanciare in parallelo le lane A, B e app-UI; il padre fa il diff solo
  quando tutte e tre hanno consegnato.

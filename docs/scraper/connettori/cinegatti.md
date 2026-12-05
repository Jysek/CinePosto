# CineGatti — scheda connettore (Méliès e Sant'Angelo)

> Verificato su 8c2971b (2026-12-05).

## 1. Identità

Un solo connettore parametrizzato (`CineGattiConnector(name, slug, url)`) serve le due sale:
stessa piattaforma, stesso tema, stesso markup. Due istanze distinte, una per slug.

| Campo | Nuovo Cinema Méliès | Sant'Angelo Cinematografo |
|---|---|---|
| Slug | `cinema-melies` | `sant-angelo-cinematografo` |
| Comune | Perugia | Perugia |
| Indirizzo | Via della Viola 1, 06122 Perugia PG | Via Lucida 6, 06122 Perugia PG |
| Coordinate | `43.111615, 12.392027` | `43.117312, 12.388545` |
| Fonte | `https://www.cinegatti.it/sale/cinema-melies/` | `https://www.cinegatti.it/sale/cinema-sant-angelo/` |

Gli URL `.asp` che comparivano nelle schede di CineMap rispondono `404` (verificato il
2026-11-30): la pagina buona è solo `/sale/<slug>/`. Costanti in `scraper/scraper/config.py`:

```python
CINEGATTI_BASE_URL = "https://www.cinegatti.it"
CINEGATTI_MELIES_URL = f"{CINEGATTI_BASE_URL}/sale/cinema-melies/"
CINEGATTI_SANTANGELO_URL = f"{CINEGATTI_BASE_URL}/sale/cinema-sant-angelo/"
```

## 2. Fonte e tecnica

Pagina HTML statica, **microdata schema.org**: nessun JSON-LD, nessun rendering JS.
Ogni proiezione è un `div[itemtype="https://schema.org/ScreeningEvent"]` con:

- `meta[itemprop=startDate][content="2026-11-30T18:30:00+01:00"]` (e `endDate`);
- `div[itemprop=location][itemtype=MovieTheater]` con indirizzo e prezzo;
- `div[itemprop=workPresented][itemtype=Movie]` con `name`, `image`, `url`,
  `description` (spesso vuota), `duration` ISO (`PT116M`), `director`, `dateCreated`.

Un `Movie` è ripetuto anche come antenato del `ScreeningEvent`: l'estrattore condiviso
gestisce il doppio e fonde i metadati.

Esito del 2026-11-30 con lo User-Agent del progetto:

| Sala | `ScreeningEvent` | Film | Proiezioni | Giorni |
|---|---|---|---|---|
| Méliès | 16 | 6 | 16 | 2026-11-30 → 2026-12-06 |
| Sant'Angelo | 0 | 0 | 0 | nessuna programmazione osservata |

La sonda del **2026-12-05** (fixture `cinegatti_santangelo_2026-12-05.html`) conferma
per Sant'Angelo 0 `ScreeningEvent` e il selettore dei giorni (`sabato 5` … `venerdì 11`) senza
schede film: è una **settimana vuota legittima, nessuna fonte sostitutiva**. La fixture del
2026-11-30 è stata rimossa: la datata la sostituisce e la sala resta coperta dal canarino.

La fixture del 2026-12-03 registra invece 3 film (Lei che brilla nella battaglia, Butterfly Jam,
XLIV Primo Piano sull'Autore) e serve a coprire il titolo troncato e la sua pagina film.

Il connettore non fa richieste extra per la sala vuota: zero `ScreeningEvent` = lista vuota
e nessun errore.

### Prosa D+7 nella scheda film

Oltre ai microdata, la scheda film porta una riga di prosa con gli spettacoli della settimana,
talvolta includendo un giorno senza `ScreeningEvent` (tipico il D+7):

> «Lunedì 07 proiezioni ore 16.00 - 18.00 - 21.00 - Martedì 08 & mercoledì 09 proiezioni
> ore15.00 - 16.30 - 21.00 - Giovedì 10 & venerdì 11 proiezioni ore 15.00 - 16.00 - 18.00 - 21.00»

Il connettore legge questa prosa **prima** di `filter_films_to_dates`, altrimenti il giorno
annunciato solo nel testo verrebbe scartato. Il pattern è volutamente stretto: `Giorno N` oppure
`Giorno N & giorno M`, poi `proiezioni`/`proiezione`/`spettacolo`/`spettacoli`, poi `ore` e una
lista di orari `HH.MM` separati da `-` (anche senza spazio dopo `ore`, es. `ore15.00`). I giorni
sono risolti nella finestra richiesta per numero del mese (il 07 in `2026-12-04..2026-12-11` è
`2026-12-07`); gli orari vanno a **ogni** giorno nominato e presente nella finestra.

Il nome della scheda è letto da `meta[itemprop=name]`: la prosa si abbina al film della stessa
scheda, mai per posizione, e tollera il titolo troncato del listato (`XLIV ...`). Si scartano con
`logger.warning`, senza inventare orari: i blocchi con un giorno inesistente o fuori finestra, gli
orari malformati (ora o minuti fuori range) e le schede il cui nome non corrisponde a un solo film.
Le frasi «il film non è in programmazione» e «Vedi scheda per elenco spettacoli» non combaciano col
pattern e restano ignorate. La prosa è opzionale: se manca (Sant'Angelo, schede senza testo) il
comportamento è quello di prima, solo microdata.

## 3. Implementazione

**File**: `scraper/scraper/connectors/cinegatti.py`
**Classe**: `CineGattiConnector(BaseConnector)`

1. `__init__(name, slug, url)`: le due istanze differiscono solo per questi tre valori.
2. `scrape(today, dates)`:
   - `GET` della pagina `/sale/<slug>/` con `retry_request`, sessione con `PROJECT_USER_AGENT`;
   - `extract_screening_events(html, url, cinema=name, cinema_slug=slug)`;
   - `_apply_prose_showings` legge la prosa della scheda (D+7 compreso) e unisce gli orari
     annunciati, **prima** del filtro per data;
   - `filter_films_to_dates` sulla finestra richiesta;
   - `_resolve_truncated_titles`: per ogni film con titolo tagliato (ellissi finale o `???`)
     legge **una sola** pagina film e sostituisce il titolo con `h1.film-title`, poi
     `og:title`/`<title>` senza il suffisso del sito; un errore è non fatale (warning nei log,
     il titolo della sala resta com'è) e i titoli completi non generano richieste;
   - `fill_synopses_from_film_pages` sulla pagina `/films/<slug>/` del primo spettacolo
     (una GET per trama debole, `base_url=CINEGATTI_BASE_URL`);
   - qualsiasi eccezione di rete/parsing diventa `make_error(..., "scrape", url=...)` e
     `ScrapeResult(errors=[...])`: `scrape()` non solleva.
3. `fetch_film_detail(url)` → `None`: la pagina sala porta già i metadati del `Movie`.

Registrazione delle due istanze in `main.py` (a cura del padre, passo 18), una per cd
`cinema_slug`.

## 4. Insidie note

- **`location.name` è inutilizzabile**: nella fixture registrata il nome del `MovieTheater`
  è mojibake (`Cinema MǸli��s`). Il connettore passa nome e slug espliciti e non legge
  `location.name`, quindi il problema non arriva all'output.
- **Titoli troncati dalla fonte**: il tema taglia i titoli lunghi con `...` o `???`
  (es. `Una giornata maledettamente...`, `XLIV PRIMO PIANO SULL’AUTORE...`). Il connettore
  risolve la forma piena dalla pagina film linkata (`h1.film-title`, poi `og:title`/`<title>`
  senza il suffisso del sito): una richiesta per film troncato, nessuna per i titoli completi.
  Se la pagina film non risponde, il titolo della sala resta com'è e l'errore non è fatale.
- **`director` con spazi e valori sporchi** (`" Ti West."`, `"Kiko.Co"`): è il dato della
  fonte, non viene ripulito oltre `html.unescape`.
- **`description` spesso vuota o una nota breve** («Domenica 22 … Cineforum a cura del FAI»):
  finisce sotto la soglia di sinossi debole e viene sostituita dal primo `article p` della
  pagina film. Un errore su quella pagina resta non fatale (`phase="detail"`).
- **Settimana di 7 giorni** (lunedì → domenica): nessun filtro speciale, basta
  `filter_films_to_dates`.
- Il sito è la piattaforma comune delle due sale: un cambio di tema rompe entrambe le
  istanze insieme, quindi le due fixture vanno ri-registrate nello stesso commit.

## 5. Test

`scraper/tests/test_cinegatti.py`, fixture `tests/fixtures/cinegatti_melies.html`,
`tests/fixtures/cinegatti_santangelo_2026-12-05.html` (settimana vuota, sonda del 2026-12-05) e
`tests/fixtures/cinegatti_melies_2026-12-03.html` + `tests/fixtures/cinegatti_film_xliv.html`
(titolo troncato e pagina film, 2026-12-03).

Test offline su HTTP mockato (`responses`):

- `test_extracts_six_movies_and_sixteen_screenings_from_melies_page`
- `test_parses_screening_dates_and_times_from_microdata`
- `test_groups_multiple_times_into_the_same_day`
- `test_filters_screenings_outside_requested_dates`
- `test_tags_showings_with_the_cinema_name_and_slug_of_the_instance`
- `test_santangelo_page_without_screening_events_returns_empty_list`
- `test_sends_project_user_agent`
- `test_returns_error_result_when_page_unreachable`
- `test_replaces_weak_description_with_first_article_paragraph_of_film_page`
- `test_keeps_original_description_when_film_page_fails`
- `test_resolves_truncated_title_from_linked_film_page` — `XLIV ...` → forma piena dalla
  fixture `cinegatti_film_xliv.html`, una sola richiesta
- `test_does_not_request_film_pages_when_titles_are_complete` — titoli completi → zero richieste
- `test_fetch_film_detail_is_not_needed_for_sale_page_metadata`
- `test_prosa_melies_aggiunge_il_giorno_d7_con_gli_orari_annunciati` — sulla fixture
  `cinegatti_melies_2026-12-03.html` il 2026-12-11 esce con `["15:00", "16:00", "18:00", "21:00"]`
  e nessuno showing fuori dai giorni nominati
- `test_prosa_con_ampersand_aggiunge_gli_orari_a_entrambi_i_giorni` — «& giorno» duplica gli orari
  sui due giorni nominati
- `test_prosa_scarta_il_giorno_fuori_finestra` — giorno non nella finestra → nessun orario aggiunto
- `test_prosa_scarta_il_blocco_con_orario_malformato` — ora/minuti fuori range → blocco scartato
- `test_prosa_assente_lascia_lo_showing_esistente_invariato` — scheda senza prosa → comportamento
  di prima

Esecuzione: `cd scraper && python -m pytest tests/test_cinegatti.py -q`.

## 6. Aggiornamento `copertura.md`

Nello stesso commit: Méliès ✅ (6 film, 16 proiezioni osservate il 2026-11-30);
Sant'Angelo ✅ con nota «nessuna programmazione osservata (2026-11-30)». Entrambe con la
scheda in `connettori/cinegatti.md` e l'URL `/sale/<slug>/` (non `.asp`).

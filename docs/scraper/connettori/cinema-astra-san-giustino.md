# Cinema Teatro Astra (San Giustino) — scheda connettore

> Verificato su `main` (`9501991`, `2026-11-30`) sulla fixture
> `astra_san_giustino_programmazione.html` registrata lo stesso giorno. Nessuna richiesta
> live in questa sessione: la fixture è l'unica prova del formato.

> **Stato**: ✅ con nota — fonte ufficiale letta, ma al 2026-11-30 la pagina
> `Programmazione` non pubblicava eventi (view vuota) · **Passo 22** del piano
> `docs/briefs/copertura-sale-umbria/plan.md`.
>
> La registrazione in `main.py`, la riga in `copertura.md` e il controllo in
> `healthcheck.py` sono del padre (passi 18 e 21): questa lane consegna solo connettore,
> test e scheda.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | Cinema Teatro Astra |
| Slug | `cinema-teatro-astra-san-giustino` |
| Comune | San Giustino (PG) |
| Indirizzo | Via Citernese 1/B, 06016 San Giustino PG |
| Coordinate | `43.5477097, 12.1774431` |
| Sito | `https://www.astrazioni.net` |

Costanti già presenti in `config.py` (passo 2):

```python
ASTRA_SAN_GIUSTINO_NAME = "Cinema Teatro Astra"
ASTRA_SAN_GIUSTINO_SLUG = "cinema-teatro-astra-san-giustino"
ASTRA_SAN_GIUSTINO_BASE_URL = "https://www.astrazioni.net"
ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL = f"{ASTRA_SAN_GIUSTINO_BASE_URL}/programmazione/"
```

**File**: `scraper/scraper/connectors/cinema_astra_san_giustino.py`
**Classe**: `CinemaAstraSanGiustinoConnector(BaseConnector)`
**Funzione pura**: `parse_astra_programmazione(page_html, dates, *, cinema_name, cinema_slug)`

## 2. Metodo: parser dedicato sulla view Drupal

`astrazioni.net` è un **Drupal 7** (tema `sunrise`), non WordPress: la pagina
`/programmazione/` espone la view `view-eventi-astra` (display `page_3`), non una tabella
di orari. Il sito non ha né microdata né JSON-LD `ScreeningEvent`, quindi niente
`SchemaOrgExtractor`: serve un parser HTML dedicato.

Struttura usata (classi **strutturali di Views**, non del tema):

```
div.view-eventi-astra
  └─ div.views-row                      # una riga per evento
       ├─ h1…h6 a  oppure .views-field-title a   → titolo
       └─ testo della riga             → data (gg/mm[/aaaa] o «4 dicembre [2026]») e orari (HH:MM)
```

Regole, per non inventare dati:

- riga senza titolo o senza una data riconoscibile → scartata;
- data senza anno → risolta **dentro la finestra** richiesta, confrontando giorno e mese;
  un evento fuori finestra non produce mai uno showing;
- orari presi dal testo (`21:00`); orario assente = `times` vuoto, mai un orario inventato;
- stesso titolo su più date → un `Film` con uno `Showing` per data;
- `source_url` = primo link interno alla riga (pagina evento).

Politica errori (`scrape()` non solleva):

| Situazione | Esito |
|---|---|
| rete/HTTP | `ScrapeResult.errors` con fase `scrape` e URL della pagina |
| contenitore `.view-eventi-astra` assente | errore di parsing (fase `parse`): il markup è cambiato |
| view presente ma nessuna riga | `[]` senza errori: «nessuna programmazione osservata» |
| righe presenti ma nessuna con titolo+data | errore di parsing (fase `parse`) |

## 3. Fixture e test

`scraper/tests/fixtures/astra_san_giustino_programmazione.html` è la pagina reale del
2026-11-30: la view è **vuota** (0 righe). La home
`astra_san_giustino_home.html` è registrata come contesto e conferma la stessa view vuota.
Quella settimana il cinema non pubblicava eventi, quindi il connettore restituisce `[]`:
è l'esito «fonte verificata, nessuna programmazione osservata» del brief.

`scraper/tests/test_cinema_astra_san_giustino.py`:

- `test_real_programmazione_with_empty_view_produces_no_films` (fixture reale);
- `test_scrape_returns_no_films_and_no_errors_on_the_real_empty_page`;
- `test_ignores_events_outside_the_requested_dates`;
- `test_reads_title_date_and_time_from_a_view_row`;
- `test_resolves_long_italian_date_without_year_inside_the_window`;
- `test_reports_parse_error_when_view_container_is_missing`;
- `test_reports_parse_error_when_rows_have_no_readable_date`;
- `test_returns_error_result_when_programmazione_is_unreachable`;
- `test_sends_project_user_agent`;
- `test_fetch_film_detail_is_not_needed`.

**Scostamento dichiarato**: la fixture reale non contiene righe, quindi il ramo positivo
(titolo, data, orario) è esercitato da un **campione minimo di markup Views** scritto nel
test (`VIEW_ROW_SAMPLE`), non da una riga catturata. Quando il cinema pubblica eventi, la
prima riga reale va registrata come fixture e il campione sostituito: se il tema cambia
le classi, i test restano verdi ma il connettore no.

## 4. Insidie note

- **View vuota oggi**: zero righe non significa parser rotto. Il connettore distingue
  «view vuota» (0 righe → `[]`) da «view assente» (errore), così il monitoraggio non
  confonde una settimana senza eventi con un restyling.
- **Classi del tema**: non usare `view-display-id-*` come unica ancora; il selettore è la
  classe `view-eventi-astra`, che sopravvive ai cambi di display.
- **Nessuna trama**: le pagine evento sono schede di spettacolo, non di film. Non si
  chiama `fill_synopses_from_film_pages`: la descrizione resta `None` e la trama arriva
  dagli arricchimenti Wikidata, non dall'evento.
- **Data senza anno**: risolta solo se cade nella finestra; un evento di dicembre letto a
  gennaio non viene anticipato di un anno.
- **Un solo URL**: `www.astrazioni.net` con `www`; il canonical della pagina è
  `/programmazione` senza slash finale, ma il redirect non è stato verificato live.

## 5. Aggiornamento `copertura.md` (a cura del padre)

Riga della sala: `Cinema Teatro Astra (San Giustino)` → ✅ con nota «nessuna programmazione
osservata (2026-11-30)», fonte `astrazioni.net/programmazione/`.

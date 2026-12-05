# Cinema Teatro Astra (San Giustino) — scheda connettore

> Verificato su `3438f8a` (`2026-12-05`). Prove: fixture dell'archivio 2025
> `astra_san_giustino_eventi_2026-12-05.html` (31.706 byte) per il markup reale e fixture
> della pagina corrente vuota `astra_san_giustino_programmazione.html`.

> **Stato**: ✅ con nota — il parser legge il markup reale delle date, ma al 2026-12-05 la
> pagina `Programmazione` corrente era vuota (2 pagine su 3) e l'archivio si fermava al
> 2025. La sala resta occasionale; nessun orario inventato.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | Cinema Teatro Astra |
| Slug | `cinema-teatro-astra-san-giustino` |
| Comune | San Giustino (PG) |
| Indirizzo | Via Citernese 1/B, 06016 San Giustino PG |
| Coordinate | `43.5477097, 12.1774431` |
| Sito | `https://www.astrazioni.net` |

Costanti in `config.py`:

```python
ASTRA_SAN_GIUSTINO_NAME = "Cinema Teatro Astra"
ASTRA_SAN_GIUSTINO_SLUG = "cinema-teatro-astra-san-giustino"
ASTRA_SAN_GIUSTINO_BASE_URL = "https://www.astrazioni.net"
ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL = f"{ASTRA_SAN_GIUSTINO_BASE_URL}/programmazione/"
```

**File**: `scraper/scraper/connectors/cinema_astra_san_giustino.py`
**Classe**: `CinemaAstraSanGiustinoConnector(BaseConnector)`
**Funzione pura**: `parse_astra_programmazione(page_html, dates, *, cinema_name, cinema_slug)`

## 2. Metodo: parser dedicato sui gruppi datati della view Drupal

`astrazioni.net` è un **Drupal 7** (tema `sunrise`), non WordPress: la pagina
`/programmazione/` espone la view `view-eventi-astra`, non una tabella di orari. Il sito
non ha né microdata né JSON-LD `ScreeningEvent`, quindi niente `SchemaOrgExtractor`: serve
un parser HTML dedicato. Le sonde del 2026-12-05 hanno mostrato che la pagina che elenca
davvero eventi datati è `/programmazione/archivio`; il connettore resta però sulla pagina
ufficiale corrente `/programmazione/`.

Markup reale letto (classi **strutturali di Views**, non del tema):

```
div.view-eventi-astra
  └─ div.view-content
       ├─ h3                                   → data del gruppo (gg/mm/aaaa)
       └─ div
            └─ div.views-field.views-field-nothing
                 ├─ h4 > a                     → titolo e URL dell'evento
                 └─ span[property="dc:date"]
                      content="2025-12-16T21:00:00+00:00"  → orario
                      testo "21:00"             → ripiego se `content` manca
```

Regole, per non inventare dati:

- la data è quella dell'`h3` che apre il gruppo; un evento fuori finestra non produce mai
  uno showing;
- il titolo è il link dentro `h4` (ripiego sulle altre intestazioni); un blocco senza
  titolo o senza il gruppo datato non è leggibile;
- gli orari vengono dal `dc:date` (attributo ISO o, in mancanza, testo `HH:MM`); orario
  assente = `times` vuoto, mai un orario inventato;
- stesso titolo su più date → un `Film` con uno `Showing` per data;
- `source_url` = link dell'`h4` (poi primo link interno al blocco).

Politica errori (`scrape()` non solleva):

| Situazione | Esito |
|---|---|
| rete/HTTP | `ScrapeResult.errors` con fase `scrape` e URL della pagina |
| contenitore `.view-eventi-astra` assente | errore di parsing (fase `parse`): il markup è cambiato |
| contenitore presente ma zero blocchi evento | `[]` senza errori: «nessuna programmazione osservata» |
| blocchi presenti ma nessuno con titolo+data | errore di parsing (fase `parse`) |

## 3. Fixture e test

`scraper/tests/fixtures/astra_san_giustino_eventi_2026-12-05.html` è la pagina reale
`/programmazione/archivio` registrata il 2026-12-05: 8 gruppi `h3` datati (dal `07/11/2025`
al `16/12/2025`), 8 blocchi `.views-field-nothing` e 8 titoli. È l'**archivio 2025**, usato
solo per esercitare il parser sul markup reale: non è la programmazione corrente.

`scraper/tests/fixtures/astra_san_giustino_programmazione.html` è la pagina corrente
registrata lo stesso giorno: la view `view-eventi-astra` è **vuota** (0 gruppi), quindi il
connettore restituisce `[]` senza errori.

`scraper/tests/test_cinema_astra_san_giustino.py`:

- `test_reads_title_date_and_time_from_the_archived_events_fixture` — legge
  «Put your soul on your hand and walk», `2025-12-16`, `["21:00"]` e l'URL dell'evento;
- `test_reads_only_the_dated_groups_inside_the_window` — con finestra
  `2025-12-01..2025-12-20` restano solo il 2, il 5 e il 16 dicembre;
- `test_archived_events_outside_the_window_produce_no_films` — con la finestra corrente
  2026 la lista è vuota;
- `test_programmazione_without_date_groups_returns_empty_list` — la pagina corrente senza
  gruppi restituisce `[]`;
- `test_raises_when_event_blocks_have_no_readable_date` — blocchi senza `h3` → `ValueError`;
- `test_scrape_returns_no_films_and_no_errors_on_the_real_empty_page`;
- `test_reports_parse_error_when_view_container_is_missing`;
- `test_returns_error_result_when_programmazione_is_unreachable`;
- `test_sends_project_user_agent`;
- `test_fetch_film_detail_is_not_needed`.

Nessun campione sintetico nel ramo positivo: titolo, data e orario vengono dalla fixture
datata dell'archivio. Il solo markup sintetico rimasto è quello del caso rotto (blocco
senza data), che deve sollevare.

## 4. Insidie note

- **Fonte corrente vuota**: al 2026-12-05 `/programmazione/` e `/programmazione/cinema`
  restituivano il contenitore senza gruppi datati, mentre `/programmazione/archivio`
  elencava eventi del 2025. Zero gruppi non significa parser rotto: il connettore
  distingue «view senza blocchi» (`[]`) da «blocchi illeggibili» (errore).
- **Archivio fermo al 2025**: la fixture datata serve a verificare il parser, non a
  dedurre la programmazione del 2026; nessun evento d'archivio entra nella finestra
  corrente.
- **Classi del tema**: non usare `view-display-id-*` come unica ancora; il selettore è la
  classe `view-eventi-astra`, che sopravvive ai cambi di display.
- **Nessuna trama**: le pagine evento sono schede di spettacolo, non di film. Non si
  chiama `fill_synopses_from_film_pages`: la descrizione resta `None` e la trama arriva
  dagli arricchimenti Wikidata, non dall'evento.
- **Anno nella data**: l'`h3` dell'archivio porta sempre `gg/mm/aaaa`; una data senza anno
  resta risolta solo se cade nella finestra, senza anticipare o posticipare l'evento.
- **Un solo URL**: `www.astrazioni.net` con `www`; il canonical della pagina è
  `/programmazione` senza slash finale.

## 5. Aggiornamento `copertura.md` (a cura del padre)

Riga della sala: `Cinema Teatro Astra (San Giustino)` → ✅ con nota «parsing verificato
sull'archivio 2025; programmazione corrente vuota il 2026-12-05 (2 pagine su 3)», fonte
`astrazioni.net/programmazione/`.

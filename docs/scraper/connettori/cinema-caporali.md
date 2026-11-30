# Nuovo Cinema Caporali — scheda connettore

> Verificato su `main` (`eff6937`) il `2026-11-30`: fixture reale della homepage,
> microdata `ScreeningEvent` letti da `SchemaOrgExtractor`, test offline verdi.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | **Nuovo Cinema Caporali** |
| Slug | `cinema-caporali` |
| Comune | Castiglione del Lago (PG) |
| Sito | `https://www.nuovocinemacaporali.it` |
| Fonte | homepage `/`, microdata schema.org |

Costanti in `scraper/scraper/config.py`:

```python
CAPORALI_NAME = "Nuovo Cinema Caporali"
CAPORALI_SLUG = "cinema-caporali"
CAPORALI_BASE_URL = "https://www.nuovocinemacaporali.it"
CAPORALI_URL = f"{CAPORALI_BASE_URL}/"
```

## 2. Fonte e tecnica

WordPress (tema `nctcc25`) con `robots.txt` Yoast: `User-agent: *`, `Disallow:` vuoto.
Il `www` risponde `301` verso l'host senza prefisso; `requests` segue il redirect, quindi
l'URL in config resta valido.

La homepage espone la settimana in **microdata schema.org**:

- una tabella con una cella per giorno (`LUN 30`, `MAR 1`, …);
- ogni cella contiene `div[itemtype="http://schema.org/ScreeningEvent"]` con
  `time[itemprop=startDate][datetime]` e `meta[itemprop=workPresented][content]`;
- il `Movie` è un antenato dello `ScreeningEvent`, con `span[itemprop=name]` e
  `director` in un `Person` annidato.

È la variante microdata già gestita dall'estrattore condiviso: il connettore non ha un
parser proprio.

Esito del 2026-11-30: 4 film, **9 `ScreeningEvent`**, date 2026-11-30 e 2026-12-01.
Le etichette `VOST`/`sottotitoli` sono presenti nel markup ma fuori microdata: non
entrano in `Film`/`Showing`.

## 3. Implementazione

**File**: `scraper/scraper/connectors/cinema_caporali.py`
**Classe**: `NuovoCinemaCaporaliConnector(BaseConnector)`

1. `scrape(today, dates)` fa una sola GET della homepage con `retry_request` e
   `PROJECT_USER_AGENT`.
2. `extract_screening_events(html, CAPORALI_BASE_URL, cinema=…, cinema_slug=…)` restituisce
   i `Film`.
3. `filter_films_to_dates` applica la finestra richiesta.
4. `fetch_film_detail` → `None`: la homepage porta già ciò che serve.

Un errore di rete/parsing finisce in `ScrapeResult.errors` con fase `scrape`; non solleva.

## 4. Insidie note

- **`workPresented` è una `meta content`, non un `Movie` annidato**: l'estrattore condiviso
  legge il titolo da lì e usa il `Movie` antenato solo per i metadati disponibili.
- **Regia**: `director` è un `Person` con `meta[itemprop=name]`; l'estrattore attuale non
  scende nel `Person` annidato, quindi `Film.director` resta `None`. Non è un dato
  necessario alla programmazione: se serve, va esteso l'estrattore condiviso, non il
  connettore.
- **Nessun `source_url` nel `Movie`**: l'URL della scheda film è nel link della cella
  titolo, ma l'estrattore non lo legge. Il connettore non inventa un `source_url`.
- **Entità HTML nei titoli** (`&#8211;`, `L&#8217;`): le decodifica già l'estrattore.

## 5. Test

`scraper/tests/test_cinema_caporali.py`, fixture
`scraper/tests/fixtures/caporali_home.html`, tutti offline con `responses`.

- `test_extracts_four_films_and_nine_screening_events`
- `test_parses_fjord_showings_by_date_and_time`
- `test_decodes_html_entities_in_titles`
- `test_filters_events_outside_requested_dates`
- `test_returns_error_result_when_homepage_unreachable`
- `test_sends_project_user_agent`
- `test_fetch_film_detail_is_not_needed`

## 6. Registrazione

Il connettore va istanziato in `scraper/scraper/main.py` dal passo di integrazione del piano;
la riga in `docs/scraper/copertura.md` e il controllo in `healthcheck.py` sono a carico dello
stesso passo. Questa lane non li tocca.

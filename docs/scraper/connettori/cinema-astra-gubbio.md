# Cinema Astra (Gubbio) — scheda connettore

> Verificato su `main` (`eff6937`) il `2026-11-30`: fixture reale della homepage,
> parser HTML statico, test offline verdi. Il sito non espone dati strutturati con
> gli spettacoli.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | **Cinema Astra Gubbio** |
| Slug | `cinema-astra-gubbio` |
| Comune | Gubbio (PG) |
| Indirizzo | Via Giovanni Ansidei 47/c, 06024 Gubbio PG |
| Coordinate | `43.3517003, 12.5804433` |
| Sito | `https://www.cinemaastra.com` |
| Fonte | homepage `/`, tab settimanali + schede film |

Costanti in `scraper/scraper/config.py`:

```python
ASTRA_GUBBIO_NAME = "Cinema Astra"
ASTRA_GUBBIO_SLUG = "cinema-astra-gubbio"
ASTRA_GUBBIO_BASE_URL = "https://www.cinemaastra.com"
ASTRA_GUBBIO_URL = f"{ASTRA_GUBBIO_BASE_URL}/"
ASTRA_GUBBIO_MOVIES_URL = f"{ASTRA_GUBBIO_BASE_URL}/movies/"
```

Il nome pubblico della scheda (`CINEMA_LOCATIONS` → `cinemas.json`) è **Cinema Astra
Gubbio**, come nel titolo e nell'Open Graph del sito; `ASTRA_GUBBIO_NAME` resta
l'etichetta interna del connettore.

## 2. Fonte e tecnica

WordPress con tema `specto` e `sitemap_index.xml` Yoast. `robots.txt`: `User-agent: *` con
`Disallow:` vuoto, quindi la homepage è leggibile.

La homepage contiene già la settimana:

- una lista di tab `Lun 23`, `Mar 24`, … `Dom 29` (giorno della settimana + giorno del mese);
- sotto ogni tab, le schede `div.row.movie-tabs` con titolo (`h3`), genere (`span.title`),
  trama (`p`), poster, durata (`.running-time`) e gli orari in `ul.show-times`;
- ogni orario è un `li` con la classe del giorno (`li.fri-time`, `li.sat-time`, …) e uno o
  più `span.time`.

Non ci sono JSON-LD o microdata `ScreeningEvent`: il parser è dedicato a questo tema.
La pagina `/movies/<slug>/` è la scheda del film, ma non serve alla pipeline: i metadati
utili sono già nella homepage.

Esito del 2026-11-30: 4 film, 10 proiezioni nella settimana 23→29 novembre 2026
(`Lun` e `Gio` vuoti), tab con orari da `Mar 24` a `Dom 29`.

## 3. Implementazione

**File**: `scraper/scraper/connectors/cinema_astra_gubbio.py`
**Classe**: `CinemaAstraGubbioConnector(BaseConnector)`

1. `scrape(today, dates)` fa **una sola GET** della homepage con `retry_request` e
   `PROJECT_USER_AGENT`.
2. `_week_dates_from_home` legge i tab e ricava la data ISO di ogni giorno. L'anno non è
   scritto nella pagina: il giorno del mese del lunedì viene risolto sul mese più vicino a
   `today`, così funzionano anche il cambio mese e il cambio anno.
3. `_parse_films` legge ogni scheda una volta, ricava la data dal **prefisso della classe**
   (`fri-time` → `Fri` → data del tab) e deduplica le schede ripetute per titolo.
4. `filter_films_to_dates` chiude sulla finestra richiesta.
5. `fetch_film_detail` → `None`: nessuna pagina di dettaglio da leggere.

Gli errori di rete sulla homepage finiscono in `ScrapeResult.errors` con fase `scrape`;
una scheda malformata produce un errore `parse` non fatale e le altre proseguono.

## 4. Insidie note

- **Il contenitore del tab non è la data.** La stessa scheda film è ripetuta sotto ogni
  `div#Fri`, `div#Sat`, … e contiene tutti gli orari della settimana. La data va presa dal
  prefisso della classe `li.<day>-time`, non dal `div` che la contiene.
- **Nessun anno nel markup.** Non cablare il 2026: usare `today` e il giorno del mese dei
  tab. Il fixture è stato letto il 30 novembre 2026 ma mostra la settimana 23→29.
- **`span.title` è il genere**, non il titolo: il titolo sta nell'`h3`.
- **Orari ripetuti**: le schede si duplicano per ogni tab; il connettore deduplica per
  titolo normalizzato e unisce gli orari.
- **`span.time` con classe `past`**: è solo styling, l'orario resta valido.

## 5. Test

`scraper/tests/test_cinema_astra_gubbio.py`, fixture
`scraper/tests/fixtures/astra_home.html`, tutti offline con `responses`.

- `test_extracts_four_films_and_their_week_screenings`
- `test_maps_day_class_to_date_and_time`
- `test_extracts_genre_duration_poster_and_film_url`
- `test_filters_screenings_outside_requested_dates`
- `test_resolves_tab_day_numbers_against_today`
- `test_returns_error_result_when_homepage_unreachable`
- `test_sends_project_user_agent`
- `test_fetch_film_detail_is_not_needed`

## 6. Registrazione

Il connettore va istanziato in `scraper/scraper/main.py` dal passo di integrazione del piano;
la riga in `docs/scraper/copertura.md` e il controllo in `healthcheck.py` sono a carico dello
stesso passo. Questa lane non li tocca.

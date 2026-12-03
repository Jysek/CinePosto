# Cinema Sala Frau — scheda connettore

> Verificato su `main` (`eff6937`) il `2026-11-30`: fixture reali della categoria e della
> pagina film, parser HTML statico, test offline verdi. Gli orari **non** sono nella
> homepage né nella categoria: vanno letti nella pagina film.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | **Cinema Sala Frau** |
| Slug | `cinema-sala-frau` |
| Comune | Spoleto (PG) |
| Indirizzo | Vicolo San Filippo 19, 06049 Spoleto PG |
| Coordinate | `42.7347318, 12.7368038` |
| Sito | `https://cinemasalafrau.it` (**senza `www`**: il certificato TLS non copre il prefisso) |
| Fonte | `/category/in-programmazione/` + una pagina per film |

Indirizzo dal sito ufficiale («Vicolo San Filippo 19, Spoleto (PG)»); coordinate del
nodo OSM «Sala Frau» (`amenity=cinema`, Nominatim).

Costanti in `scraper/scraper/config.py`:

```python
FRAU_NAME = "Cinema Sala Frau"
FRAU_SLUG = "cinema-sala-frau"
FRAU_BASE_URL = "https://cinemasalafrau.it"
FRAU_URL = f"{FRAU_BASE_URL}/"
FRAU_PROGRAMMAZIONE_URL = f"{FRAU_BASE_URL}/category/in-programmazione/"
```

## 2. Fonte e tecnica

WordPress con tema `salient` e `sitemap_index.xml` Yoast. `robots.txt`:
`User-agent: *`, `Disallow:` vuoto.

La pagina `/category/in-programmazione/` elenca le schede film (un `article` per film con
`h3.title > a`), ma **non contiene orari**. Gli orari stanno nel corpo della pagina film,
in testo semplice:

```html
<p><strong>SABATO 28 NOV</strong> ore 16.30/18.30/21.00<br />
<strong>DOMENICA 29 NOV</strong> ore 16.30/18.30/21.00<br />
<strong>LUNEDÌ 30 NOV</strong> ore 16.30/18.30/21.00</p>
```

Verificato il 2026-11-30 sulla pagina `https://cinemasalafrau.it/hexe/`: 3 giorni,
3 orari al giorno. Il fixture della categoria contiene un solo film, quindi il
connettore fa 2 richieste in quella settimana: categoria + pagina film.

## 3. Implementazione

**File**: `scraper/scraper/connectors/cinema_sala_frau.py`
**Classe**: `CinemaSalaFrauConnector(BaseConnector)`

1. `scrape(today, dates)` fa una GET della categoria con `retry_request` e
   `PROJECT_USER_AGENT`.
2. `_collect_film_urls` tiene solo i link `article .title a` dello stesso host, senza
   duplicati: la sidebar "Recent Posts" non entra.
3. Per ogni film fa **una GET** della pagina (massimo una per film) e `_extract_film`
   legge titolo (`h1.entry-title`, che nel tema è fuori da `article`), trama e righe
   `SABATO 28 NOV ore 16.30/18.30/21.00`.
4. `filter_films_to_dates` applica la finestra richiesta.
5. `fetch_film_detail` → `None`: la pagina film è già stata letta per gli orari.

L'anno non è scritto nella pagina: `_resolve_date` compone giorno+mese sull'anno più
vicino a `today` (finestra di 180 giorni), così il passaggio dicembre/gennaio funziona
senza valori cablati.

Un errore sulla categoria chiude con un errore `scrape`; una pagina film rotta produce un
errore `detail` e le altre proseguono. Nessuna eccezione esce da `scrape()`.

## 4. Insidie note

- **La homepage e la categoria non hanno orari.** Chi parte da lì non trova nessuno
  spettacolo: il percorso corretto è categoria → pagina film. La fixture
  `sala_frau_home.html` resta come prova che la home non è la fonte.
- **`www` rompe il TLS**: usare sempre `https://cinemasalafrau.it`, mai
  `https://www.cinemasalafrau.it`.
- **Titolo fuori da `article`**: il tema mette `h1.entry-title` in `#page-header-bg`;
  cercare l'`h1` nella pagina, non dentro l'articolo.
- **Anno assente**: non cablare il 2026.
- **Orari con il punto** (`16.30`): normalizzare a `16:30` prima di creare `Showing`.
- **Costo**: una GET per film. La categoria del 2026-11-30 ne linkava uno solo; se in
  futuro crescono, il limite resta una richiesta per film e una run al giorno.

## 5. Test

`scraper/tests/test_cinema_sala_frau.py`, fixture
`scraper/tests/fixtures/sala_frau_programmazione.html` e
`scraper/tests/fixtures/sala_frau_film.html`, tutti offline con `responses`.

- `test_collects_only_the_film_linked_from_the_programming_page`
- `test_extracts_showtimes_from_film_page`
- `test_scrape_requests_listing_then_one_page_per_film`
- `test_filters_showtimes_outside_requested_dates`
- `test_continues_when_one_film_page_fails`
- `test_returns_error_result_when_listing_unreachable`
- `test_sends_project_user_agent`
- `test_fetch_film_detail_is_not_needed`

## 6. Registrazione

Il connettore va istanziato in `scraper/scraper/main.py` dal passo di integrazione del piano;
la riga in `docs/scraper/copertura.md` e il controllo in `healthcheck.py` sono a carico dello
stesso passo. Questa lane non li tocca.

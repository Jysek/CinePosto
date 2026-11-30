# Cinema Esperia — scheda connettore

> Verificato sulla fixture `esperia_home.html` scaricata il `2026-11-30` con lo User-Agent del
> progetto. La programmazione osservata copre il 1 e il 2 dicembre 2026.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | **Cinema Esperia** |
| Slug | `cinema-esperia` |
| Comune | Bastia Umbra (PG) |
| Sito | `https://www.cinemaesperiabastia.it` |
| Connettore | `scraper/scraper/connectors/cinema_esperia.py` |

Costanti in `config.py`: `ESPERIA_NAME`, `ESPERIA_SLUG`, `ESPERIA_BASE_URL`, `ESPERIA_URL`.

## 2. Fonte

- **URL letto**: `https://www.cinemaesperiabastia.it/` (una sola richiesta per run).
- **Tecnica**: microdata schema.org `ScreeningEvent`, con il `Movie` annidato dentro
  `workPresented`. La fixture contiene **10 eventi** su **4 film** nei giorni 2026-12-01 e
  2026-12-02.
- **Parser**: nessun parser dedicato. Il connettore scarica l'HTML e delega a
  `extract_screening_events`; il filtro per data usa `filter_films_to_dates`; le trame deboli
  sono completate da `fill_synopses_from_film_pages` (una richiesta per film, pagina
  `/films/<slug>/`).

Esempio reale del markup (semplificato):

```html
<div class="dayshowtime" itemscope itemtype="http://schema.org/ScreeningEvent">
  <div itemprop="workPresented" itemscope itemtype="http://schema.org/Movie">
    <meta content="La notte delle fragole" itemprop="name" />
    <meta content="https://www.cinemaesperiabastia.it/films/la-notte-delle-fragole/" itemprop="url" />
    <meta content="Alessandro Genovesi" itemprop="director" />
  </div>
  <span content="2026-12-01T18:00:00+00:00" itemprop="startDate">18:00</span>
</div>
```

## 3. Insidie

- **`startDate` con offset `+00:00`** anche se l'orario mostrato è quello di sala. L'estrattore
  legge l'ora di parete e il connettore **non riconverte** il fuso: gli orari emessi sono quelli
  visibili sul sito (es. `18:00`, `21:30`).
- **Durata malformata**: la fixture pubblica `PT84 minM`, cioè prefisso ISO con corpo
  irriconoscibile. `_iso_duration_to_minutes` restituisce `None`: meglio nessuna durata che una
  stringa che il normalizer scarterebbe comunque.
- **Trame deboli**: le `description` della home sono one-liner sotto i 150 caratteri, quindi
  ogni run legge una pagina film per completarle. Un errore sulla pagina film è non fatale
  (`phase="detail"`), il film resta con la descrizione originale.
- **Finestra corta**: la fixture copre due giorni; il connettore non inventa date fuori da
  `filter_films_to_dates`.
- Nessuna classe CSS del tema viene usata dal parser: si leggono solo gli attributi `itemprop`.

## 4. Test

`scraper/tests/test_cinema_esperia.py` (offline, fixture reale + HTTP mockato):

- `test_returns_four_films_from_ten_screenings_in_fixture` — 4 film e 10 orari;
- `test_returns_real_times_for_la_notte_delle_fragole_on_both_days` — date e orari reali;
- `test_filters_events_outside_requested_dates` — filtro per data;
- `test_tags_showings_with_cinema_name_and_slug` — nome e slug sugli `Showing`;
- `test_returns_no_duration_when_iso_duration_is_malformed` — durata `PT84 minM` → `None`;
- `test_returns_error_result_when_homepage_unreachable` — `scrape()` non solleva, errore in
  `ScrapeResult.errors` con `phase="scrape"`;
- `test_replaces_weak_synopsis_with_film_page_paragraph` — trama dalla pagina film e UA del
  progetto.

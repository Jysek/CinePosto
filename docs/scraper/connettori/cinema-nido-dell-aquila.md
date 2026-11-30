# Cinema Nido dell'Aquila — scheda connettore

> Verificato sulla fixture `nido_home.html` scaricata il `2026-11-30` con lo User-Agent del
> progetto. La programmazione osservata copre dal 1 al 6 dicembre 2026.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | **Cinema Nido dell'Aquila** |
| Slug | `cinema-nido-dell-aquila` |
| Comune | Todi (PG) |
| Sito | `https://www.cinemanidodellaquila.it` |
| Connettore | `scraper/scraper/connectors/cinema_nido_dell_aquila.py` |

Costanti in `config.py`: `NIDO_NAME`, `NIDO_SLUG`, `NIDO_BASE_URL`, `NIDO_URL`.

## 2. Fonte

- **URL letto**: `https://www.cinemanidodellaquila.it/` (una sola richiesta per run).
- **Tecnica**: microdata schema.org `ScreeningEvent`, con il `Movie` annidato dentro
  `workPresented`. La fixture contiene **14 eventi** su **4 film** nei giorni 2026-12-01 →
  2026-12-06.
- **Parser**: nessun parser dedicato. Il connettore scarica l'HTML e delega a
  `extract_screening_events`; il filtro per data è delegato a `filter_films_to_dates`; le trame
  deboli sono completate da `fill_synopses_from_film_pages` (pagina `/films/<slug>/`).

Esempio reale del markup (semplificato):

```html
<div class="w_film_showtime_cont" itemscope itemtype="http://schema.org/ScreeningEvent">
  <div itemprop="workPresented" itemscope itemtype="http://schema.org/Movie">
    <meta content="LOOK BACK" itemprop="name" />
    <meta content="https://www.cinemanidodellaquila.it/films/look-back/" itemprop="url" />
    <meta content="PT100M" itemprop="duration" />
  </div>
  <div class="w_film_showtime" content="2026-12-05T16:30:00+01:00" itemprop="startDate">16:30</div>
</div>
```

## 3. Insidie

- **Titoli in maiuscolo** (`LA NOTTE FRAGOLE`, `LOOK BACK`): il connettore non li normalizza
  in maiuscolo/minuscolo, li lascia come li espone la fonte; la deduplica usa
  `normalize_title`.
- **Apostrofo nel nome della sala** (`Cinema Nido dell'Aquila Todi` nel markup): il nome usato
  sugli `Showing` arriva da `config.py`, non dal `location.name` della pagina.
- **Durata ISO** `PT91M` / `PT100M`: convertita in `"91 min"` / `"100 min"`.
- **Trame deboli**: le `description` della home sono one-liner sotto i 150 caratteri, quindi
  ogni run legge una pagina film per completarle. Un errore sulla pagina film è non fatale
  (`phase="detail"`).
- **Più giorni nella stessa pagina**: gli eventi coprono sei giorni; il filtro per data resta
  nel connettore e non nell'estrattore.
- Nessuna classe CSS del tema viene usata dal parser: si leggono solo gli attributi `itemprop`.

## 4. Test

`scraper/tests/test_cinema_nido_dell_aquila.py` (offline, fixture reale + HTTP mockato):

- `test_returns_four_films_from_fourteen_screenings_in_fixture` — 4 film e 14 orari;
- `test_returns_full_week_of_times_for_succedera_questa_notte` — date e orari reali su 4 giorni;
- `test_filters_events_outside_requested_dates` — filtro per data;
- `test_reads_duration_in_minutes_from_iso_value` — `PT100M` → `"100 min"`;
- `test_tags_showings_with_cinema_name_and_slug` — nome e slug sugli `Showing`;
- `test_returns_error_result_when_homepage_unreachable` — `scrape()` non solleva, errore in
  `ScrapeResult.errors` con `phase="scrape"`;
- `test_replaces_weak_synopsis_with_film_page_paragraph` — trama dalla pagina film e UA del
  progetto.

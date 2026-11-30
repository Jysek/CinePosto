# Sala Cinema Ed Lewis (Montone) — scheda connettore

> Verificato su `main` (`9501991`, `2026-11-30`) sulla fixture `ed_lewis_eventi.html`
> registrata lo stesso giorno. Nessuna richiesta live in questa sessione: la fixture è
> l'unica prova del formato.

> **Stato**: ✅ con nota — fonte pubblica letta, **fragile** per natura (eventi comunali,
> non una programmazione cinematografica) · **Passo 23** del piano
> `docs/briefs/copertura-sale-umbria/plan.md`.
>
> La registrazione in `main.py`, la riga in `copertura.md` e il controllo in
> `healthcheck.py` sono del padre (passi 18 e 21): questa lane consegna solo connettore,
> test e scheda.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | Sala Cinema Ed Lewis |
| Slug | `cinema-ed-lewis` |
| Comune | Montone (PG) |
| Indirizzo | Ex Mattatoio, 06014 Montone PG |
| Coordinate | `43.3623727, 12.3264425` (centro storico: la sala non è geocodificata) |
| Sito | nessun sito proprio · scheda `CINEMA_LOCATIONS` → `https://montonein.it` |
| Fonte letta | `https://comune.montone.pg.it/eventi` |

Costanti già presenti in `config.py` (passo 2):

```python
ED_LEWIS_NAME = "Sala Cinema Ed Lewis"
ED_LEWIS_SLUG = "cinema-ed-lewis"
ED_LEWIS_EVENTI_URL = "https://comune.montone.pg.it/eventi"
```

**File**: `scraper/scraper/connectors/cinema_ed_lewis.py`
**Classe**: `CinemaEdLewisConnector(BaseConnector)`
**Funzione pura**: `parse_ed_lewis_events(page_html, dates, *, cinema_name, cinema_slug)`

## 2. Perché questa fonte è fragile

La sala non ha sito e non è su CineMap. L'unica traccia pubblica stabile è l'**elenco
eventi del Comune di Montone**, che non è una programmazione cinematografica:

- `total="205"` nel markup al 2026-11-30, ma la pagina incorpora solo i **primi 6 eventi**
  del menu: un evento della sala oltre la prima pagina (o fuori dal periodo mostrato)
  **non viene visto**. Nessun paginamento automatico: `load-url` esiste ma il suo payload
  non è coperto da questa lane.
- Gli eventi sono misti (concerti, conferenze, iniziative natalizie): servono filtri e
  quindi falsi negativi e falsi positivi sono possibili.
- La pagina è Laravel con isola Vue: gli eventi non sono HTML server-side ma il JSON del
  prop `<explore-info :contents="[...]">`. Se il componente cambia nome o prop, il
  connettore va aggiornato (oggi produce un errore di parsing, non un risultato vuoto).
- Le date/timestamps sono in **UTC** (`Z`), non in ora locale: vanno convertiti.

Va considerata una copertura «best effort», non una fonte ufficiale della sala.

## 3. Metodo: JSON del componente, filtrato per sala

1. `GET https://comune.montone.pg.it/eventi` con lo User-Agent del progetto.
2. `BeautifulSoup` trova `explore-info` e legge l'attributo `:contents` (BeautifulSoup
   de-escapa già le entità HTML); il valore è una lista JSON di eventi.
3. Filtro di pertinenza: titolo + abstract + permalink + `share_url` devono contenere
   «ed lewis» (trattini normalizzati in spazi) oppure «cinema».
4. Data: `infoable.start_date` (UTC) convertito in `Europe/Rome`; l'evento entra solo se
   la data locale è nella finestra `get_week_dates`.
5. Orario: `%H:%M` locale; `all_day=1` o inizio a mezzanotte → `times` vuoto (data senza
   orario, non un orario inventato).
6. Titolo e URL: `title` e `share_url` dell'evento; nessuna trama, nessun poster.

Verifica della conversione sulla fixture: «Gran finale … alle ore 17.00» ha
`start_date = 2026-11-29T15:50:00Z` → 16:50 locali (l'orario del testo è coerente con la
conversione, non con una lettura «così com'è»); il film del 7 novembre ha
`20:00:00Z` → 21:00 locali.

Politica errori (`scrape()` non solleva):

| Situazione | Esito |
|---|---|
| rete/HTTP | `ScrapeResult.errors` con fase `scrape` e URL della pagina |
| `explore-info` o `:contents` assenti / JSON malformato | errore di parsing (fase `parse`) |
| nessun evento «Ed Lewis»/cinema nella finestra | `[]` senza errori («nessuna programmazione osservata») |
| evento senza `start_date` valida | scartato: nessuna data inventata |

## 4. Fixture e test

`scraper/tests/fixtures/ed_lewis_eventi.html` è l'elenco reale del 2026-11-30: sei eventi,
di cui **uno solo** della sala — «Proiezione del film: IL PRIGIONIERO», 7 novembre 2026,
abstract «Un grande appuntamento con il cinema d'autore alla Sala Cinema "Ed Lewis" di
Montone». Gli altri cinque (concerto, giornata contro la violenza, conferenze, calendario
natalizio) non parlano della sala né di cinema.

`scraper/tests/test_cinema_ed_lewis.py`:

- `test_returns_empty_list_when_the_week_has_no_ed_lewis_event` (finestra 2026-11-30 →
  2026-12-07: `[]`);
- `test_keeps_events_about_the_cinema_and_drops_the_rest` (evento comunale del 25/11
  scartato);
- `test_reads_title_and_date_of_the_ed_lewis_screening` (7 novembre, URL e slug corretti);
- `test_converts_the_utc_start_to_rome_local_time` (`20:00Z` → `21:00`);
- `test_multi_day_community_event_outside_the_sala_is_ignored` (evento natalizio del
  5 dicembre scartato);
- `test_scrape_returns_empty_result_without_errors_on_quiet_week`;
- `test_reports_parse_error_when_event_list_is_missing`;
- `test_returns_error_result_when_events_page_is_unreachable`;
- `test_sends_project_user_agent`;
- `test_fetch_film_detail_is_not_needed`.

Nessun test inventa dati: l'unico evento della sala nella fixture è usato con la sua data
reale; la settimana del 2026-11-30 non ne contiene, e il test asserisce `[]`.

## 5. Insidie note e prossimi passi

- **Solo la prima pagina**: il markup dichiara 205 eventi ma ne incorpora 6. Se la sala
  resta scoperta per settimane, valutare il paginamento via `load-url` (fuori perimetro
  di questa lane, richiede una cattura del payload).
- **Omonimie**: «cinema» come parola chiave può pescare eventi non della sala (rassegne,
  cinema all'aperto). In caso di rumore, restringere a «ed lewis» + «sala cinema».
- **UTC**: non rimuovere la conversione `Europe/Rome`; senza, gli spettacoli serali
  slittano di un'ora e a tarda sera cambiano giorno.
- **Nessun poster/trama**: l'evento comunale non è una scheda film. Gli arricchimenti
  arrivano da Wikidata, non da questa fonte.

## 6. Aggiornamento `copertura.md` (a cura del padre)

Riga della sala: `Sala Cinema Ed Lewis (Montone)` → ✅ con nota «fonte fragile: eventi
comunali filtrati per "Ed Lewis"/cinema; nessuna programmazione osservata nella settimana
2026-11-30».

# Sala Cinema Ed Lewis (Montone) — scheda connettore

> Verificato su `8c2971b` (2026-12-05).

> **Stato**: ✅ con nota — fonte pubblica letta e **paginata** via `load-url`, ma
> **fragile** per natura (eventi comunali, non una programmazione cinematografica) e
> limitata a 5 pagine / 30 eventi su un totale dichiarato di 207.
>
> La registrazione in `main.py`, la riga in `copertura.md` e il controllo in
> `healthcheck.py` sono del padre (passi 18 e 21 del piano precedente): questa lane
> consegna solo connettore, test e scheda.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | Sala Cinema Ed Lewis |
| Slug | `cinema-ed-lewis` |
| Comune | Montone (PG) |
| Indirizzo | Ex Mattatoio, 06014 Montone PG |
| Coordinate | `43.3623727, 12.3264425` (centro storico: la sala non è geocodificata) |
| Sito | nessun sito proprio · scheda `CINEMA_LOCATIONS` → `https://montonein.it` |
| Fonte letta | `https://comune.montone.pg.it/eventi` + `load-url?page=N` |

Costanti in `config.py` (passi 2 e 8):

```python
ED_LEWIS_NAME = "Sala Cinema Ed Lewis"
ED_LEWIS_SLUG = "cinema-ed-lewis"
ED_LEWIS_EVENTI_URL = "https://comune.montone.pg.it/eventi"
ED_LEWIS_MAX_PAGES = 5
ED_LEWIS_MAX_EVENTS = 30
```

**File**: `scraper/scraper/connectors/cinema_ed_lewis.py`
**Classe**: `CinemaEdLewisConnector(BaseConnector)`
**Funzioni pure**: `parse_ed_lewis_events(page_html, dates, *, cinema_name, cinema_slug, events=None)`
e `collect_ed_lewis_events(page_html, session)`.

## 2. Perché questa fonte è fragile

La sala non ha sito e non è su CineMap. L'unica traccia pubblica stabile è l'**elenco
eventi del Comune di Montone**, che non è una programmazione cinematografica:

- Al 2026-12-05 il markup dichiara `total="207"` e 35 pagine (`meta.last_page`), ma la
  pagina 1 incorpora solo i **primi 6 eventi** del menu. Il resto vive dietro
  `load-url="https://comune.montone.pg.it/menu/2619123/carica"`: il connettore la
  pagina, entro il tetto di 5 pagine / 30 eventi.
- Gli eventi sono misti (concerti, conferenze, iniziative natalizie): servono filtri e
  quindi falsi negativi e falsi positivi sono possibili.
- La pagina è Laravel con isola Vue: gli eventi non sono HTML server-side ma il JSON del
  prop `<explore-info :contents="[...]">`. Se il componente cambia nome o prop, il
  connettore produce un errore di parsing, non un risultato vuoto.
- Le date/timestamps sono in **UTC** (`Z`), non in ora locale: vanno convertiti.

Va considerata una copertura «best effort», non una fonte ufficiale della sala.

## 3. Metodo: JSON del componente, paginato e filtrato per sala

1. `GET https://comune.montone.pg.it/eventi` con lo User-Agent del progetto.
2. `BeautifulSoup` trova `explore-info` e legge l'attributo `:contents` (BeautifulSoup
   de-escapa già le entità HTML); il valore è una lista JSON di eventi (pagina 1).
3. Se esiste l'attributo `load-url`, chiede `load-url?page=N` per `N` da 2 a
   `ED_LEWIS_MAX_PAGES` (5). La risposta è JSON `{"data": [...]}` (accettata anche una
   lista JSON nuda). Si ferma quando una pagina torna meno eventi della pagina 1
   (ultima pagina) o quando il totale raggiunge `ED_LEWIS_MAX_EVENTS` (30).
4. Deduplica per `id`; se un evento non ha `id`, usa una chiave di ripiego stabile
   (`permalink`/`share_url` + titolo + `start_date`) per non perdere eventi validi né
   duplicarli tra pagine.
5. Filtro di pertinenza: titolo + abstract + permalink + `share_url` devono contenere
   «ed lewis» (trattini normalizzati in spazi) oppure «cinema».
6. Data: `infoable.start_date` (UTC) convertito in `Europe/Rome`; l'evento entra solo se
   la data locale è nella finestra `get_week_dates`.
7. Orario: `%H:%M` locale; `all_day=1` o inizio a mezzanotte → `times` vuoto (data senza
   orario, non un orario inventato).
8. Titolo e URL: `title` e `share_url` dell'evento; nessuna trama, nessun poster.

Verifica della conversione sulla fixture: «Gran finale … alle ore 17.00» ha
`start_date = 2026-11-29T15:50:00Z` → 16:50 locali (l'orario del testo è coerente con la
conversione, non con una lettura «così com'è»); il film del 7 novembre ha
`20:00:00Z` → 21:00 locali.

Politica errori (`scrape()` non solleva):

| Situazione | Esito |
|---|---|
| rete/HTTP sulla pagina 1 | `ScrapeResult.errors` con fase `scrape` e URL della pagina |
| `explore-info` o `:contents` assenti / JSON malformato | errore di parsing (fase `parse`) |
| rete/status/JSON rotto su una pagina successiva (≥ 2) | `logger.warning` con URL e motivo, resta la pagina 1, **nessun errore** in `ScrapeResult` |
| `load-url` assente | sola pagina 1, nessuna richiesta in più |
| nessun evento «Ed Lewis»/cinema nella finestra | `[]` senza errori («nessuna programmazione osservata») |
| evento senza `start_date` valida | scartato: nessuna data inventata |

## 4. Prova del 2026-12-05

Sonde live con User-Agent del progetto e al massimo una richiesta/secondo:

| URL | Status | Esito |
|---|---|---|
| `GET https://comune.montone.pg.it/eventi` | `200` | 6 eventi in `:contents`, `load-url="…/menu/2619123/carica"`, `total="207"`, 0 `ScreeningEvent`. |
| `GET https://comune.montone.pg.it/menu/2619123/carica?page=2` | `200` (JSON `{"data": [...]}`) | 6 eventi, **0 in comune con la pagina 1** (titoli `C.r.e.a.`, `Pasqua tra Umbria e Toscana…`, `Corso Iconografia`, …): il parametro `page` è rispettato. `meta.last_page = 35`, `meta.total = 207`. |

Fixture committate: `ed_lewis_eventi_2026-12-05.html` (pagina 1) e
`ed_lewis_eventi_2026-12-05_page2.html` (JSON della pagina 2, estensione `.html` per
convenzione). La chiave Google Maps lato client è redatta in `REDACTED_GOOGLE_MAPS_KEY`.

## 5. Fixture e test

`scraper/tests/test_cinema_ed_lewis.py` copre il comportamento con le fixture reali e
con risposte `responses` (nessuna rete in test):

- `test_merges_the_two_real_pages_into_twelve_distinct_events`: pagina 1 + pagina 2
  reali → 12 eventi distinti; nella finestra di tutti gli eventi restano i due film
  «cinema» della pagina 1, nella finestra dei soli eventi 2024 nessun film;
- `test_counts_an_event_repeated_on_both_pages_once`: lo stesso evento in pagina 1 e 2
  entra una volta (dedup per `id`);
- `test_stops_at_the_event_cap_without_requesting_extra_pages`: al massimo
  `ED_LEWIS_MAX_EVENTS` eventi e nessuna `page=6`;
- `test_keeps_the_first_page_when_a_later_page_fails`: pagina 2 `500` → risultato =
  sola pagina 1, `ScrapeResult.errors == []`, warning loggato;
- i test storici su titolo/data/UTC, filtro «cinema», finestra vuota, errore di parsing,
  pagina 1 irraggiungibile e User-Agent restano verdi. I test che usano `scrape()`
  registrano anche una pagina 2 corta (o `{"data": []}`).

Nessun test inventa dati: le date sono lette dalle `start_date` delle fixture.

## 6. Insidie note e prossimi passi

- **Tetto 5 pagine / 30 eventi su 207**: la paginazione reale è più lunga
  (35 pagine). Il tetto limita le richieste per run; un evento della sala oltre la
  quinta pagina resta invisibile. Le pagine oltre la prima possono contenere eventi
  vecchi (nella fixture del 2026-12-05 la pagina 2 è del 2024): il canarino sorveglia la
  struttura, non la copertura completa.
- **Omonimie**: «cinema» come parola chiave può pescare eventi non della sala (rassegne,
  cinema all'aperto). In caso di rumore, restringere a «ed lewis» + «sala cinema».
- **UTC**: non rimuovere la conversione `Europe/Rome`; senza, gli spettacoli serali
  slittano di un'ora e a tarda sera cambiano giorno.
- **Nessun poster/trama**: l'evento comunale non è una scheda film. Gli arricchimenti
  arrivano da Wikidata, non da questa fonte.

## 7. Aggiornamento `copertura.md` (a cura del padre)

Riga della sala: `Sala Cinema Ed Lewis (Montone)` → ✅ con nota «fonte fragile: eventi
comunali paginati via `load-url` (max 5 pagine / 30 eventi), filtrati per
"Ed Lewis"/cinema».

# Cityplex Politeama Lucioli (Terni) — scheda connettore

> Verificato su `main` il `2026-11-30`, sulla fixture `cinemap_lucioli.html` registrata lo
> stesso giorno. Nessuna richiesta live in questa sessione: la fixture è l'unica prova del
> formato.

> **Stato**: ✅ **fonte indiretta** CineMap dichiarata — sito ufficiale `cinematernipoliteama.it`
> `000` (DNS assente) il 2026-11-30 · **Passo 15** del piano
> `docs/briefs/copertura-sale-umbria/plan.md`.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | **Cityplex Politeama Lucioli** |
| Slug | `politeama-lucioli` |
| Comune | Terni (TR) |
| Indirizzo | Largo Stanislao Falchi 3, 05100 Terni TR |
| Coordinate | `42.5607416, 12.6462966` |
| Sito ufficiale | `https://www.cinematernipoliteama.it` — **irraggiungibile** (`000`, DNS assente) |
| Fonte usata | `https://www.cinemap.it/terni/cinema/politeama-lucioli-terni` |

Costante in `config.py`:

```python
CINEMAP_LUCIOLI_URL = f"{CINEMAP_BASE_URL}/terni/cinema/politeama-lucioli-terni"
```

**File**: `scraper/scraper/connectors/cinema_politeama_lucioli.py`
**Classe**: `PoliteamaLucioliConnector(CineMapPrimaryConnector)`

La registrazione in `main.py` è del padre (passo 18).

## 2. Perché la fonte è indiretta

La decisione Q2 del brief impone il sito ufficiale come prima scelta e CineMap solo come
ripiego **dichiarato** dopo un tentativo documentato. Per Lucioli l'ufficiale risponde `000`
(DNS assente) e non esiste un altro canale pubblico leggibile: CineMap pubblica le stesse
sessioni come `ScreeningEvent` JSON-LD, quindi è la fonte di questa sala.

Il connettore **non duplica** il parser: è una sottoclasse sottile di
`CineMapPrimaryConnector` (`cinemap_primary.py`), che a sua volta delega a `scrape_cinemap`.
Nessuna conversione di fuso rifatta qui: `scrape_cinemap` porta già `startDate` UTC in
Europe/Rome.

## 3. Cosa espone la scheda

La fixture `cinemap_lucioli.html` contiene **40 `ScreeningEvent`** sui giorni
2026-12-01 e 2026-12-02, per 10 film. Esempio reale (orario UTC):

```json
{
  "@type": "ScreeningEvent",
  "name": "Bellissima",
  "startDate": "2026-12-02T20:00:00Z",
  "inLanguage": "it",
  "workPresented": { "@type": "Movie", "@id": "https://www.cinemap.it/terni/film/bellissima" }
}
```

`2026-12-02T20:00:00Z` diventa **21:00** a Roma (CET). Gli eventi fuori dalla finestra
richiesta si scartano; una settimana senza eventi produce `[]` senza eccezioni.

## 4. Insidie

- **UTC nella fonte**: `startDate` è in UTC (`Z`). Non riconvertirlo: raddoppierebbe lo
  scostamento. La conversione vive in `scrape_cinemap.local_start`.
- **Sito ufficiale non riprovare a ogni run**: il DNS è assente, una richiesta in più non
  cambia l'esito. Se il sito torna su, la sala passa al connettore ufficiale e questa scheda
  si riscrive.
- **Ripiego da dichiarare**: la scheda e la docstring dicono «fonte indiretta»; non va
  presentata come fonte ufficiale.
- **Metadati film**: arrivano dall'arricchimento CineMap (`enrich_films_with_movie_pages`),
  una richiesta per slug, con cache di modulo; un errore lì è non fatale.

## 5. Errori

`scrape()` non solleva. Una pagina CineMap irraggiungibile diventa una voce in
`ScrapeResult.errors` (`phase="scrape"`, URL della pagina): la pagina «oggi» e il blocco
settimanale possono produrre due voci, ma mai un'eccezione.

## 6. Test

`scraper/tests/test_cinema_politeama_lucioli.py`, fixture reale `cinemap_lucioli.html`.
`retry_request` del modulo `cinemap` è sostituito da un doppio; le pause fra schede film sono
neutralizzate.

- `test_exposes_the_lucioli_identity`
- `test_converts_the_utc_start_date_to_rome_local_time` — `Bellissima` 20:00Z → 21:00.
- `test_tags_every_showing_with_the_lucioli_name_and_slug`
- `test_returns_empty_list_when_no_event_falls_in_the_window`
- `test_records_the_error_without_raising_when_cinemap_is_unreachable`

## 7. Aggiornamento `copertura.md`

A cura del padre: riga a ✅ con «fonte indiretta CineMap» e la prova del fallimento ufficiale
(`000`, 2026-11-30).

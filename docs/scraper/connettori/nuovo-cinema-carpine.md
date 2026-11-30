# Nuovo Cinema Carpine (Magione) — scheda connettore

> Verificato su `main` il `2026-11-30`, sulla fixture `cinemap_carpine.html` registrata lo
> stesso giorno. Nessuna richiesta live in questa sessione: la fixture è l'unica prova del
> formato.

> **Stato**: ✅ con nota — **fonte indiretta** CineMap dichiarata (il cinema non ha un sito
> proprio) e **nessuna programmazione osservata** nella settimana della fixture · **Passo 16**
> del piano `docs/briefs/copertura-sale-umbria/plan.md`.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | **Nuovo Cinema Carpine** |
| Slug | `nuovo-cinema-carpine` |
| Comune | Magione (PG) |
| Indirizzo | Piazzale Giacomo Matteotti, 06063 Magione PG |
| Coordinate | `43.142613, 12.203699` |
| Sito ufficiale | **nessuno** |
| Fonte usata | `https://www.cinemap.it/magione/cinema/carpine-magione` |

Costante in `config.py`:

```python
CINEMAP_CARPINE_URL = f"{CINEMAP_BASE_URL}/magione/cinema/carpine-magione"
```

**File**: `scraper/scraper/connectors/cinema_nuovo_carpine.py`
**Classe**: `NuovoCinemaCarpineConnector(CineMapPrimaryConnector)`

La registrazione in `main.py` è del padre (passo 18).

## 2. Perché la fonte è indiretta

La decisione Q2 del brief impone il sito ufficiale come prima scelta; Carpine non ne ha uno
raggiungibile. La scheda CineMap è la pagina pubblica più stabile e pubblica le sessioni come
`ScreeningEvent` JSON-LD, quindi è la fonte dichiarata di questa sala.

Il connettore **non duplica** il parser: è una sottoclasse sottile di
`CineMapPrimaryConnector`, che delega a `scrape_cinemap`. La conversione UTC→Europe/Rome è
quella condivisa, non rifatta qui.

## 3. Cosa espone la scheda

La fixture `cinemap_carpine.html` è una scheda **senza eventi**: zero `ScreeningEvent`, quindi
zero film nella finestra. È l'esito «nessuna programmazione osservata», non un errore: il
connettore deve restituire `[]` senza sollevare e senza voci in `errors`.

Quando il cinema pubblica, la scheda usa lo stesso formato di Lucioli (`ScreeningEvent` con
`startDate` in UTC), quindi la conversione e il filtro per data sono già coperti dai test di
`CineMapPrimaryConnector` e della fixture Lucioli.

## 4. Insidie

- **Settimana vuota**: non è un guasto. Una scheda senza eventi produce `[]`, non un errore:
  registrarla come «nessuna programmazione osservata», come chiede il criterio ✅ con nota.
- **Nessun sito da tentare**: non c'è un ufficiale che possa tornare; l'unica fonte resta
  CineMap.
- **UTC nella fonte**: non riconvertire `startDate`, la conversione vive in `scrape_cinemap`.
- **Metadati film**: dall'arricchimento CineMap (`enrich_films_with_movie_pages`), una
  richiesta per slug; un errore lì è non fatale.

## 5. Errori

`scrape()` non solleva. Una pagina CineMap irraggiungibile diventa una voce in
`ScrapeResult.errors` (`phase="scrape"`, URL della pagina): la pagina «oggi» e il blocco
settimanale possono produrre due voci, ma mai un'eccezione.

## 6. Test

`scraper/tests/test_cinema_nuovo_carpine.py`, fixture reale `cinemap_carpine.html`.
`retry_request` del modulo `cinemap` è sostituito da un doppio; le pause fra schede film sono
neutralizzate.

- `test_exposes_the_carpine_identity`
- `test_returns_empty_list_for_a_week_without_events` — fixture senza eventi → `[]`, zero errori.
- `test_returns_empty_list_for_a_full_week_without_events` — otto giorni richiesti, stesso esito.
- `test_records_the_error_without_raising_when_cinemap_is_unreachable`

## 7. Aggiornamento `copertura.md`

A cura del padre: riga a ✅ con nota «nessuna programmazione osservata (2026-11-30)» e «fonte
indiretta CineMap».

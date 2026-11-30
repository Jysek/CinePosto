# Cinéma Sala Pegasus — scheda connettore

> Verificato su `main` (`9501991`) il `2026-11-30`: costanti, connettore, test e fixture
> confrontati col codice. Il sito ufficiale **non** è stato scansionato (robots).

> **Stato**: ✅ **fonte indiretta CineMap** · Ondata D2 · Ricognizione **30 novembre 2026**.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | **Cinéma Sala Pegasus** |
| Slug | `cinema-sala-pegasus` |
| Comune | Spoleto (PG) |
| Indirizzo | Via del Mercato 30, 06049 Spoleto PG |
| Sito ufficiale | `https://cinemasalapegasus.wordpress.com` (privato) |
| Fonte usata | scheda CineMap `https://www.cinemap.it/spoleto/cinema/cinema-sala-pegasus` |

## 2. Perché la fonte è indiretta

Prova del fallimento della fonte ufficiale, raccolta il 2026-11-30:

- il sito è un **WordPress privato**;
- `https://cinemasalapegasus.wordpress.com/robots.txt` risponde `Disallow: /` per tutti
  gli user-agent.

`robots.txt` non consente la scansione, quindi il sito ufficiale non viene letto. La scheda
CineMap pubblica le stesse sessioni come `ScreeningEvent` JSON-LD ed è la fonte dichiarata
di questa sala (decisione Q2 del brief: CineMap mai fonte primaria, solo ripiego esplicito).

## 3. Implementazione

**File**: `scraper/scraper/connectors/cinema_sala_pegasus.py`
**Classe**: `CinemaSalaPegasusConnector(CineMapPrimaryConnector)`

Il connettore è una sottoclasse sottile: passa `CINEMAP_PEGASUS_URL`, il nome e lo slug al
padre. Nessun parser duplicato; `scrape_cinemap` gestisce già:

- conversione `startDate` UTC → `Europe/Rome`;
- filtro delle date fuori finestra;
- pagina senza eventi → `[]` (esito legittimo, non errore);
- errori di rete → `ScrapeResult.errors`, mai un'eccezione.

Costanti in `config.py` (già presenti): `CINEMAP_PEGASUS_URL`. Nome e slug vivono nel modulo
del connettore (`PEGASUS_NAME`, `PEGASUS_SLUG`), perché la sala non ha un sito ufficiale da
configurare.

Registrazione in `main.py` a cura del padre dell'ondata.

## 4. Test

`scraper/tests/test_cinema_sala_pegasus.py`, fixture `tests/fixtures/pegasus_cinemap.html`
(scheda CineMap reale, una GET).

- `test_exposes_the_configured_cinema_identity`
- `test_parses_screenings_from_the_cinemap_fixture` — `Fjord` il 2026-12-02 alle 18:00 e 21:00
  (conversione da UTC)
- `test_returns_empty_list_when_no_event_falls_in_the_window`
- `test_records_the_error_without_raising_when_cinemap_is_unreachable`

## 5. Insidie note

- **Mai leggere il sito ufficiale**: `robots.txt` lo vieta. La fonte resta CineMap.
- Una scheda senza eventi nella finestra produce `[]`: registrarla come «nessuna
  programmazione osservata», non come errore.
- Un cambio di markup CineMap va risolto in `cinemap.py`, non duplicato qui.

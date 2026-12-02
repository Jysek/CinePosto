# Cinema Teatro Don Bosco — scheda connettore

> Verificato su `main` il `2026-12-01` (ricontrollo della fonte ufficiale e dei domini
> omonimi) e il `2026-11-30` (costanti, connettore, test e fixture).

> **Stato**: ✅ **fonte indiretta CineMap** · Ondata D2 · Ricognizione **30 novembre 2026**.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | **Cinema Teatro Don Bosco** |
| Slug | `cinema-don-bosco` |
| Comune | Gualdo Tadino (PG) |
| Indirizzo | Viale Don Bosco 38, 06023 Gualdo Tadino PG |
| Sito ufficiale | `https://www.educareallavitabuona.it` (Google Sites) |
| Fonte usata | scheda CineMap `https://www.cinemap.it/gualdo-tadino/cinema/don-bosco-gualdo-tadino` |

## 2. Perché la fonte è indiretta

Prova del fallimento della fonte ufficiale, raccolta il 2026-11-30:

- il sito è un **Google Sites** senza dati strutturati;
- **TLS ora valido** (la scheda storica parlava di `525`): la pagina risponde, ma non espone
  `ScreeningEvent` né una tabella orari leggibile — **0 eventi** nella pagina letta.

Il 2026-12-01 la verifica è stata rifatta cercando altri siti: **non esiste un sito del
cinema con gli orari**. Due domini che sembrano la sala sono **omonimi di altre città** e non
vanno interrogati:

- `cineteatro-donbosco.it` → CineTeatro Don Bosco **di Marsala (TP)**;
- `cineteatrodonbosco.net` → CineTeatro Don Bosco **di Carugate (MI)**.

Non c'è una programmazione parsabile, quindi la fonte dichiarata resta la scheda CineMap
(decisione Q2: CineMap solo ripiego esplicito, mai fonte primaria).

## 3. Implementazione

**File**: `scraper/scraper/connectors/cinema_don_bosco.py`
**Classe**: `CinemaDonBoscoConnector(CineMapPrimaryConnector)`

Sottoclasse sottile: passa `CINEMAP_DON_BOSCO_URL`, `DON_BOSCO_NAME` e `DON_BOSCO_SLUG` al
padre. `scrape_cinemap` fa già conversione UTC → `Europe/Rome`, filtro per data, gestione
degli errori e pagina vuota.

Costanti in `config.py` (già presenti): `DON_BOSCO_NAME`, `DON_BOSCO_SLUG`,
`DON_BOSCO_BASE_URL` (sito ufficiale, non usato per gli orari) e `CINEMAP_DON_BOSCO_URL`.

Registrazione in `main.py` a cura del padre dell'ondata.

## 4. Test

`scraper/tests/test_cinema_don_bosco.py`, fixture `tests/fixtures/donbosco_cinemap.html`
(scheda CineMap reale, una GET, zero `ScreeningEvent`).

- `test_exposes_the_configured_cinema_identity`
- `test_returns_empty_list_when_the_cinemap_page_has_no_events` — `[]` senza errori è un
  esito legittimo («nessuna programmazione osservata»)
- `test_records_the_error_without_raising_when_cinemap_is_unreachable`

## 5. Insidie note

- **Non confondere TLS valido con dati leggibili**: il sito risponde ma non pubblica orari
  strutturati. La verifica va rifatta sul contenuto, non solo sullo status HTTP.
- **Omonimi**: `cineteatro-donbosco.it` (Marsala) e `cineteatrodonbosco.net` (Carugate) non
  sono questa sala. Un sito «trovato» non basta: va verificato il comune.
- Se in futuro il sito ufficiale esponesse una tabella orari, questa sala esce dai ripieghi
  CineMap e richiede un connettore dedicato.
- Una scheda CineMap senza eventi produce `[]`: non è un errore di rete.

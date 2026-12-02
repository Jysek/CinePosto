# Nuovo Cinema Carpine (Magione) — scheda connettore

> Verificato su `main` il `2026-12-01`: costanti, connettore e fixture confrontati con
> `https://www.cinegatti.it/sale/nuovo-cinema-carpine/` (una GET).

> **Stato**: ✅ **fonte primaria ufficiale** · Ricognizione **30 novembre 2026**, fonte
> corretta il **1 dicembre 2026**.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | **Nuovo Cinema Carpine** |
| Slug | `nuovo-cinema-carpine` |
| Comune | Magione (PG) |
| Indirizzo | Piazzale Giacomo Matteotti, 06063 Magione PG |
| Coordinate | `43.142613, 12.203699` |
| Sito ufficiale | `https://www.cinegatti.it/sale/nuovo-cinema-carpine/` |
| Fonte usata | pagina sala CineGatti (microdata `ScreeningEvent`) |

## 2. Perché la fonte è cambiata

Il 2026-11-30 la sala era stata classificata «senza sito» e coperta con CineMap. La premessa
era sbagliata: il Carpine è gestito da **CineGatti**, la stessa piattaforma di Méliès e
Sant'Angelo, e ha una pagina sala dedicata.

Il 2026-12-01 la pagina ufficiale è stata verificata:

- `robots.txt` consente la scansione (`Disallow:` vuoto);
- la settimana 1-7 dicembre mostra «IN ALLESTIMENTO» su tutti i giorni;
- il film *Succederà questa notte* è annunciato per il 3-8 dicembre, ma gli orari non sono
  ancora pubblicati.

Quindi oggi la sala produce `[]` anche dal sito ufficiale: è «nessuna programmazione
pubblicata», non un guasto. Quando gli orari compaiono, la pagina sala espone gli stessi
`ScreeningEvent` delle altre sale CineGatti.

## 3. Implementazione

**File**: `scraper/scraper/connectors/cinema_nuovo_carpine.py`
**Classe**: `NuovoCinemaCarpineConnector(CineGattiConnector)`

Adattatore sottile: passa `CINEGATTI_CARPINE_URL`, nome e slug al connettore parametrizzato
`CineGattiConnector`, che delega a `SchemaOrgExtractor`. Nessun parser duplicato e nessuna
conversione di fuso rifatta.

Costanti in `config.py`: `CINEGATTI_CARPINE_URL`, `CARPINE_NAME`, `CARPINE_SLUG`, accanto alle
altre pagine della piattaforma.

## 4. Test

`scraper/tests/test_cinema_nuovo_carpine.py`, fixture `cinegatti_carpine.html` (pagina sala
reale del 2026-12-01).

- identità della sala;
- la fonte è la pagina ufficiale, non CineMap;
- settimana senza orari → `[]` senza errori;
- una sola richiesta, con lo User-Agent del progetto;
- pagina irraggiungibile → una voce in `errors`, mai un'eccezione.

## 5. Insidie

- **Settimana vuota**: non è un guasto; la pagina senza `ScreeningEvent` produce `[]`.
- **La fonte giusta è CineGatti**: non reintrodurre CineMap per questa sala.
- **Metadati film**: dall'arricchimento della pagina film CineGatti, una richiesta per slug;
  un errore lì è non fatale.

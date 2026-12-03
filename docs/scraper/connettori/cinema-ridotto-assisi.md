# Cinema al Ridotto (Assisi) — scheda connettore

> Verificato su `main` (`fc7b5b2`) il `2026-12-01`: costanti, connettore, test e fixture
> confrontati col codice.

> **Stato**: ✅ **fonte ufficiale, non indiretta** · Ondata «copertura 100% sale» · Ricognizione
> **1 dicembre 2026**.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | **Cinema al Ridotto** |
| Slug | `cinema-ridotto-assisi` |
| Comune | Assisi (PG) |
| Indirizzo | Ridotto del Teatro Comunale Metastasio, Piazzetta Verdi, 06081 Assisi PG |
| Coordinate | `43.071598, 12.6123285` (Teatro Metastasio) |
| Sito ufficiale | `https://www.16noniassisi.it` |
| Fonte usata | `https://www.16noniassisi.it/programmazione/` (JSON-LD schema.org) |

Indirizzo dal `PostalAddress` del JSON-LD della pagina `/programmazione/`; le
coordinate del Teatro Metastasio sono confermate dal nodo OSM del teatro (Nominatim).

Il cinema si chiama «sedici:noni» sul sito ed è ospitato al Ridotto del Teatro Comunale
Metastasio: la scheda usa il nome pubblico `Cinema al Ridotto` per coerenza con il registro.

## 2. Perché la fonte è primaria

La pagina `/programmazione/` espone un `@graph` JSON-LD con un nodo `MovieTheater` (il cinema) e
più nodi `ScreeningEvent`: da qui arrivano titolo, data, orario, regia, anno, durata, generi e
poster. È la stessa forma della famiglia schema.org già letta da Cinema Esperia, quindi il
connettore riusa `extract_screening_events` e `filter_films_to_dates` senza parser dedicato né
selettori CSS del tema.

`robots.txt` del sito consultato il 2026-12-01: `Disallow:` vuoto, nessun percorso di
programmazione escluso.

## 3. Implementazione

**File**: `scraper/scraper/connectors/cinema_ridotto_assisi.py`
**Classe**: `CinemaRidottoAssisiConnector(BaseConnector)`

- **Una sola GET** su `RIDOTTO_URL` con `retry_request` e `PROJECT_USER_AGENT`; nessun crawl
  aggiuntivo.
- Estrazione delegata a `extract_screening_events`, filtro per data con
  `filter_films_to_dates`.
- Errori di rete/parsing in `ScrapeResult.errors` via `make_error(..., "scrape", url=RIDOTTO_URL)`:
  `scrape()` non solleva.
- `fetch_film_detail` → `None`: i metadati arrivano già dal JSON-LD.

Costanti in `config.py` (già presenti): `RIDOTTO_NAME`, `RIDOTTO_SLUG`, `RIDOTTO_BASE_URL`,
`RIDOTTO_URL`.

Registrazione in `main.py` e controllo in `healthcheck.py` a cura del padre dell'ondata.

## 4. Test

`scraper/tests/test_cinema_ridotto_assisi.py`, fixture
`tests/fixtures/ridotto_assisi_programmazione.html` (pagina reale del 2026-12-01, tre
`ScreeningEvent`).

- `test_espone_identita_del_cinema_da_config`
- `test_estrae_i_film_con_data_e_orario_delle_date_richieste` — «As bestas» 2026-12-02
  21:15, «Sedici Ignoti» 2026-12-06 17:00, «Tre ciotole» 2027-01-03 15:00
- `test_filtra_le_date_fuori_dalla_finestra_richiesta` — una data senza eventi restituisce `[]`
  senza errori
- `test_etichetta_gli_spettacoli_con_nome_e_slug_del_cinema`
- `test_restituisce_lista_vuota_senza_errori_quando_la_pagina_non_ha_eventi` — fixture tagliato
  in `tmp_path`, senza secondo file di fixture
- `test_registra_l_errore_senza_sollevare_quando_la_pagina_non_e_raggiungibile`

## 5. Insidie note

- **Calendario a rassegne**: due o tre serate a settimana. Una settimana senza film in finestra
  è normale («nessuna programmazione osservata»), non un errore da segnalare.
- **La trama non è nel `Movie`**: il sito mette `description` sul nodo `ScreeningEvent`, mentre
  l'estrattore condiviso legge solo il `Movie`. Oggi `Film.description` resta quindi vuota; non
  si fa un crawl aggiuntivo per recuperarla. Se serve la sinossi va estesa `schema_org.py`
  (fuori dal perimetro di questa lane).
- **Place URL su Maps**: il Ridotto non ha una scheda propria su Google Maps, quindi la voce
  `maps_place_url` punta al Teatro Metastasio (la sede che lo ospita). È corretto: non creare
  un place nuovo per il cinema.
- **Sede cambiata**: «Assisi in Pellicola», citato in passato, non è la sede attuale. La
  programmazione oggi è al Ridotto del Teatro Comunale Metastasio, in Piazzetta Verdi; non
  riusare riferimenti o indirizzi del progetto precedente.

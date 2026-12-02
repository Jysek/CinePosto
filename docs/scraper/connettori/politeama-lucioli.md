# Cityplex Politeama Lucioli (Terni) — scheda connettore

> Verificato su `main` il `2026-12-01`: costanti, connettore, fixture e una run live di
> controllo (indice + 10 schede film) confrontate col sito `https://www.cinemapoliteamaterni.it`.

> **Stato**: ✅ **fonte primaria ufficiale** · Ondata D2 · Ricognizione **30 novembre 2026**,
> fonte corretta il **1 dicembre 2026**.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | **Cityplex Politeama Lucioli** |
| Slug | `politeama-lucioli` |
| Comune | Terni (TR) |
| Indirizzo | Largo Stanislao Falchi 3, 05100 Terni TR |
| Coordinate | `42.5607416, 12.6462966` |
| Sito ufficiale | `https://www.cinemapoliteamaterni.it` |
| Fonte usata | pagina indice + schede film del sito ufficiale |

## 2. Perché la fonte è cambiata

Il 2026-11-30 la ricognizione aveva dichiarato il sito ufficiale `cinematernipoliteama.it`
irraggiungibile (`000`, DNS assente). Il dominio era sbagliato: quello vero è
**`cinemapoliteamaterni.it`** (le parole «politeama» e «terni»), attivo e con la
programmazione pubblica.

Il 2026-12-01 il sito è stato verificato:

- `index.php` elenca i film in cartellone con il link alla scheda;
- ogni scheda porta titolo, categoria, durata, trama e le proiezioni;
- `robots.txt` non esiste (`404`), non c'è alcun divieto di scansione.

La fonte primaria è quindi il sito ufficiale. CineMap non è più interrogato per questa sala.

## 3. Implementazione

**File**: `scraper/scraper/connectors/cinema_politeama_lucioli.py`
**Classe**: `PoliteamaLucioliConnector(BaseConnector)`

Due passaggi, entrambi HTML puro (nessun JSON-LD o microdata):

1. **indice** `index.php`: dentro `div.movie` il link `a.movie-title[href]` porta a
   `movie-detail.php?id=<id>&name=<titolo>`;
2. **scheda**: `.movie_title`, `.movie_category`, `.movie_duration`,
   `.movie_description`, `img.movie_image`; le proiezioni sono in
   `.turns_container .turn` nella forma `GIO 26/11/2026 20:45`.

Le date sono esplicite (`DD/MM/YYYY`), quindi non serve ricostruire mese o anno. Le
proiezioni fuori dalla finestra richiesta vengono scartate dopo il parsing. La pausa fra le
schede è `DETAIL_PAUSE_SECONDS` (0,6 s): una decina di richieste per run.

I link dell'indice arrivano dal markup della fonte, quindi sono un confine non fidato: le
schede il cui host non è quello del cinema vengono scartate con `_host_matches` (da
`connectors/base.py`) prima della GET, così una pagina indice compromessa non fa partire
richieste verso host arbitrari con lo User-Agent del progetto.

Se una scheda non porta `.movie_title`, il titolo letto dall'indice fa da fallback: il film
resta in programmazione invece di sparire senza voce in `errors`.

Costanti in `config.py`: `LUCIOLI_BASE_URL`, `LUCIOLI_INDEX_URL`, `LUCIOLI_NAME`, `LUCIOLI_SLUG`.

## 4. Cosa espone il sito

La fixture `lucioli_home.html` del 2026-12-01 elenca 10 film. Esempio reale dalla scheda di
*Fjord*:

```text
GIO 26/11/2026 20:45
VEN 27/11/2026 20:45
SAB 28/11/2026 20:45
DOM 29/11/2026 20:45
MAR 01/12/2026 20:45
MER 02/12/2026 20:45
```

Nella finestra 1-8 dicembre restano 1 e 2 dicembre. Run live di controllo: 10 film, 0 errori.

## 5. Errori

`scrape()` non solleva:

- indice irraggiungibile → una voce in `ScrapeResult.errors` (`phase="scrape"`, URL indice);
- una scheda film irraggiungibile → una voce (`phase="detail"`, URL scheda) e il film viene
  saltato, senza fermare gli altri.

## 6. Test

`scraper/tests/test_cinema_politeama_lucioli.py`, fixture reali `lucioli_home.html`,
`lucioli_fjord.html`, `lucioli_bellissima.html`. `responses` serve l'indice e le due schede;
le altre schede ricevono un corpo vuoto.

- identità della sala;
- l'indice elenca 10 film con URL di dettaglio;
- parsing delle date/orari e filtro sulla finestra;
- metadati della scheda: trama, durata, genere e poster;
- le proiezioni di novembre non entrano nel risultato;
- solo i film con orari nel giorno richiesto;
- `source_url` della scheda;
- User-Agent del progetto;
- una scheda rotta non nasconde gli altri film (`phase="detail"`);
- indice irraggiungibile → `phase="scrape"`;
- scheda su un host esterno: mai richiesta, film scartato;
- scheda senza `.movie_title`: il film resta, col titolo dell'indice.

## 7. Insidie

- **Dominio**: `cinemapoliteamaterni.it`, non `cinematernipoliteama.it`.
- **Una GET per film**: il numero di richieste dipende dal cartellone; la pausa è parte del
  contratto di cortesia verso il sito.
- **Scheda senza proiezioni**: il film viene saltato; non è un errore.
- **Trama**: arriva già dalla scheda, senza richieste aggiuntive.

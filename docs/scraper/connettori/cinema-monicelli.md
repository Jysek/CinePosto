# Cinema Mario Monicelli — scheda connettore

> Verificato su `main` (`58a1403`) il `2026-12-02`: costanti, connettore, test e fixture
> confrontati col codice.

> **Stato**: ✅ fonte ufficiale (HTML WordPress, nessun `schema.org`) · Ondata D2 ·
> Ricognizione **30 novembre 2026**.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | **Cinema Mario Monicelli** |
| Slug | `cinema-monicelli` |
| Comune | Narni (TR) |
| Indirizzo | Via Vittorio Emanuele 22, 05035 Narni TR |
| Sito | `https://www.cinemanarni.com` (WordPress, sala comunale) |

È una **sala comunale**: la homepage mostra la programmazione cinematografica vera e
propria (tre film con gli orari di ogni giorno), non solo eventi o rassegne.

## 2. Sorgente e markup

La tabella orari sta nella homepage, dentro una lista di card. Ogni card ha il titolo in un
`h4` e la settimana in un `h5`:

```html
<li class="cro_teamli">
  <h4 class="cro_accent cro_galtitle">"SE DOMANI NON TORNO"</h4>
  <div class="imgouter imgteamshort">
    <p class="cro_teamdesc"><h5>FINO AL 2 DICEMBRE<br>
      "SE DOMANI NON TORNO"<br><br>
      LUN 23 ORE 17.00<br>
      MAR 24 ORE 17.00-19.00-21.00<br>
      ...<br><br>
      <a href="https://www.mymovies.it/film/2026/se-domani-non-torno/">SCHEDA FILM</a>
    </h5></p>
  </div>
</li>
```

Il parser usa solo i tag semantici (`li` → `h4` titolo, `h5` orari), **non** le classi del
tema: un restyling che conserva la struttura non lo rompe. La locandina è l'`<img>` della
card: si prende il candidato più grande del `srcset` (il `src` è una miniatura 200-240 px).

## 3. Implementazione

**File**: `scraper/scraper/connectors/cinema_monicelli.py`
**Classe**: `CinemaMonicelliConnector(BaseConnector)`
**Helper puro**: `parse_programming(html, dates)`.

Comportamento:

1. una sola `GET` della homepage con lo User-Agent del progetto (`PROJECT_USER_AGENT`);
2. per ogni riga `LUN 23 ORE 17.00-19.00-21.00` estrae giorno della settimana, giorno del
   mese e orari (normalizzati da `17.00` a `17:00`);
3. **mese e anno non sono stampati dal sito**: la riga viene associata alle `dates` richieste
   solo se numero del giorno **e** giorno della settimana coincidono. Nessuna data inventata,
   nessuna euristica sul passaggio d'anno;
4. le righe fuori finestra vengono scartate; se un film non ha proiezioni nella finestra non
   compare nel risultato;
5. la locandina viene dall'`<img>` della card (`srcset` più grande, altrimenti `src`) e finisce
   in `source_poster`; nessuna seconda richiesta;
6. errori di rete → una voce in `ScrapeResult.errors`, mai un'eccezione.

Costanti in `config.py` (già presenti): `MONICELLI_NAME`, `MONICELLI_SLUG`,
`MONICELLI_BASE_URL`, `MONICELLI_URL`.

Registrazione in `main.py` a cura del padre dell'ondata.

## 4. Test

`scraper/tests/test_cinema_monicelli.py`, fixture `tests/fixtures/monicelli_home.html`
(homepage reale, una GET).

- `test_exposes_the_configured_cinema_identity`
- `test_parses_film_dates_and_times_from_the_homepage` — tre film, date e orari reali della
  settimana 30 novembre – 6 dicembre 2026
- `test_filters_showings_outside_the_requested_window`
- `test_sends_the_project_user_agent_with_one_request`
- `test_records_the_error_without_raising_when_homepage_is_unreachable`
- `test_extracts_the_card_poster_preferring_the_largest_srcset_candidate`
- `test_fetch_film_detail_is_not_needed`

## 5. Insidie note

- **Mese e anno assenti**: non si può costruire una data dal solo numero del giorno. Il
  confronto con la finestra richiesta è l'unico modo di non inventare.
- La card mescola testo libero (`FINO AL 2 DICEMBRE`, titolo ripetuto) e orari: il parser
  riconosce solo le righe con l'abbreviazione del giorno e `ORE`.
- Più card possono ripetere lo stesso titolo: i risultati sono deduplicati per
  `title_normalized` e gli orari della stessa data vengono uniti.
- Il PDF `programma-mensile.pdf` non serve alla run: la homepage è la fonte.

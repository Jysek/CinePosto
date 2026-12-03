# Multisala Corso (Orvieto) — scheda connettore

> Verificato su `main` il `2026-11-30`, sulle fixture `multisala_corso_home.html` e
> `multisala_corso_film.html` registrate lo stesso giorno. Nessuna richiesta live in questa
> sessione: le fixture sono l'unica prova del formato.

> **Stato**: ✅ fonte ufficiale verificata, parser HTML dedicato (nessun dato strutturato) ·
> **Passo 14** del piano `docs/briefs/copertura-sale-umbria/plan.md`.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | **Multisala Corso Orvieto** |
| Slug | `multisala-corso` |
| Comune | Orvieto (TR) |
| Indirizzo | Via dei Cartari 13, 05018 Orvieto TR |
| Coordinate | `42.718139, 12.1104056` |
| Sito effettivo | `https://www.cinetusciavillage.it/mco` |

Costanti in `config.py` (passo 2 del piano):

```python
MULTISALA_CORSO_NAME = "Multisala Corso"
MULTISALA_CORSO_SLUG = "multisala-corso"
MULTISALA_CORSO_BASE_URL = "https://www.cinetusciavillage.it"
MULTISALA_CORSO_URL = f"{MULTISALA_CORSO_BASE_URL}/mco"
```

Il nome pubblico della scheda (`CINEMA_LOCATIONS` → `cinemas.json`) è **Multisala
Corso Orvieto**, come nel titolo e nell'`h1` di CineTuscia; `MULTISALA_CORSO_NAME`
resta l'etichetta interna del connettore.

**File**: `scraper/scraper/connectors/cinema_multisala_corso.py`
**Classe**: `MultisalaCorsoConnector(BaseConnector)`

La registrazione in `main.py` è del padre (passo 18).

## 2. Perché un parser dedicato

`ferretticinema.it` non ha un sito proprio: la pagina è un iframe verso
`cinetusciavillage.it/mco`, il portale del circuito CineTuscia (Drupal). L'HTML **non**
contiene JSON-LD né microdata `schema.org` con gli spettacoli: gli orari stanno nel testo di
una tabella. Non è quindi riutilizzabile né `SchemaOrgExtractor` né il ripiego CineMap (la
fonte ufficiale è leggibile): serve un parser HTML dedicato.

Due passaggi: una GET per la home e una per ogni film:

1. **`GET /mco`** — elenca i film in cartellone: una card `.views-row` per film, con il
   titolo in `.views-field-title a` e il link alla scheda (`/film/multisala-corso-orvieto/<slug>`).
   La card mostra solo «OGGI» (il fixture registrato ha «OGGI CHIUSO»): non è la fonte degli
   orari settimanali.
2. **`GET` della scheda film** — la tabella `.view-display-id-pp_film_prog` porta una riga per
   giorno con gli orari. La data sta nell'attributo `content` dello
   `span.date-display-single` (ISO completo), non nella stringa «Sabato 28 Novembre»:

```html
<tr>
  <td class="views-field views-field-field-data">
    <span class="date-display-single" content="2026-11-28T00:00:00+01:00" property="dc:date">
      Sabato 28 Novembre
    </span>
  </td>
  <td class="views-field views-field-field-orari">16.00 - 18.00 - 20.00</td>
</tr>
```

La scheda porta anche i metadati: titolo (`h1.page-title`), poster (`div.film-loc img`),
trama (`.views-field-body-1.sinossi`), e i campi etichettati **Regia**, **Genere**,
**Durata**, **Nazione** (anno fra parentesi). Si leggono dal testo delle etichette, non dalle
classi CSS del tema.

## 3. Forma delle celle orario

| Cella | Esito |
|---|---|
| `18.00 - 20.00` | `["18:00", "20:00"]` |
| `16.00 - 18.00 - 20.00` | `["16:00", "18:00", "20:00"]` |
| `CHIUSO` | nessun orario (giorno saltato) |
| `DA VENERDI' 27` | nessun orario: il film inizia più avanti nella settimana |

Gli orari hanno il **punto** come separatore (`18.00`), non i due punti: un parser che cerca
solo `HH:MM` perde tutta la programmazione. Gli orari impossibili (ora > 23, minuti > 59)
vengono scartati.

## 4. Insidie

- **Nessun dato strutturato**: niente `ScreeningEvent`, quindi il filtro per data è fatto dal
  connettore confrontando `content` con la finestra `get_week_dates`; una data fuori finestra
  non entra.
- **Fuso orario**: le ore sono già italiane, nessuna conversione (al contrario di CineMap,
  che scrive UTC).
- **`DA VENERDI' 27`**: non è una chiusura ma un inizio differito; trattarla come orario
  produrrebbe una proiezione inventata.
- **Una richiesta per film**: la scheda è l'unica fonte degli orari. Un errore su una scheda
  è non fatale (voce in `errors`, fase `detail`) e le altre schede proseguono.
- **`ferretticinema.it`**: non va interrogato, è solo l'iframe che incapsula `/mco`.
- Una settimana senza orari produce `[]` senza eccezioni: «nessuna programmazione osservata».

## 5. Errori

`scrape()` non solleva:

- home irraggiungibile o illeggibile → una voce con `phase="scrape"` e l'URL `/mco`;
- scheda film irraggiungibile → una voce con `phase="detail"` e l'URL della scheda;
- pagina senza card o tabella senza orari → nessun errore, risultato vuoto.

## 6. Test

`scraper/tests/test_cinema_multisala_corso.py`, fixture reali `multisala_corso_home.html` e
`multisala_corso_film.html` (25/11→02/12/2026). `retry_request` è sostituito da un doppio.

- `test_exposes_the_configured_cinema_identity`
- `test_parses_the_real_week_schedule_from_the_film_page` — 27/11 `18:00, 20:00`; 28/11 `16:00, 18:00, 20:00`.
- `test_skips_closed_and_not_yet_scheduled_days` — `CHIUSO` e `DA VENERDI' 27`.
- `test_filters_out_dates_outside_the_requested_window`
- `test_reads_film_metadata_from_the_film_page` — regia, durata, generi, anno, trama, poster.
- `test_sends_the_project_user_agent`
- `test_records_the_error_without_raising_when_the_homepage_fails`
- `test_keeps_the_other_films_when_a_film_page_fails`
- `test_returns_empty_list_when_the_homepage_has_no_film_cards`

## 7. Aggiornamento `copertura.md`

A cura del padre (la lane non tocca il registro): riga della sala a ✅ con «HTML CineTuscia,
nessun dato strutturato» e contatori aggiornati.

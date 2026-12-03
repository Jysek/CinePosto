# Multisala Clarici (Politeama e Supercinema) — scheda connettore

> Verificato su `main` il `2026-11-30`, sulla fixture `clarici_movies.json` registrata lo stesso
> giorno. Nessuna richiesta live in questa sessione: la fixture è l'unica prova del formato.

> **Stato**: ✅ fonte ufficiale verificata, due sale da un solo connettore parametrizzato ·
> **Passo 7** del piano `docs/briefs/copertura-sale-umbria/plan.md`.
>
> Le due sale non si fondono: ogni istanza legge solo la propria chiave di `cinemas`.

## 1. Identità

| Campo | Politeama | Supercinema |
|---|---|---|
| Nome pubblico | Multisala Politeama | Multisala Supercinema |
| Slug | `multisala-politeama-clarici` | `multisala-supercinema-clarici` |
| Chiave nel JSON | `Politeama` | `Supercinema` |
| Comune | Foligno (PG) | Foligno (PG) |
| Indirizzo | Via Garibaldi 141, 06034 Foligno PG | Corso Cavour 84, 06034 Foligno PG |
| Coordinate | `42.9578779, 12.7078703` | `42.9539747, 12.7058513` |
| Sito | `https://www.cinemaclarici.it` | `https://www.cinemaclarici.it` |

Costanti in `config.py`:

```python
CLARICI_BASE_URL = "https://www.cinemaclarici.it"
CLARICI_MOVIES_URL = f"{CLARICI_BASE_URL}/backend/movies.json"
CLARICI_POLITEAMA_NAME = "Multisala Politeama Clarici"
CLARICI_POLITEAMA_SLUG = "multisala-politeama-clarici"
CLARICI_SUPERCINEMA_NAME = "Multisala Supercinema Clarici"
CLARICI_SUPERCINEMA_SLUG = "multisala-supercinema-clarici"
```

Il nome pubblico delle schede (`CINEMA_LOCATIONS` → `cinemas.json`) è quello ufficiale
del sito, «Multisala Politeama» e «Multisala Supercinema»; le costanti
`CLARICI_POLITEAMA_NAME` e `CLARICI_SUPERCINEMA_NAME` restano le etichette interne del
connettore.

**File**: `scraper/scraper/connectors/clarici.py`
**Classe**: `ClariciConnector(cinema_key, name, slug, label=None)`

```python
ClariciConnector(
    "Politeama", CLARICI_POLITEAMA_NAME, CLARICI_POLITEAMA_SLUG, label="CLARICI-POLITEAMA"
)
ClariciConnector(
    "Supercinema", CLARICI_SUPERCINEMA_NAME, CLARICI_SUPERCINEMA_SLUG, label="CLARICI-SUPERCINEMA"
)
```

La registrazione in `main.py` è del padre (passo 18).

## 2. Metodo: API ufficiale del sito

`cinemaclarici.it` è una SPA React: l'HTML non contiene la programmazione. I dati arrivano da
`https://www.cinemaclarici.it/backend/movies.json`, un array di film. Una richiesta per run, per
entrambe le sale (la seconda istanza rilegge lo stesso URL: due GET nello stesso run; se in futuro
pesa, si può condividere, ma non è stato fatto qui per non introdurre stato globale).

Ogni voce ha la forma:

```json
{
  "title": "HEXE - IL REGNO DELLE STREGHE",
  "duration": 103,
  "description": "Billie Doe, un'adolescente impulsiva…",
  "image": "https://www.cinemaclarici.it/backend/media/poster-hr-…jpg",
  "genre": "Avventura / Animazione / Famiglia / Fantasy / Commedia",
  "director": "Jason Hand",
  "cinemas": {
    "Politeama": ["Gio 26/11: 16:30(4K) 18:45(4K)", "Mer 02/12: 16:30(4K)(5€) 18:45(4K)(5€)"],
    "Supercinema": []
  },
  "validFrom": "2026-11-25T00:00:00.000Z",
  "validTo": "2026-12-02T23:59:59.999Z"
}
```

Non si usa la pagina resa né il browser: il JSON è pubblico e leggibile con una GET.

## 3. Forma delle stringhe di programmazione

Una stringa per giorno, nella forma `<Gio> <gg>/<mm>: <orari>`:

```
"Gio 26/11: 16:30(4K) 18:45(4K)"
"Mer 02/12: 16:30(4K)(5€) 18:45(4K)(5€)"
"Sab 28/11: 15:00 17:15 19:30"
```

- Il giorno della settimana è decorativo e viene ignorato.
- **L'anno non c'è**: si ricava dalla finestra `dates` (prima data). Se la finestra parte a
  dicembre e la riga è di gennaio, l'anno è il successivo; il caso opposto (finestra a gennaio,
  riga di dicembre) vale l'anno precedente.
- Ogni orario è `HH:MM` seguito da zero o più marcatori fra parentesi: `(4K)`, `(5€)`, `(VO)`.
- Gli orari con gli stessi marcatori nello stesso giorno diventano un solo `Showing`; marcatori
  diversi restano `Showing` distinti, perché l'app li mostra separati.
- I marcatori finiscono in `session_attributes` nell'ordine della fonte. `(VO)` (o `(V.O.)`,
  `(Versione originale)`) imposta anche `language="VERSIONE ORIGINALE"`.

## 4. Insidie

- **Nessun fuso orario**: gli orari sono già ora italiana. Non applicare conversioni: qui, al
  contrario di CineMap (`startDate` in UTC), convertire sposterebbe ogni proiezione di un'ora.
- **Anno assente**: un parser che usa l'anno corrente sbaglia la programmazione di Capodanno.
  La risoluzione va fatta con la finestra richiesta, non con `date.today()`.
- **Marcatori attaccati all'orario**: `18:45(4K)(5€)` non ha spazi. Un `split()` per spazi
  restituisce `18:45(4K)(5€)` come token unico: serve l'estrazione con regex.
- **Sale nello stesso oggetto**: un film può comparire in entrambe le chiavi (qui no, ma il
  formato lo permette). Il connettore deve leggere solo `cinemas[cinema_key]`, mai unire le due
  liste.
- **`isVO` di film e `(VO)` di orario possono divergere**: il connettore si fida del marcatore
  sull'orario (più preciso) e ignora il flag di film. Se il sito cambia convenzione, si aggiorna
  qui.
- Un film senza spettacoli nella finestra si scarta; una sala senza righe produce `[]` senza
  eccezioni ("nessuna programmazione osservata").

## 5. Errori

`scrape()` non solleva:

- rete/HTTP rotto → una voce in `ScrapeResult.errors` con `phase="scrape"` e l'URL del backend;
- JSON non leggibile o non array → una voce con `phase="parse"`;
- una riga con data impossibile (`31/02`) viene scartata con un warning, il resto della sala
  prosegue.

## 6. Test

`scraper/tests/test_clarici.py`, fixture reale `tests/fixtures/clarici_movies.json` (13 film,
25/11→02/12/2026).

- `test_reads_only_the_requested_cinema_key` — nessuna fusione fra le sale.
- `test_every_showing_carries_the_right_cinema_and_slug`.
- `test_parses_real_politeama_dates_and_times_from_fixture`.
- `test_parses_real_supercinema_dates_and_times_from_fixture`.
- `test_markers_become_session_attributes` — `(4K)`, `(5€)`.
- `test_keeps_film_metadata_from_the_json` — durata, regia, generi, poster, trama.
- `test_drops_showings_outside_the_requested_window`, `test_drops_the_day_before_the_window`.
- `test_vo_marker_sets_original_language_and_crosses_the_new_year` — payload minimo, `(VO)` e
  dicembre→gennaio.
- `test_returns_empty_list_when_the_cinema_has_no_line`.
- `test_scrape_reads_the_backend_and_returns_only_its_own_sala`.
- `test_records_the_error_without_raising_when_the_backend_is_unreachable`,
  `test_records_a_parse_error_when_the_payload_is_not_a_list`.

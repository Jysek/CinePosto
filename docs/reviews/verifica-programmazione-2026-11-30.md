# Referto — Verifica della programmazione: siti delle sale vs app

> Verificato su `c42a931` (2026-11-30). Audit eseguito su `main` `685b035`; il fix del finding P1 è
> in `c42a931`, quindi la produzione allineata è quella della run delle 03:00 del 2026-12-01.
> Piano: [`../briefs/verifica-programmazione/plan.md`](../briefs/verifica-programmazione/plan.md) ·
> Contratto: [`../briefs/verifica-programmazione/plan-brief.md`](../briefs/verifica-programmazione/plan-brief.md).

## 1. Verdetto

Su 416 voci pubblicate dai siti nella finestra `2026-11-30` … `2026-12-06`, la produzione ne serve
417. Sette sale su otto coincidono **esattamente** (film, data, orari) con i rispettivi siti. Il
PostModernissimo ha **una voce in più**, un difetto P1 confermato e corretto alla causa:
la voce `/extra/` di una Matinèe assorbiva lo spettacolo del film che la seguiva nel payload RSC.
Restano tre delta di **titolo** (P2, cosmetici): il film è quello giusto, cambia la forma mostrata.
L'app web mostra gli stessi film dell'API per tutte le 56 combinazioni (8 sale × 7 date), senza
schermate vuote né errori nuovi in console.

| Esito | Conteggio |
|---|---|
| Coppie (sala, data) confrontate | 56 |
| Coppie senza voci né sul sito né in app | 20 (5 sale × 4 date non pubblicate) |
| Coppie identiche, titolo compreso | 3 |
| Coppie con sole differenze di forma del titolo (maiuscole, trattino, apostrofo) | 17 |
| Coppie con un delta di titolo sostanziale | 15 (3 gruppi, §6) |
| Coppie con un difetto reale | 1 (PostModernissimo, `2026-11-30`) |
| Finding P0 | 0 |
| Finding P1 | 1 (corretto, test di regressione) |
| Finding P2 | 3 gruppi di titolo (registrati in `problemi-aperti.md`) |

## 2. Metodo

- **Momento**: run unica il `2026-11-30` alle `09:04` Europe/Rome, con snapshot API delle `09:07`
  e passata UI delle `09:19`. `latest_scraped_at = 2026-11-30T02:01:02Z` (`age_hours` 6,06),
  `is_stale = false`: la giornata odierna è **intera**, non «parziale».
- **Verità**: i siti ufficiali delle 8 sale, letti una volta per pagina (API: una per data), 1 req/s
  per host, UA `CinePosto/1.0 (+https://github.com/Jysek/CinePosto; 55837328+Jysek@users.noreply.github.com)`.
  Nessun uso del parser dei connettori come verità (l'eccezione è la diagnosi del finding, §5).
- **App**: produzione `https://cineposto.fly.dev` (API v1 + export web), non il DB locale né i JSON
  committati, che sono del `2026-11-23`.
- **Finestra**: `2026-11-30` … `2026-12-06` (`getNext7Days()`), 7 date. L'ottava data dello scraper
  (`2026-12-07`) non è visibile nell'app e non è giudicata.
- **Snapshot API**: 227 righe `showings[]` → 417 tuple (una per orario) nella finestra. La riga porta
  un array `times`, quindi «tuple = righe» non è il criterio giusto: la verifica è che ogni orario
  dell'array diventi una tupla, ed è così (417 = somma di tutti i `times`).
- **Totale `dataset`**: 318 spettacoli nel DB (archiviati inclusi), 277 attivi (somma `sources[]`).
  Le 277 meno le 227 della finestra sono 32 righe del `2026-11-29` e 18 del `2026-12-07`.
- **The Space**: sito ufficiale raggiungibile (`200`, nessuna challenge Cloudflare da rete
  residenziale). **CineMap non è stato usato**: nessuna voce «indiretta» in questo referto.
- **UCI**: il path pubblico `/api/theatres/uci-cinemas-perugia/programming/{date}` risponde `404`
  (frontend Next.js). L'audit ha usato il backend che il connettore già usa
  (`…run.app/api/theatres/…`, in `scraper/scraper/config.py`), con performances in
  `data[].screens[].<formato>[].performances[]`.
- **PostModernissimo**: pagina `/settimana` (griglia della settimana) + homepage, testo visibile via
  Playwright e screenshot; il payload RSC è servito solo a confermare e a diagnosticare.
- Materiali grezzi (HTML/JSON, script, screenshot, `diff.md`) in
  `%TEMP%\cineposto-verifica\2026-11-30\`: non si committano.

## 3. Conteggi per sala e data

Celle `sito/app`, numero di orari. `–` = né il sito né l'app pubblicano quella data.

| Sala | 30/11 | 01/12 | 02/12 | 03/12 | 04/12 | 05/12 | 06/12 | Totale |
|---|---|---|---|---|---|---|---|---|
| PostModernissimo | **9/10** | 9/9 | 9/9 | – | – | – | – | 27/28 |
| UCI Perugia | 31/31 | 29/29 | 26/26 | 6/6 | 6/6 | 7/7 | 7/7 | 112/112 |
| The Space Corciano | 30/30 | 30/30 | 32/32 | 8/8 | 8/8 | 8/8 | 9/9 | 125/125 |
| The Space Terni | 26/26 | 25/25 | 25/25 | 6/6 | 6/6 | 6/6 | 7/7 | 101/101 |
| Cinema Zenith | 6/6 | 7/7 | 7/7 | – | – | – | – | 20/20 |
| Nuovo Cinema Castello | 6/6 | 6/6 | 6/6 | – | – | – | – | 18/18 |
| Cinema Teatro Concordia | 2/2 | 2/2 | 2/2 | – | – | – | – | 6/6 |
| Cinema Metropolis | 1/1 | 3/3 | 3/3 | – | – | – | – | 7/7 |
| **Totale** | 111/112 | 111/111 | 110/110 | 20/20 | 20/20 | 21/21 | 23/23 | **416/417** |

PostModernissimo, Zenith, Castello, Concordia e Metropolis **non pubblicano** il 3-6 dicembre: la
griglia settimanale copre al massimo tre giorni avanti e la pagina non offre settimane future. Per
queste sale quelle date sono «non pubblicate dal sito», non un difetto dell'app; l'app, su quelle
date, non ha comunque voci per loro.

## 4. Differenze per coppia (sala, data)

Tutte le coppie non elencate qui hanno **zero** differenze: stesso insieme di (film, orario).

| Sala | Data | Classe | Dettaglio |
|---|---|---|---|
| postmodernissimo | 2026-11-30 | `extra` | App: *Look Back* **21:30**. Sito: nessun 21:30. Unico difetto reale (§5). |
| uci-perugia | 2026-11-30, 12-01, 12-02 | `titolo` | Sito «Scrooge: Gli spiriti del Natale» / app «Scrooge e gli spiriti del Natale». Orari identici. |
| uci-perugia | 2026-12-03 … 12-06 | `titolo` | Sito «Il re dei re» / app «Il re dei re - La più grande storia mai raccontata». Orari identici. |
| the-space-corciano, the-space-terni | 2026-12-03 … 12-06 | `titolo` | Sito «SHREK - 25MO ANNIVERSARIO» / app «Shrek». Orari identici; si perde il marcatore di riedizione. |

Le forme di titolo con sole differenze di maiuscole, trattino/due punti o apostrofo tipografico
(17 coppie, per esempio «HUNGER GAMES: L'ALBA SULLA MIETITURA» / «Hunger Games - L'alba sulla
mietitura») sono **ok**: stessa identità, forma scelta dal fuso fra fonti (§6). Anche i gruppi di
§4 con il titolo sostanziale diverso hanno film, date e orari identici: il delta è solo la stringa
mostrata.

## 5. F1 — P1 — Spettacolo fantasma del PostModernissimo (corretto)

**Cosa**: l'app serviva *Look Back* alle `21:30` di oggi (`2026-11-30`); il sito pubblica per quella
data solo `18:45`. Prova sui grezzi: griglia `/settimana` (riga «Look Back», colonna `30 NOV` →
`18:45`) e card «oggi» della homepage (`18:45`). Unico delta del ciclo, tutti gli altri orari del
PostModernissimo combaciano (9 voci su 10).

**Causa** (`scraper/scraper/connectors/postmodernissimo.py`, vecchio `_extract_shows`):
la homepage porta una seconda voce `/extra/look-back`, la Matinèe «La peggio gioventù», senza un
proprio array `shows`. `_extract_shows` prendeva il primo `"shows":[` **dopo** il record entro 5000
caratteri, senza confine: trovava quello di *Starlet* (30/11, `21:30`) e, poiché
`_resolve_film_permalink` riscrive `/extra/` in `/films/look-back`, gli orari finivano sulla scheda
di *Look Back*.

**Fix**: la ricerca si ferma al record successivo (`{"id":` prima dell'array → l'array non è nostro),
con lo stesso criterio già usato da `_extract_content`.

**Test**: `scraper/tests/test_postmodernissimo.py::test_extra_record_without_own_shows_does_not_borrow_next_film_shows`.
Rosso sul codice vecchio (`['18:45', '21:30']` invece di `['18:45']`), verde sul nuovo.

**Ri-diff offline** della coppia colpita, ri-parsando la homepage salvata: `2026-11-30` →
`16:00 L'essere amato, 16:00 Wild Horse Nine, 16:15 Fjord, 18:45 Look Back, 18:45 Wild Horse Nine,
19:00 Bellissima, 21:15 L'essere amato, 21:30 Fjord, 21:30 Starlet` = sito. La produzione si
allinea alla run delle 03:00 del `2026-12-01`.

## 6. F2/F3 — P2 — Titoli: il film è giusto, la forma no

Registrati in [`../problemi-aperti.md`](../problemi-aperti.md) (voce «Il titolo visibile è unico per
film e non segue la forma della sala»), perché la correzione non è una riga di parser ma una
decisione di progetto: un film ha **un** titolo in tutta l'app.

1. **Shrek**: la riedizione del 25° anniversario (`SHREK - 25MO ANNIVERSARIO`) appare come `Shrek`.
   Causa: `_choose_master_title` preferisce la forma non urlata, e UCI pubblica `Shrek`.
2. **Scrooge**: «Scrooge: Gli spiriti del Natale» (UCI) appare come «Scrooge e gli spiriti del
   Natale». Causa: il film è riusato via `wikidata_id` e il ramo di riuso non aggiorna il titolo.
3. **Il re dei re**: «Il re dei re» (UCI) appare con il sottotitolo lungo di The Space.

Nessuno dei tre cambia il film identificato, la data o l'orario. Non si corregge il connettore per
far tornare un titolo: serve scegliere fra titolo per sala e refresh del solo `title`.

## 7. Controlli trasversali

| Controllo | Esito |
|---|---|
| Mezzanotte (orari `00:00`–`03:59` spostati al giorno prima) | 0 casi: nessun orario del sito sotto le 04:00 nella finestra |
| Film fusi (due titoli del sito in una scheda dell'app) | 0 casi sui film con gli stessi orari; le uniche fusioni sono quelle volute per identità (`wikidata_id`) |
| Film sdoppiati (un titolo del sito in due schede) | 0 casi |
| Sala scambiata (Corciano ↔ Terni, Perugia ↔ Umbertide) | 0 casi: nessuna tupla dell'app esiste solo in un'altra sala |
| Data sbagliata | 0 casi |
| Titolo con suffisso/edizione | 3 gruppi, §6 (P2) |
| Ottava data dello scraper | non giudicata (fuori dalla finestra dell'app) |

## 8. UI web

`https://cineposto.fly.dev`, viewport 1440×900, dati letti dal DOM e salvati in `ui.json`.

| Data | Card `MovieGrid` | `film.id` distinti API | Esito |
|---|---|---|---|
| 2026-11-30 | 27 | 27 | ok |
| 2026-12-01 | 25 | 25 | ok |
| 2026-12-02 | 24 | 24 | ok |
| 2026-12-03 | 7 | 7 | ok |
| 2026-12-04 | 7 | 7 | ok |
| 2026-12-05 | 7 | 7 | ok |
| 2026-12-06 | 7 | 7 | ok |

- **Filtro per sala**: 56/56 combinazioni (8 sale × 7 date) con gli stessi titoli dell'API. Dal
  `2026-12-03` solo The Space Corciano/Terni e UCI hanno film; le altre cinque mostrano
  correttamente zero film.
- **Dettaglio per sala** (data `2026-11-30`): orari mostrati = orari attesi dall'API per tutte e
  otto le sale (Metropolis *Fatherland* 19:00, Concordia *La notte delle fragole* 18:30/21:15,
  Zenith *Il fuoco che ti porti dentro* 16:00, Castello *Fjord* 20:30, PostModernissimo *Bellissima*
  19:00, The Space Corciano *Dio ride* 21:05, The Space Terni *Fjord* 16:10, UCI *Caro mondo crudele*
  20:20).
- **Ricerche**: *Fjord*, *Mustang*, *La Gradiva* trovano il film (1 risultato ciascuna).
- **Console**: 0 messaggi, nessuna risposta API non `200`, nessuna schermata vuota. 26 screenshot
  salvati in `%TEMP%\cineposto-verifica\2026-11-30\ui\`.

## 9. Limiti dichiarati

1. Run unica del mattino: i siti possono cambiare nella giornata; il confronto vale per il
   `2026-11-30` alle `09:04`.
2. Cinque sale pubblicano solo tre date avanti: il 3-6 dicembre è «non pubblicato», non «assente».
3. L'audit è l'autorizzazione esplicita a questa verifica, non una pratica ricorrente: nessuno script
   è entrato nel repo e nulla gira in CI.
4. I metadati (poster, trama, durata, regia) sono fuori ambito: del metadato si è controllato solo
   che il titolo identifichi il film giusto.
5. Le 11 sale non integrate restano fuori: nessun finding le riguarda.
6. Gli orari già passati non sono stati giudicati: i siti li rimuovono, l'app può conservarli fino
   alla run successiva.

## 10. Riproduzione di un finding

Tutti i finding sono riproducibili con una `GET` e una data:

- **F1**: `GET https://www.postmodernissimo.com/settimana` → riga «Look Back», colonna del 30
  novembre, un solo orario `18:45`; `GET https://cineposto.fly.dev/api/v1/showings?date=2026-11-30`
  elencava anche `21:30`. Dopo il fix la riga non arriva più dal payload `/extra/`.
- **F2/F3**: `GET https://cineposto.fly.dev/api/v1/film/{25,34,42}` e confronto con i titoli
  pubblicati da The Space e UCI nella finestra (`fonti-A.json` dell'audit).

Gate eseguiti sul commit del fix: `make lint`, `make test` (114), `make test-scraper`
(297, di cui 1 `xfail`), `make check-console`. L'app non è stata toccata, quindi `make check-app-web`
non è stato rieseguito.

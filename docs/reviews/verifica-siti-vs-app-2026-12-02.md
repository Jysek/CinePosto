# Verifica siti delle sale vs app — 2026-12-02

> Verificato su `main` (`58a1403`) il `2026-12-02`, finestra `2026-12-02`..`2026-12-08`
> (`Europe/Rome`). Origine: richiesta del 2026-12-02 («verifica con Playwright se film, orari,
> immagini e doppioni dei siti dei cinema sono giusti e tutti nell'app»). Piano:
> [`../briefs/verifica-siti-vs-app/plan.md`](../briefs/verifica-siti-vs-app/plan.md).

## Verdetto

- **Programmazione**: 1369 tuple lette dai siti contro 1402 in produzione. **22 sale su 26**
  hanno conteggi identici per tutte le 7 date. I delta stanno in 4 sale e sono quasi tutti
  spiegati: giornata odierna già iniziata (spettacoli passati rimossi dal sito), aggiornamento
  live di The Space dopo lo scrape delle 17:42, e titoli scritti diversamente (encoding,
  sottotitoli, suffissi). Un solo caso richiede ancora verifica: Esperia 03-04/12 alle 21:00
  (sito «HOME», app «Hexe»).
- **Locandine**: 52/53 film con un poster 200 e immagine valida. Un poster mancava pur essendo
  pubblicato dal sito (Monicelli, film/62): **corretto**. Restano una risoluzione bassa (P2) e
  un'immagine non verificabile a occhio (P2).
- **Doppioni**: una sola scheda doppia confermata («La notte delle fragole» / «LA NOTTE
  FRAGOLE», film/13 e film/52): **fusa**. Zero spettacoli ripetuti.
- **UI**: 182/182 celle (26 cinema × 7 date) coerenti con l'API, 53/53 dettagli film, 3/3
  ricerche, zero errori console e zero richieste `/api/v1` fallite.

## Metodo

- Momento dell'audit: `2026-12-02T19:45+01:00`. Produzione: `https://cineposto.fly.dev`,
  `/health` = `ok`, `latest_scraped_at` = `2026-12-02T17:42:09Z`, `age_hours` = 1.05,
  `is_stale` = `false`, 994 spettacoli, 26 cinema.
- **Giornata odierna «parziale»**: l'audit è partito dopo le 14:00 e la fonte rimuove gli
  spettacoli già passati. I delta su `2026-12-02` non si leggono come difetti del connettore.
- Estrazione indipendente per sala secondo la tabella del piano: Playwright/renderizzato
  (PostModernissimo), API ufficiale (The Space, UCI, Clarici), JSON-LD (Zenith, Castello,
  Concordia, Ridotto), microdata (Esperia, Nido, Caporali, CineGatti, Concordia, Metropolis),
  HTML (Astra Gubbio, Frau, Pegasus, Monicelli, Corso, Lucioli, Astra San Giustino), CineMap
  come ripiego dichiarato (Don Bosco). Nessun uso del parser del connettore come verità.
- Etica di rete: una GET per pagina (API: una per data), timeout 20 s, massimo 3 tentativi,
  pausa 1 s per host, User-Agent del progetto. Nessun `make scrape`, seed o deploy.
- Snapshot grezzo **prima** del parsing in `%TEMP%\cineposto-verifica\2026-12-02\`; niente di
  questo materiale è entrato nel repository.
- The Space non ha risposto `403`: l'API ufficiale, con token guest, ha dato `200` su tutte le
  7 date per entrambe le venue. Nessun ripiego CineMap.
- Le 5 lane delle fonti e la lane UI sono partite in parallelo su file disgiunti; il padre ha
  fatto preflight, merge/diff, poster, doppioni, fix e referto.

## Le 26 sale: conteggi sito vs app

| Sala | Sito | App | Esito |
|---|---|---:|---|
| cinema-astra-gubbio | 2 | 2 | ok |
| cinema-esperia | 37 | 37 | 5 titoli cosmetici + 2 casi HOME/Hexe |
| cinema-monicelli | 21 | 21 | ok |
| cinema-metropolis | 16 | 16 | ok |
| cinema-nido-dell-aquila | 16 | 16 | ok |
| cinema-sala-frau | 15 | 15 | ok |
| cinema-teatro-astra-san-giustino | 0 | 0 | muta sul sito e in app: coerente |
| cinema-teatro-concordia | 18 | 18 | ok |
| cinema-don-bosco | 0 | 0 | muta sul sito (CineMap) e in app: coerente |
| cinema-zenith | 43 | 43 | ok |
| cinema-ridotto-assisi | 2 | 2 | ok |
| cinema-sala-pegasus | 17 | 17 | ok |
| politeama-lucioli | 146 | 146 | ok |
| multisala-corso | 30 | 30 | ok |
| multisala-politeama-clarici | 90 | 90 | ok |
| multisala-supercinema-clarici | 65 | 65 | ok |
| cinema-caporali | 38 | 38 | ok |
| nuovo-cinema-carpine | 9 | 9 | ok (pubblica 5 date, non «sempre in allestimento») |
| nuovo-cinema-castello | 46 | 46 | ok |
| cinema-melies | 19 | 19 | ok |
| postmodernissimo | 67 | 67 | ok (Rocky verificato a mano: 07/12 21:15, 08/12 19:00) |
| cinema-ed-lewis | 0 | 0 | muta; il programma è sui social (limite dichiarato) |
| sant-angelo-cinematografo | 0 | 0 | muta: «IN ALLESTIMENTO» in 7/7 colonne |
| the-space-corciano | 234 | 246 | D0 parziale + drift serale dopo le 17:42 |
| the-space-terni | 188 | 203 | D0 parziale |
| uci-perugia | 252 | 256 | D0 parziale + titoli cosmetici |
| **Totale** | **1369** | **1402** | |

## Matrice 26 × 7 (sito/app)

`=` significa conteggi identici in quella cella. Numeri solo dove differiscono.

| Sala | 02 | 03 | 04 | 05 | 06 | 07 | 08 | tot sito/app |
|---|---|---|---|---|---|---|---|---|
| cinema-astra-gubbio | = | = | = | = | = | = | = | 2/2 |
| cinema-esperia | = | = | = | = | = | = | = | 37/37 |
| cinema-monicelli | = | = | = | = | = | = | = | 21/21 |
| cinema-metropolis | = | = | = | = | = | = | = | 16/16 |
| cinema-nido-dell-aquila | = | = | = | = | = | = | = | 16/16 |
| cinema-sala-frau | = | = | = | = | = | = | = | 15/15 |
| cinema-teatro-astra-san-giustino | = | = | = | = | = | = | = | 0/0 |
| cinema-teatro-concordia | = | = | = | = | = | = | = | 18/18 |
| cinema-don-bosco | = | = | = | = | = | = | = | 0/0 |
| cinema-zenith | = | = | = | = | = | = | = | 43/43 |
| cinema-ridotto-assisi | = | = | = | = | = | = | = | 2/2 |
| cinema-sala-pegasus | = | = | = | = | = | = | = | 17/17 |
| politeama-lucioli | = | = | = | = | = | = | = | 146/146 |
| multisala-corso | = | = | = | = | = | = | = | 30/30 |
| multisala-politeama-clarici | = | = | = | = | = | = | = | 90/90 |
| multisala-supercinema-clarici | = | = | = | = | = | = | = | 65/65 |
| cinema-caporali | = | = | = | = | = | = | = | 38/38 |
| nuovo-cinema-carpine | = | = | = | = | = | = | = | 9/9 |
| nuovo-cinema-castello | = | = | = | = | = | = | = | 46/46 |
| cinema-melies | = | = | = | = | = | = | = | 19/19 |
| postmodernissimo | = | = | = | = | = | = | = | 67/67 |
| cinema-ed-lewis | = | = | = | = | = | = | = | 0/0 |
| sant-angelo-cinematografo | = | = | = | = | = | = | = | 0/0 |
| the-space-corciano | 14/32 | = | 31/30 | 38/34 | = | 32/31 | = | 234/246 |
| the-space-terni | 10/25 | = | = | = | = | = | = | 188/203 |
| uci-perugia | 16/20 | = | = | = | = | = | = | 252/256 |

Lettura dei delta:

- **D0 (02/12)**: sito < app su The Space e UCI perché la fonte ha già rimosso gli spettacoli
  passati (audit alle 19:45). Informativo.
- **The Space 04-07/12**: piccoli scarti su spettacoli serali (es. 18:00 sul sito, 18:15 in app;
  22:20/22:40), coerenti con un aggiornamento live della fonte dopo lo scrape delle 17:42.
  Informativo con riserva: non è un difetto riproducibile del connettore.
- **Titoli cosmetici**: The Space usa mojibake (`SUCCEDER├Ç`), suffissi di riedizione
  (`SHREK - 25MO ANNIVERSARIO` contro `Shrek`); UCI aggiunge `C A` e perde apostrofi
  (`RISVEGLIO DI BOI NA`); Esperia tronca (`Hexe`, `Lorenzo`). Stesso film e stesso orario:
  P2, non si corregge (decisione 17 del brief).

## Locandine

53 film nella finestra. Foglio contatti: `%TEMP%\...\posters-sheet.html` e `ui\posters.png`;
verdetti in `posters-visual.md`.

| Esito | Conteggio | Dettaglio |
|---|---:|---|
| ok | 51 | titolo leggibile coerente, 200, immagine valida |
| poster-mancante | 1 | `film/62` «LA BAMBOLA» (Monicelli): `poster_url` nullo, ma il sito pubblica `Labambola100x70_Manifesto-1.jpg` — **P1, corretto** |
| risoluzione bassa | 1 | `film/57` «Lei che brilla nella battaglia»: 230×345 — P2 |
| non verificabile | 1 | `film/2` «L'essere amato»: immagine 16:9 senza titolo, nessuna prova che sia un altro film — P2 |
| rotto / non-immagine | 0 | — |

Nessun poster è risultato l'immagine di un altro film. `film/57` è correttamente «The
Wonderers» (titolo internazionale dell'opera di Joséphine Japy).

## Doppioni

| Caso | Esito | Prova |
|---|---|---|
| film/13 «La notte delle fragole» vs film/52 «LA NOTTE FRAGOLE» | **confermato, fuso** | 2026, entrambi 91 min; titoli uguali salvo «DELLE» e maiuscolo; 52 usato solo da Nido dell'Aquila |
| stessa `(sala, data, film, orario)` due volte | 0 | `doppioni.json` |
| orario ripetuto dentro lo stesso `times` | 0 | `doppioni.json` |

## Finding

### P0

Nessuno.

### P1

1. **Poster mancante con sorgente che lo pubblica** — `film/62` «LA BAMBOLA» (Monicelli).
   `GET /api/v1/showings` → `poster_url = null`; il sito
   `https://www.cinemanarni.com/` pubblica
   `.../2026/11/Labambola100x70_Manifesto-1-210x300.jpg`. Causa: `parse_programming` non
   estraeva `source_poster`. **Corretto** in `76e00fe` (`cinema_monicelli.py`); test rosso sul
   codice vecchio e verde sul nuovo.
2. **Scheda doppia** — `film/13` e `film/52`. **Corretto** in `58a1403`
   (`title_aliases.py`): alias `LA NOTTE FRAGOLE` → `La notte delle fragole`, con test di
   fusione. Rosso sul codice vecchio (2 schede), verde sul nuovo (1).
3. **Esperia 03-04/12 21:00: film diverso** — il sito espone «HOME» (film immersivo di 19 min,
   `films/home/`), l'app ha «Hexe - Il regno delle streghe». Il connettore attuale, riletto
   sulla pagina attuale, estrae correttamente «HOME»: il delta non è riproducibile come bug di
   codice. Va verificato alla prossima run; per ora resta in `problemi-aperti.md`.

### P2

- **Titoli cosmetici** (decisione 17 del brief, non si correggono): encoding The Space, suffissi
  di riedizione, `C A` di UCI, forme troncate di Esperia. Restano in `problemi-aperti.md`.
- **`film/57` locandina 230×345** — corretta ma sotto la soglia di leggibilità.
- **`film/2` locandina non verificabile** — immagine 16:9 senza titolo.

### Informativi

- Giornata `2026-12-02` parziale: il sito rimuove gli spettacoli passati.
- The Space: scarti serali comparsi dopo lo scrape delle 17:42.
- Don Bosco: la pagina CineMap non espone `ScreeningEvent`; il testo renderizzato dice «0
  spettacoli questa settimana». Ed Lewis: nessun orario sul sito comunale, programma sui social.

## Limiti dichiarati

- **Una sola run**: i delta da aggiornamento live della fonte (The Space, Esperia) non si
  distinguono da un errore permanente senza una seconda run ravvicinata.
- **Giornata D parziale**: le celle di oggi non sono confrontabili a parità di orologio.
- **Don Bosco** è giudicato su CineMap, non sul sito ufficiale (Google Sites senza dati
  strutturati): ripiego dichiarato.
- **Ed Lewis** non ha un sito con orari: il limite è la fonte, non l'app.
- **Poster**: il giudizio visivo è a occhio sul foglio contatti; un'immagine promozionale senza
  titolo non è verificabile con certezza (`film/2`).
- **UI**: la matrice confronta l'app con l'API di produzione, non con i siti; la verità sulle
  fonti è nella sezione programmazione.

# Censimento delle piattaforme

> Verificato su `main` (`48eeef3`) il `2026-12-09`. Dato: `scraper/data/platform_census.json`.
> Strumento: `python -m scraper.tools.platform_census --fetch` (una sola passata).

## A cosa serve

Il censimento del ciclo `v1-scraper-nazionale` (passo 9) decide **quali piattaforme
meritano un connettore**. Una piattaforma entra solo se valgono tutte e quattro le
condizioni del brief:

1. almeno **5 sale** del registro usano lo stesso dominio o lo stesso schema di URL;
2. markup o API documentabile in una scheda in `docs/scraper/connettori/`;
3. i dati esposti includono data, orario, titolo e collegamento alla sala;
4. una **GET alla pagina della sala** basta, senza login e senza aggirare protezioni.

Se una condizione manca, la piattaforma resta `pending` nel report e nel registro.
Un sito che risponde 403 non si insiste: si registra e si passa oltre.

## Metodo

- **Campione**: 50 sale scelte in modo deterministico e **pesato sui domini**. Prima
  una sala per ogni dominio condiviso (i domini con più cinema prima), poi la seconda
  e la terza sala dei domini più grandi, infine i siti singoli a passo costante.
  Social e aggregatori noti (`facebook.com`, `mymovies.it`, `staseraalcinema.it`) non
  si interrogano.
- **Richieste**: una GET alla home (o alla pagina di sala indicata dal registro) per
  ogni sala del campione, `User-Agent: CinePosto/1.0 (+repository; contatto)`,
  intervallo di **1 secondo** tra una richiesta e la successiva. Nessun retry,
  nessun login, nessuna rotazione di User-Agent. La passata del `2026-12-09` ha
  fatto **50 richieste in 50 secondi**; 46 risposte `200`, 4 `404`, **0 `403`**.
- **Classificazione offline**: l'HTML salvato viene riletto senza rete. Il report
  distingue `screening_event` / `movie_schema` (schema.org), `html_schedule`
  (tabella giorni/orari senza schema.org), `json_ld`, `microdata`, `wordpress` e i
  domini di biglietteria citati nel markup. La data del censimento non cambia se il
  report viene ricostruito dagli HTML.
- **Limite dichiarato**: il campione misura le piattaforme, non tutte le 849 sale.
  I conteggi per dominio vengono dal registro intero; la struttura della pagina dal
  campione. Una sala non campionata resta `pending` finché non ha una fixture.

## Piattaforme con almeno 5 sale

Ordinate per numero di sale nel registro. Il 2026-12-09:

| Dominio | Sale nel registro | Campionate | Struttura | Esito |
|---|---:|---:|---|---|
| `thespacecinema.it` | 16 | 3 | schema.org `Movie` | catena già coperta (passi 7-8) |
| `ucicinemas.it` | 16 | 3 | schema.org `Movie` + JSON-LD | catena già coperta (passi 7-8) |
| `cinetecadibologna.it` | 5 | 3 | JSON-LD, WordPress, `18tickets` | `pending`: nessun markup di programmazione unico per le 5 sale |
| `giomettirealestatecinema.it` | 5 | 3 | orari HTML (`scheda-programmazione-cinema`) | `pending`: connettore non scritto in questo ciclo |
| `ilregnodelcinema.com` | 5 | 3 | orari HTML Creaweb (`filmContainer` + `orario_`) | **coperta** (passo 10) |
| `notoriouscinemas.it` | 5 | 2 | orari HTML Creaweb, stessa struttura | **coperta** (passo 11) |

Le piattaforme con 4 sale (`cinelandia.it`, `circuitocinemabologna.it`) restano sotto
la soglia del brief; i domini con 2-3 sale sono siti di sala o circuiti minori.

## Le due piattaforme nuove

### `ilregnodelcinema.com` — connettore `RegnoDelCinemaConnector`

Il portale pubblica una pagina per cinema (`/moretto/`, `/multisalaoz/`, `/sociale/`,
`/multisalaportanova/`, `/eliseo/infocinema.php`) con l'intera settimana: ogni film è
un `div.filmContainer` con titolo, regia, genere, durata e locandina, e gli orari
stanno in `ul.orari > li` (`.dayName` «Mercoledì 09/12» + `span.orario_`). Una GET
per sala copre gli 8 giorni della run.

- **Fixture**: `tests/fixtures/census/regnodelcinema_moretto_2026-12-09.html` (23
  film), `..._oz_...` (32 film). La pagina Delfino è il portale senza orari: 0 film,
  nessun errore (`..._delfino_...`).
- **Sale verificate e coperte dal registro**: Cinema Moretto, Multisala Oz. Sociale,
  Portanova e Delfino restano `pending`: le prime due non sono state campionate,
  Delfino punta al portale e non pubblica orari in quella pagina.
- **`robots.txt`**: il server risponde `200` con la home (soft 404, nessuna regola
  `Disallow`). La pagina di sala è pubblica e non richiede login.

### `notoriouscinemas.it` — connettore `NotoriousCinemasConnector`

Stesso tema Creaweb/Webtic del Regno: una pagina per cinema
(`/cagliari/index.php`, `/rovigo/index.php`, ...) con `div.filmContainer`,
`ul.orari` e `span.orario_`. Anche qui una GET per sala copre la settimana
pubblicata (le due fixture mostrano solo il giorno del censimento).

- **Fixture**: `tests/fixtures/census/notorious_cagliari_2026-12-09.html` (19 film),
  `..._rovigo_...` (18 film).
- **Sale verificate e coperte dal registro**: Notorious Cinemas Cagliari e Rovigo.
  Sesto San Giovanni, Fiume Veneto e Gloria Milano restano `pending` (stesso schema
  di URL, nessuna fixture in questo ciclo).
- **`robots.txt`**: `404 Not Found` (nessuna restrizione pubblicata).

## Falsi positivi e link rotti del censimento

Quattro home del campione hanno risposto `404` e sono registrate nel report senza
essere state corrette a mano:

| Sala | URL | Nota |
|---|---|---|
| Nuovo Cinema Varese | `filmstudio90.it/cinema-teatro-nuovo-varese/` | URL del registro da rivalutare |
| Arena 4 Palme (Bari) | `multicinemagalleria.it/arena-4-palme-2/` | URL del registro da rivalutare |
| Cinema Centrale (Viareggio) | `viareggiocinema.com/cinema-centrale/` | URL del registro da rivalutare |
| Giometti Cinema Pesaro | `ucicinemas.it/uci_pesaro/index.php/` | il dominio UCI non serve più questa sala |

Le prime tre restano `pending`; la quarta è una sala già `pending` con un `website`
da correggere in un ciclo di manutenzione del registro. Nessuna di queste è una
piattaforma candidata.

## File e comandi

```text
python -m scraper.tools.platform_census --fetch   # l'unica passata live (1 req/s)
python -m scraper.tools.platform_census           # ricostruisce il report dagli HTML
```

- `scraper/data/platform_census.json` — report committato (meta, 50 campioni, piattaforme).
- `scraper/output/census/` — HTML grezzi e `robots.txt` della passata, **non** versionati.
- `scraper/tests/fixtures/census/` — le 5 pagine scelte come fixture dei connettori.

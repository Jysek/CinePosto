# Brief — Verifica siti delle sale vs app: programmazione, locandine, doppioni

> Verificato su `main` (`191972d`) il `2026-12-02`. Classe `L`, stile `full`.
> Contesto: [`docs/panoramica.md`](../../panoramica.md),
> [`docs/scraper/copertura.md`](../../scraper/copertura.md),
> [`docs/scraper/architecture.md`](../../scraper/architecture.md),
> [`docs/backend/api.md`](../../backend/api.md), [`docs/app/overview.md`](../../app/overview.md).
> Piano di esecuzione: [`plan.md`](plan.md).

## Obiettivo

Nella finestra visibile nell'app (oggi..+6, `Europe/Rome`), per **tutte e 26 le sale del registro**:

1. ogni coppia **(film, data, orario)** pubblicata dal sito della sala compare in produzione con la
   stessa data e lo stesso orario, e ogni voce in produzione ha riscontro nel sito;
2. ogni film ha la **locandina giusta**: presente, raggiungibile, leggibile e riferita a quel film;
3. nessun **doppione**: né lo stesso film in due schede, né lo stesso spettacolo ripetuto;
4. nessuna sala scambiata, nessun titolo che identifichi un altro film.

Il risultato è un referto con prove riproducibili e, per ogni difetto confermato, un fix alla causa
con test di regressione.

## Eredità del ciclo precedente

Le decisioni **1-13** di
[`../verifica-programmazione/plan-brief.md`](../verifica-programmazione/plan-brief.md) restano
valide e non si riaprono: verità = sito ufficiale (CineMap solo ripiego dichiarato), app =
produzione `https://cineposto.fly.dev`, finestra = 7 date dell'app, run unica, orari esatti,
match titoli conservativo senza `fuzzy_match`, multi-sala come insieme di orari, mezzanotte sulla
data etichettata dal sito, etica delle richieste, materiali in `%TEMP%`, test rosso/verde,
nessun `make scrape`/seed/deploy senza richiesta.

Quel ciclo copriva **8 sale** ed escludeva poster e doppioni: non è più lo stato di oggi.

## Decisioni nuove (chiuse il 2026-12-02)

14. **Perimetro: tutte e 26 le sale** del registro di `copertura.md`, comprese le quattro oggi
    mute (Astra San Giustino, Don Bosco, Ed Lewis, Sant'Angelo): il silenzio va verificato, non
    presunto.
15. **Immagini**: per ogni film della finestra si controlla che `poster_url` esista, risponda
    `200` con un tipo immagine, abbia dimensioni plausibili, e che l'immagine sia la locandina di
    **quel** film. Il giudizio visivo si fa su un foglio contatti unico (tutte le copertine con
    titolo) più i dettagli film dell'app. Un poster assente con sorgente che non ne pubblica non è
    difetto; un poster di un altro film è P1; un poster rotto o non-immagine è P1; una risoluzione
    bassa è P2.
16. **Doppioni**: due classi, entrambe in ambito.
    - *scheda*: due `film.id` per lo stesso film (chiave normalizzata + anno, `wikidata_id`, o
      giudizio manuale sulle due fonti). Se le due schede compaiono nella stessa sala/data è P1;
      se compaiono in sale diverse è comunque P1 per l'utente, che vede due card dello stesso film.
    - *spettacolo*: stessa `(sala, data, orario)` due volte, anche dentro lo stesso array `times`.
    La correzione passa da `title_aliases.py` / `match_cross_source` con test, oppure resta in
    `problemi-aperti.md` se la fusione non è sicura.
17. **Correzioni**: si correggono solo i difetti **confermati** con prova, alla causa, con test di
    regressione che fallisce sul codice vecchio. I delta di titolo solo cosmetici non si
    correggono: restano in `problemi-aperti.md`, dove la decisione «titolo unico o titolo per
    sala» è già aperta.
18. **Passata UI completa**: matrice 26 sale × 7 date più un dettaglio per ogni film della
    finestra, più tre ricerche. Nessuna combinazione saltata; una cella non giudicata è un buco
    del referto.
19. **Fonte che non risponde**: fino a 3 tentativi (come `REQUEST_RETRY`), poi la sala è «non
    valutabile» nel referto. The Space da datacenter resta il caso noto: si usa CineMap e si marca
    «indiretto».
20. **Referto**: `docs/reviews/verifica-siti-vs-app-<D>.md`, con intestazione
    `> Verificato su <sha> (<data>).`; riga in `docs/stato-e-diario.md`.
21. **Browser**: strumenti Playwright MCP della sessione, screenshot e script in
    `%TEMP%\cineposto-verifica\<D>\`. Se una sessione non ha l'MCP, ripiego su `npx playwright` in
    `%TEMP%`: nessuna dipendenza nuova nel repo.

## Fatti verificati il 2026-12-02 (18:5x Europe/Rome)

- `GET /api/v1/dataset`: `latest_scraped_at = 2026-12-02T17:42:09Z`, `age_hours = 0.62`,
  `is_stale = false`, 994 spettacoli, **26 cinema**.
- `GET /api/v1/showings?date_from=2026-12-02&date_to=2026-12-08`: 687 righe, **53 film distinti**
  nella finestra. Sessione serale: la giornata odierna si giudica «parziale».
- Sale mute: Astra San Giustino 0, Don Bosco 0, Ed Lewis 0, Sant'Angelo 0. Astra Gubbio ha 1 solo
  spettacolo.
- Un film senza `poster_url`: `film/62` «LA BAMBOLA» (Monicelli).
- Sospetto doppione già visibile: `film/13` «La notte delle fragole» (2026) e `film/52`
  «LA NOTTE FRAGOLE» (2026, Nido dell'Aquila).
- Il web di produzione è un export statico che chiama `/api/v1` sullo stesso dominio
  (`deploy/web.Dockerfile:12`); la home mostra una card per film, non per spettacolo.
- Finestra app: `getNext7Days()` = 7 date; lo scraper ne produce 8. L'ottava non si giudica.
- Fonti e formati: tabella del piano, letta da `scraper/scraper/config.py` e dai connettori.

## Vincoli

- Nessuna dipendenza nuova, nessun cambio al contratto JSON o API.
- Non si committano snapshot, screenshot, script di audit o `scraper/output/_prod_*.json`.
- Italiano in commenti, commit, referto.
- Gate se si tocca codice: `make lint`, `make test`, `make test-scraper`, `make deploy-test`,
  `make check-console`; `make check-app-web` se si tocca l'app. Fallback nativo se Docker è spento.
- Documentazione dell'area aggiornata nello stesso commit del fix; diario a fine sessione.

## Criteri di successo

1. Il referto ha la tabella delle **26 sale** (conteggi sito/app, differenze esplicite) e la
   matrice **26×7** della UI.
2. Zero delta non giudicati: ogni riga è «ok», «informativo» o un finding con prova.
3. Ogni film della finestra ha un verdetto sulla locandina: presente, raggiungibile, giusta.
4. Zero doppioni non giudicati: ogni candidato è «confermato» o «falso positivo» con motivo.
5. Per ogni difetto confermato: test di regressione rosso/verde, oppure voce in
   `problemi-aperti.md` con prova e data.
6. Gate verdi se il ciclo tocca codice; `docs/` e diario aggiornati; `main = origin/main`.

## Esclusioni

- Sale non integrate, arene e rassegne estive: restano fuori perimetro.
- Trama, durata, regia e generi: si verificano solo come contorno del dettaglio film, non come
  finding a sé.
- `make scrape`, seed e deploy in produzione senza richiesta esplicita.
- Rifacimento dei connettori o refactor non richiesti dal fix.
- Aggiornamento delle dipendenze e modifiche alla CI.

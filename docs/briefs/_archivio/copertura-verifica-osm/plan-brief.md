# Brief — Doppio check dell'inventario sale umbre (OSM + MiC giugno 2026)

> Verificato su `main` (`736ba7b`) il `2026-12-01`. Classe `M`, stile `full`.
> Contesto: [`docs/scraper/copertura.md`](../../scraper/copertura.md),
> [`docs/problemi-aperti.md`](../../problemi-aperti.md),
> [`docs/briefs/copertura-100-sale/plan-brief.md`](../copertura-100-sale/plan-brief.md).
> Piano di esecuzione: [`plan.md`](plan.md).

## Obiettivo

Chiudere il dubbio «`copertura.md` copre tutte le sale dell'Umbria o ne manca qualcuna?»
con un doppio check indipendente: le fonti del ciclo precedente vengono rifatte con
prove datate, l'elenco MiC viene aggiornato all'edizione **giugno 2026**, e OSM viene
interrogato davvero (oggi è raggiungibile via mirror). Il risultato atteso è una prova
scritta, non un lavoro vuoto: se non emerge nessuna sala nuova, il registro lo dichiara
con la tabella di riconciliazione; se emerge, la sala entra nello stesso ciclo.

## Fatti verificati il 2026-12-01

- Il registro dichiara **26 sale permanenti**, tutte implementate, **92 comuni** spuntati
  (19 con sala, 73 senza), 4 voci chiuse con prova, 11 escluse, 12 arene fuori perimetro.
  Verificato su `copertura.md` (intestazione `347b4a1`).
- Il piano `copertura-100-sale` è **tutto `DONE`** (ultimo passo `6eb0063`, chiusura
  documentale `dbec7fc`): non ha nessun `TODO` da riprendere.
- **OSM è raggiungibile dal mirror `maps.mail.ru`** (VK Maps): query nodi+way+relation
  `amenity=cinema` nel bbox umbro (42.3,11.8,43.7,13.3) → `200` in ~5,6 s, **47 elementi**.
  Le istanze ufficiali restano in errore: `overpass-api.de` 406/timeout, `z.overpass-api.de`
  502, `lz4` risposta di errore, `overpass.private.coffee` timeout.
- Dei 47 elementi OSM, **24 sono in Umbria**: 21 delle 26 sale del registro (compresa
  «Cinema Corso» di Orvieto = Multisala Corso), più Pavone (escluso), Sala multimediale
  di Cascia ed Eden di Città di Castello (non implementabili). **Nessuna sala nuova.**
  Restano assenti da OSM 5 sale del registro: Esperia, Nido dell'Aquila, Don Bosco,
  Carpine, Ridotto di Assisi.
- Il MiC ha pubblicato l'elenco sale storiche attive **giugno 2026**
  (`Elenco-Sale-Storiche-Attive_06-26.pdf`, 19 pagine, pubblicato il 15/07/2026): **21
  righe `11-UMBRIA`**, di cui **19 già in registro** e **2 arene** (Arena estiva Giardini
  del Frontone, Piattaforma di Umbertide). Il registro usa ancora il 6° aggiornamento del
  3/11/2025.
- **Oggi 2026-12-01 è già stata fatta una run live** in produzione (53 film, 19 fonti
  fresche, 1 timeout) e il Gate V locale (26 cinema, 53 film, 506 spettacoli, 0 errori).
  Una seconda run oggi è un'**eccezione esplicita** alla regola una-run-al-giorno.
- Gate del repo: `make lint`, `make test`, `make test-scraper`, `make deploy-test`,
  `make check-console`, `make check-app-web`; CI con gli stessi comandi. Conteggi
  documentati: 451 test scraper (450 pass + 1 `xfail`), 114 backend, 7 entrypoint.
- `scraper/output/_prod_films_audit.json` è non tracciato e non va committato.

## Decisioni chiuse (non si riaprono)

1. **Obiettivo** — Domanda: il ciclo deve provare la completezza o portare a connettore
   anche le voci non implementabili? Risposta: **provare la completezza** con OSM e MiC
   giugno 2026; nuovi connettori solo se emerge una sala con fonte leggibile.
   Conseguenza: Cascia, Impero di Norcia, Eden e Palazzo del Frumentario restano fuori
   con la prova già scritta.
2. **Ciclo nuovo** — Domanda: si aggiorna `copertura-100-sale` o si apre un ciclo nuovo?
   Risposta: **ciclo nuovo** `copertura-verifica-osm`, che eredita le decisioni del brief
   precedente senza riaprirle. Conseguenza: il piano chiuso non si tocca.
3. **Doppio check del vecchio piano** — Domanda: cosa si rifà? Risposta: **solo la parte
   di verifica** (passi 1-3 del vecchio piano: fonti pubbliche, 92 comuni, 4 voci), con
   prove datate nuove; i passi di codice restano `DONE`. Conseguenza: nessun rifacimento
   di connettori, Gate V del ciclo precedente o push già fatti.
4. **Ampiezza** — Domanda: si ri-cercano uno per uno i 73 comuni? Risposta: **no**, il
   doppio check è *bounded*: fonti commerciali e istituzionali + OSM sull'intera regione,
   con riconciliazione sui 92 comuni. Conseguenza: niente 73 ricerche web ripetute.
5. **Accesso a OSM** — Domanda: si usa il mirror VK? Risposta: **sì**, `maps.mail.ru` come
   fonte una tantum, con fallback sulle istanze ufficiali, due tentativi massimi, User-Agent
   del progetto, 1 req/s, nessun loop. Conseguenza: se anche il mirror cade, il ciclo
   chiude con «OSM non disponibile» datato.
6. **Contraddizioni** — Domanda: cosa succede se il doppio check smentisce il registro?
   Risposta: **si corregge il registro nello stesso ciclo** con prova datata; una sala
   nuova con fonte leggibile si integra (anagrafica, connettore, test, fixture, scheda,
   run, app). Conseguenza: il passo condizionale è obbligatorio solo se scatta.
7. **Debiti vicini** — Domanda: San Giustino, Ed Lewis e indirizzo Sala Frau entrano qui?
   Risposta: **no**, restano in `problemi-aperti.md` per un piano dedicato. Conseguenza:
   nessuna fixture o fonte riscritta in questo ciclo.
8. **Arene** — Domanda: si riapre il perimetro? Risposta: **no**, restano fuori con la
   regola stagionale già scritta. Conseguenza: le 2 arene del MiC giugno 2026 sono solo
   riconfermate fuori perimetro.
9. **Run live** — Domanda: si esegue una run completa? Risposta: **sì, oggi stesso**, come
   eccezione esplicita alla regola una-run-al-giorno, una sola volta e con la data
   registrata nel diario. Conseguenza: l'eccezione va scritta, non nascosta.
10. **Esecuzione** — Domanda: lane parallele? Risposta: **no**, tutto `single`: i file sono
    condivisi e il lavoro è documentale. Conseguenza: nessuna onda, nessun merge.

## Vincoli

- Regole di `AGENTS.md`: italiano in codice e documenti, commit atomici, `docs/` aggiornata
  nello stesso commit, nessuna dipendenza nuova, nessun Alembic, nessun `push --force`,
  mai push su `upstream`.
- Scraping etico: `robots.txt` prima di ogni host, 1 req/s, UA
  `CinePosto/1.0 (+https://github.com/Jysek/CinePosto; 55837328+Jysek@users.noreply.github.com)`,
  nessun ciclo. La run live è una sola e autorizzata oggi come eccezione.
- `scrape()` non solleva: gli errori vanno in `ScrapeResult.errors` con `make_error(...)`.
- Contratti JSON e API invariati: si aggiungono solo righe.
- Non si toccano `docs/iss/**`, i materiali d'esame, i brief e i referti storici.
- Il file non tracciato `scraper/output/_prod_films_audit.json` non entra in nessun commit.

## Criteri di successo

1. `docs/scraper/copertura.md` ha una sezione **«Doppio check 2026-12-01»** con CineMap,
   ANEC, MiC giugno 2026 e OSM: per ogni fonte URL, data, esito HTTP e numero di sale.
2. La riga MiC nella tabella fonti cita il PDF **giugno 2026** con le 21 righe `11-UMBRIA`
   (19 permanenti + 2 arene), non più il 6° aggiornamento del 2025.
3. La tabella OSM riconcilia **tutti i 24 elementi umbri** a una riga del registro, a una
   voce esclusa o a una non implementabile; zero «da verificare»; le 5 sale assenti da OSM
   sono nominate; nessun candidato nuovo, oppure il candidato è integrato.
4. Le 4 voci non implementabili e le 2 arene citate dal MiC hanno un esito datato e
   definitivo; nessun connettore nuovo per loro.
5. La run live di oggi è eseguita **una sola volta**: conteggi, errori e sale senza film
   sono registrati; `validate_output.py` è pulito; `make health-sources` non mostra fonti
   mute nuove.
6. Seed su DB temporaneo con le 26 sale, export web pulito e filtro con tutte le sale;
   `make test` verde.
7. `docs/problemi-aperti.md`: la voce OSM è cancellata se risolta. `docs/stato-e-diario.md`:
   riga con l'eccezione della run e l'esito del doppio check. Intestazioni `Verificato su`
   allineate nei documenti toccati.
8. Gate verdi (`make lint`, `make test`, `make test-scraper`, `make deploy-test`,
   `make check-console`, `make check-app-web`), CI verde, `main` = `origin/main`, nessun
   segreto, `.db`, cache o file non tracciato nel commit.

## Esclusioni

- Arene e rassegne stagionali: resta solo la regola di perimetro già scritta.
- Qualità delle fonti di San Giustino e di Ed Lewis, indirizzo della Sala Frau: piano
  dedicato.
- Nuovi connettori per Cascia, Impero di Norcia, Eden e Palazzo del Frumentario: nessuna
  fonte leggibile oggi.
- Ricerca web ripetuta sui 73 comuni senza sala: il doppio check è bounded.
- Deploy e seed in produzione oltre la run live e le verifiche locali.
- Aggiornamenti di dipendenze, refactor non richiesti, migrazione ad Alembic.

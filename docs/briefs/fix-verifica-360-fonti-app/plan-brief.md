# Brief — Fix dei finding della verifica 360 fonti vs app

> Verificato su `main` (`a31ee4d`) il `2026-12-03`. Classe `L`, stile `full`.
> Referto di partenza: [`verifica-360-fonti-app-2026-12-03.md`](../../reviews/verifica-360-fonti-app-2026-12-03.md).
> Brief del ciclo diagnostico: [`../verifica-360-fonti-app/plan-brief.md`](../verifica-360-fonti-app/plan-brief.md).
> Problemi aperti: [`../../problemi-aperti.md`](../../problemi-aperti.md).

## Obiettivo

Chiudere i **147 finding** del referto (4 P0, 9 P1, 134 P2) e le **7 divergenze di scheda sala**, così
che l'app mostri gli stessi orari, la stessa forma del titolo e gli stessi dati di sala dei siti
ufficiali delle 26 sale. La chiusura è provata da una **nuova verifica 360** (26×8, due run A/B, UI)
e da un referto datato che si legge da solo. Il poster del film 57 è verificato: è dello stesso film,
non è un difetto.

## Fatti verificati

| Fatto | Prova |
|---|---|
| Il referto conta 147 finding: 4 P0 (Melies 10/12), 9 P1 (Esperia 3-4/12, Conan 7-9/12), 134 P2 di titolo in 15 forme | `docs/reviews/verifica-360-fonti-app-2026-12-03.md:14`, tabella `:291-320` |
| Le divergenze di scheda sala sono 7: nome (Astra Gubbio, Corso, Clarici ×2), indirizzo (Frau, Pegasus, Ridotto) | referto `:276-285`; valori attuali in `scraper/scraper/config.py:165,175,185,206,216,245,302` |
| Dopo il referto il codice non è cambiato: solo documenti | `git log --oneline 208a5f1..HEAD` → 5 commit `docs`; `git diff --stat` solo `docs/` |
| L'albero è sporco su 4 JSON di output, non prodotti da questo ciclo | `git status --short` → `M scraper/output/{cinemas,films,movies,showings}.json` |
| Il telefono esiste nel modello e nell'API ma non è mai popolato né mostrato | `backend/app/models/cinema.py:34`, `backend/app/schemas/cinema.py:21`, `backend/app/seed_from_json.py:98`; 0 occorrenze in `scraper/output/cinemas.json`; nessun riferimento al campo `phone` in `app/src` |
| Esperia delega al parser microdata condiviso: il 21:00 finisce sulla scheda sbagliata | `scraper/scraper/connectors/cinema_esperia.py:48-86` |
| CineGatti legge la sala in microdata e scarica la pagina film quando la trama è debole | `scraper/scraper/connectors/cinegatti.py:59-96`, `scraper/scraper/connectors/base.py:62-90` |
| Il titolo Melies è troncato nel markup della sala (`meta` malformato, `span` con ellissi); la pagina film linkata è la fonte della forma piena | `scraper/tests/fixtures/cinegatti_melies.html:801,815`; `scraper/output/films.json:764-765` |
| UCI toglie «C.A.» dal titolo mostrato e scarta i film con `not_today` | `scraper/scraper/connectors/uci.py:179,209`; `scraper/scraper/normalizer.py:75-85` |
| Oggi il titolo è unico per film: `Film.title`, e il riuso via `wikidata_id` non lo aggiorna | `scraper/scraper/models.py:43`; `backend/app/repositories/film_repo.py:298-301` |
| L'app mostra `film.title` in griglia e in testa al dettaglio; il filtro per cinema esiste già | `app/src/screens/FilmsTab.js:130-132`; `app/src/screens/MovieDetailScreen.js:178` |
| Il poster 57 è dello stesso film: regia e cast coincidono, cambia solo la lingua del titolo stampato | verifica manuale dell'utente, `2026-12-03`; dubbio iniziale nel referto `:231` |
| Gate del repo: lint, test scraper/backend/deploy, export web, console ASCII | `AGENTS.md` §Definition of done; `Makefile` |

## Decisioni chiuse

1. **Perimetro.** Domanda: cosa entra nel ciclo? Risposta: tabella finding (4 P0 + 9 P1 + 134 P2),
   7 divergenze di scheda sala e poster 57. Conseguenza: le divergenze di metadati del referto
   (durate, regia, anno: schede editoriali diverse) e le voci di `problemi-aperti.md` estranee al
   referto restano fuori.
2. **Poster 57.** Domanda: si corregge? Risposta: no, è un falso positivo. Conseguenza: il poster
   resta quello di CineGatti, nessuna voce in `problemi-aperti.md`, nessun criterio dedicato.
3. **Scheda sala.** Domanda: fin dove si allinea? Risposta: nome, indirizzo, coordinate e
   `maps_place_url` alla pagina ufficiale, ognuno con prova. Conseguenza: 7 voci di
   `CINEMA_LOCATIONS` cambiano; il telefono resta fuori (decisione 1), perché valorizzarlo è una
   feature nuova e non una delle 7 divergenze.
4. **Titolo per sala.** Domanda: titolo unico o titolo per sala? Risposta: per sala. Lo spettacolo
   porta la forma pubblicata dalla sala in un campo dedicato (es. `display_title`); la scheda film
   resta canonica. Conseguenza: contratto `showings.json` + colonna `Showing` + schema API + seed;
   la chiave di dedup (`title_normalized`, `year`) non cambia; la ricerca accetta anche le forme per
   sala.
5. **Dove si vede il titolo per sala.** Domanda: nella UI o solo nell'API? Risposta: nella UI, con
   il filtro cinema attivo (griglia Home) e dentro ogni gruppo cinema del dettaglio film; titolo
   canonico con «tutti i cinema» e nella testa del dettaglio. Conseguenza: `FilmsTab` e
   `MovieDetailScreen` leggono il titolo dello spettacolo quando il contesto è una sala.
6. **UCI / Detective Conan.** Domanda: e se è latenza e non bug? Risposta: se la run live lo
   riproduce, si corregge il connettore; se il film è comparso dopo lo scrape, si sposta più tardi
   l'unica run giornaliera e si accetta che un'aggiunta pomeridiana compaia il giorno dopo.
   Conseguenza: nessuna seconda run giornaliera, la promessa «una run al giorno» resta.
7. **Verifica di accettazione.** Domanda: mirata o 360? Risposta: 360 completa come il referto
   (26×8, due run A/B, matrice UI 26×7). Conseguenza: seconda visita completa ai siti nello stesso
   giorno, dopo il deploy.
8. **Artefatto della verifica.** Domanda: dove finisce l'esito? Risposta: un referto nuovo e datato,
   stessa struttura del 2026-12-03, che cita il precedente; il referto del 2026-12-03 resta intatto.
   Conseguenza: si legge da solo lo stato finale, senza riscrivere una fotografia pubblicata.
9. **Delta nuovi dalla run live o dalla verifica.** Domanda: entrano nel ciclo? Risposta: no, voce
   in `problemi-aperti.md` con prova. Conseguenza: il perimetro resta quello del referto.
10. **Produzione.** Domanda: come si prova il fix sui dati reali? Risposta: una run live autorizzata
    a fine ciclo (scrape 26 sale, seed, deploy su Fly) e le fixture raccolte in quella run.
    Conseguenza: i P0/P1 sono verificabili; l'eccezione alla run delle 03:00 è dichiarata.
11. **Contratto e DB.** Domanda: come si aggiorna il database? Risposta: ricreato dal seed, senza
    Alembic. Conseguenza: `showings.json`, seed, `validate_output.py` e documenti cambiano nello
    stesso commit.

Le decisioni 1-30 del brief diagnostico restano valide, tranne la 26 («zero fix»), che questo ciclo
sostituisce.

### Aggiornamenti del 2026-12-03 (lock del piano)

- **Decisione 6 estesa a tutte le fonti.** Melies 10/12 (P0) e Conan (P1) hanno lo stesso segno: il
  sito pubblica dopo la run delle 03:00. Se la run live lo conferma, la cura è spostare l'unica run
  giornaliera alle **09:00 Europe/Rome** (`deploy/fly_entrypoint.py`, timer systemd, documenti);
  nessuna seconda run. Il resto della decisione 6 resta valido.
- **Decisione 11 corretta.** «DB ricreato dal seed» vale in locale; in produzione il DB conserva lo
  storico e la colonna nuova arriva con un `ALTER TABLE` idempotente nel pattern
  `backend/app/maintenance/migrate_*.py`. Nessun Alembic, nessuna perdita di dati.
- **Decisione 4 precisata.** Il campo si chiama `display_title`; nel JSON è opzionale e valorizzato
  **solo se diverso** dal titolo canonico. Nel DB ci sono `display_title` e
  `display_title_normalized` (calcolata al seed con il `normalize_title` del backend) per la ricerca.
  Una riga `(film, cinema, data)` porta una sola forma: se ne confluiscono più d'una vince la più
  frequente, a pari merito la prima. Limite dichiarato nel referto: due forme dello stesso film nello
  stesso giorno e sala non sono rappresentabili entrambe.
- **Decisione 5 precisata.** La forma della sala si vede nella **griglia Home con il filtro cinema
  attivo** (card e ordinamento) e come **sottotitolo nel gruppo cinema** del dettaglio; l'eroe e la
  testa del dettaglio restano canonici; `SearchTab` non cambia.

## Vincoli

- Regole di `AGENTS.md`: layering backend, un connettore per cinema, `scrape()` non solleva, costanti
  in `config.py`, funzioni corte, italiano in commenti/commit/documenti.
- Fonti: una sola run di scrape autorizzata, 1 req/s per host, User-Agent del progetto, massimo 3
  tentativi, nessun loop; la verifica 360 fa le sue due passate di lettura come da metodo originale,
  senza nuovi scrape.
- Contratto: se cambia la forma dei JSON, cambiano nello stesso commit seed, `validate_output.py` e
  `docs/backend/schema-mapping.md`.
- Nessuna dipendenza nuova, nessun Alembic, nessun `make scrape` fuori dall'eccezione concordata.
- Nessun segreto, `.env`, `.db` o cache nel commit; `git add` esplicito, niente `-A`, niente push
  forzato. CI verde prima del push.
- Documenti aggiornati nello stesso commit: `backend/schema-mapping.md`, `backend/api.md`,
  `app/overview.md`, `problemi-aperti.md` (voci risolte cancellate), `stato-e-diario.md`, questo brief.

## Criteri di successo

1. Nessuno dei **147 finding** del referto ricompare nella verifica 360 post-fix; il poster 57 non è
   conteggiato.
2. Le **7 divergenze di scheda sala** sono chiuse: nome, indirizzo, coordinate e Maps coincidono con
   la pagina ufficiale, con prova per ogni valore.
3. Il referto post-fix esiste, è datato, ha le matrici **26×8** e **26×7** complete e la sezione
   finding vuota rispetto alla lista del 2026-12-03; ogni delta nuovo sta in `problemi-aperti.md`.
4. L'API espone il titolo per sala: `curl` su uno spettacolo del The Space e uno di UCI mostra la
   forma della sala; il seed popola il campo; la dedup resta invariata.
5. Dopo il deploy, la web app di produzione mostra la forma della sala con il filtro cinema attivo e
   il titolo canonico senza filtro (prova Playwright o manuale con screenshot).
6. Melies mostra i 4 orari del 10/12; Esperia mostra HOME alle 21:00 del 3-4/12; Conan compare oppure
   è documentato come latenza secondo la decisione 6.
7. Tutti i gate sono verdi: `make lint`, `make test`, `make test-scraper`, `make deploy-test`,
   `make check-app-web`, `make check-console`.
8. Test nuovi che descrivono il comportamento (Melies, Esperia, UCI se riproducibile, titolo per
   sala, config sale); nessun test rimosso o indebolito.
9. La run live è documentata (data, esito, conteggi); il commit non contiene segreti, DB o materiale
   di audit; `main = origin/main`.

## Esclusioni

- Divergenze di metadati del referto (durata, regia, anno, titolo originale): schede editoriali
  diverse, informative, non c'è una verità unica verificabile.
- Voci di `problemi-aperti.md` estranee al referto: The Space 403, React Navigation, postmodernissimo,
  arricchimento Wikidata, numeri romani, San Giustino, Ed Lewis.
- Telefono delle sale: il campo esiste nel modello/API ma non è mai stato popolato né mostrato;
  valorizzarlo è una feature nuova, non una delle 7 divergenze del referto.
- Delta nuovi non presenti nel referto del 2026-12-03 (vanno in `problemi-aperti.md`).
- App nativa su device/emulatore; link di acquisto, trailer e contenuti promozionali.
- Aggiornamento dipendenze, refactor non richiesti, modifiche alla CI, Alembic.

# Piano — P0/P1 del review distribuzione web

> Verificato su `main` (`bd46048`) il `2026-12-10`. Classe M, stile full.
> Origine: `docs/reviews/v1-web-distribuzione-2026-12-10.md`. Si applicano **solo** il P0 (deploy
> fermo al `2026-12-05`) e il P1 (titolo sovrascritto da «FilmsHome»); i dieci P2 restano fuori,
> come richiesto.

## Brief

**Obiettivo**: la produzione serve l'immagine che contiene il ciclo web (meta SEO, `robots.txt`,
`sitemap.xml`, manifest, service worker) e il browser non sostituisce più il titolo della pagina
con il nome della rotta.

**Vincoli**:

- il deploy parte da albero pulito e gate verde, una volta sola, dall'immagine del commit che
  contiene anche il fix del titolo;
- se Fly non è autenticato il ciclo si ferma e riporta il blocco: nessun deploy simulato
  (fatto verificato: `fly auth whoami` = `cestelli06@gmail.com`);
- `.env*`, `data/**` e il materiale d'esame non si toccano; niente push sul branch di default;
- nessuna modifica alle schermate: il titolo iniettato dal server non si ricalcola.

**Decisioni chiuse** (domanda → risposta):

- *Quando deployare?* → prima il fix del titolo con il suo test, poi **un solo** deploy che porta
  in produzione entrambe le correzioni, verificato dal vivo (curl + browser).
- *Cosa fa il titolo navigando dentro l'app?* → resta quello iniettato dal server: l'override si
  disattiva. Nessun titolo dinamico per schermata in questo ciclo.

**Criteri di successo**:

- dopo il load di `/`, `/film/2` e `/cinema/postmodernissimo` `document.title` non è «FilmsHome»;
- in produzione `/` contiene `og:title` e JSON-LD, `/robots.txt` è `text/plain`,
  `/sitemap.xml` è `application/xml`, `/manifest.json` è `application/manifest+json`,
  `/sw.js` è `text/javascript` e il service worker si registra;
- `docs/stato-e-diario.md` e `docs/deploy.md` citano `2026-12-10` e l'id immagine letto da
  `fly releases`, non inventato.

**Esclusioni**: i P2 del review (`lang`, `/index.html`, `og:type`, analisi, Caddyfile,
plan-brief, test di sitemap/analytics/sw), il dominio personalizzato, il push. L'unico P2 del
review toccato è quello delle intestazioni di verifica, aggiornate a `6b5d029` come effetto del
passo 6: il deploy si registra sotto il commit che lo ha prodotto.

## How to resume

1. `git status --porcelain`, poi `grep -n '| Stato: TODO' docs/briefs/fix-web-p0p1-20261210/plan.md`:
   si parte dal primo TODO la cui condizione è vera.
2. Blocco 0 = commit di questo piano. Nessun figlio writer: il ciclo è seriale (gate → deploy →
   documenti), la review finale è a contesto fresco.
3. Gate, in quest'ordine: `make lint`, `make test`, `cd app && npm test -- --ci`,
   `npx expo export --platform web`, `npx playwright test`, `npx expo-doctor@latest`,
   `make test-scraper`. `docker` serve per i target `make`.
4. Il test del titolo non usa il backend: serve un `<title>` marcatore via `page.route` sull'HTML,
   poi si attende il mount (lo splash dura ~2,2 s) e si asserisce `document.title`.
5. I deep link usano la fixture già provata da `smoke.spec.js`: `/film/2` e
   `/cinema/postmodernissimo`. L'API default è `localhost:8000`, quindi senza mock la fetch
   fallisce in fretta e non tocca la produzione.
6. Deploy: `fly deploy --ha=false` (`fly.toml` → `deploy/fly.Dockerfile`). L'id immagine si legge
   da `fly releases --json`; non si inventa.
7. Verifica live: curl con status e content-type, poi un Playwright one-off su
   `https://cineposto.fly.dev`.
8. Un fallimento per ambiente (Docker spento, Fly irraggiungibile) non è un difetto di codice: si
   riporta, non si aggira.

## Passi

- 0. Committare il piano | files: `docs/briefs/fix-web-p0p1-20261210/plan.md` | done: `git show --stat HEAD` elenca il piano e nessun altro file | Stato: DONE
- 1. Disattivare l'override del titolo in `NavigationContainer` | files: `app/App.js` | done: `documentTitle={{ enabled: false }}` presente; l'app non scrive `document.title` in nessun altro punto | Stato: DONE
- 2. Test e2e: il titolo servito sopravvive al mount | files: `app/e2e/title.spec.js` (nuovo) | done: per `/`, `/film/2` e `/cinema/postmodernissimo` il test serve un `<title>` marcatore, attende il mount e asserisce `document.title` = marcatore; riattivando l'override il test diventa rosso | Stato: DONE
- 3. Gate completo | files: — | done: i sette comandi del gate exit 0; `git status --porcelain` pulito | Stato: DONE
- 4. Deploy dell'immagine corrente su Fly | files: — | done: `fly deploy --ha=false` exit 0; `fly status` mostra la macchina sana; l'id `deployment-…` è letto da `fly releases --json` | Stato: DONE
- 5. Verifica live di meta, file e titolo | files: — | done: `/` ha `og:title` e JSON-LD; `/robots.txt` `text/plain`; `/sitemap.xml` `application/xml`; `/manifest.json` `application/manifest+json`; `/sw.js` `text/javascript` con `no-cache`; Playwright live: titolo non «FilmsHome» su `/` e `/film/44`, service worker registrato | Stato: DONE
- 6. Documenti allineati al deploy | files: `docs/briefs/v1-web-distribuzione/plan.md`, `docs/stato-e-diario.md`, `docs/deploy.md` | done: il piano del ciclo web ha il passo di deploy con l'id immagine; la riga Deploy del diario cita `2026-12-10` e l'immagine; `deploy.md` ha la nuova voce in testa alla catena; riga di diario della sessione; le tre intestazioni di verifica citano `6b5d029` | Stato: DONE
- 7. Review a contesto fresco e chiusura | files: — | done: `reviewer` e `reviewer-contract` senza P0/P1 aperti; `git status` pulito | Stato: DONE

## Lanes

Un solo scrittore (il padre): i passi sono dipendenti in ordine (gate → deploy → documenti) e il
deploy è un'operazione seriale. Nessun figlio writer.

- `lane-app` — passi 1, 2. File: `app/App.js`, `app/e2e/title.spec.js` (nuovo).
- `lane-deploy` — passi 4, 5. Nessun file: build Fly, curl e browser sul sito live.
- `lane-docs` — passo 6, dopo il deploy. File: `docs/briefs/v1-web-distribuzione/plan.md`,
  `docs/stato-e-diario.md`, `docs/deploy.md`.
- `shared` — nessuno.

Chiusura: `reviewer` (correttezza e sicurezza) e `reviewer-contract` (coerenza col brief) in
parallelo dopo il passo 6, nessun file scritto.

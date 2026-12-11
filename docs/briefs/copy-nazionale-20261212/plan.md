# Piano — Copy pubblico nazionale (P2)

> Verificato su `main` (`1ec3226`) il `2026-12-12`. Classe S, stile full.
> Origine: P2 «Il copy pubblico dice ancora "Umbria"» in `docs/problemi-aperti.md` §P2 del referto
> qualità e lancio. Nessun altro P2 entra in questo ciclo.

## Brief

**Obiettivo**: il copy che l'utente legge (meta SEO, manifest, immagine social, vetrina README)
dichiara il perimetro nazionale. La copertura di oggi parte dall'Umbria, ma il prodotto non è
«i cinema dell'Umbria».

**Vincoli**:

- TDD: prima i test che vietano «Umbria» e pretendono «Italia» nei punti toccati, visti rossi,
  poi il fix;
- «Umbria» resta dove è storia vera (`README.md:70`, `README.md:90`) e dove è dato
  (`backend/app/models/cinema.py:35`, `backend/app/seed_from_json.py:97`) e negli esempi API
  (regione reale di una sala);
- fuori scope: il testo legale «termini» (`app/src/constants/legal.js`, `docs/legal/termini.md`),
  che è un P2 separato con bump di versione e test di allineamento;
- `AGENTS.md:8` è regole di progetto: si tocca **solo** su conferma esplicita dell'utente; senza
  conferma resta com'è e il diario lo dichiara;
- nessun deploy in produzione in questo ciclo: si fa dopo, su richiesta esplicita;
- niente nuove dipendenze per rigenerare l'immagine.

**Decisioni chiuse** (testo, da usare alla lettera salvo adattamento minimo al contesto):

- description di default: «La programmazione dei cinema in Italia: film di oggi, orari, sale in
  mappa, aggiornata ogni giorno.»
- titolo della home: `CinePosto - La programmazione dei cinema in Italia`
- scheda film: `<titolo> (<anno>) - orari e cinema in Italia | CinePosto`
- manifest: «La programmazione dei cinema in Italia: orari, film e sale aggiornati ogni giorno.»
- `og.svg`: titolo e riga grande «La programmazione dei cinema in Italia»
- `README.md:3`: «La programmazione dei cinema italiani in un posto solo.»

**Criteri di successo**:

- `rg -n "Umbria" backend/app/services/seo_service.py deploy/web` non trova più nulla;
- i test nuovi diventano rossi se si rimette «Umbria» o si toglie «Italia» in quei punti;
- `og.png` e `og.svg` dicono la stessa cosa;
- la voce P2 sparisce da `docs/problemi-aperti.md`;
- gate verde e `git status --porcelain` pulito.

## How to resume

1. `git status --porcelain`, poi `grep -n '| Stato: TODO' docs/briefs/copy-nazionale-20261212/plan.md`:
   si parte dal primo TODO.
2. Gate, in quest'ordine: `make lint`, `make test`, `make deploy-test`. Docker deve essere acceso.
3. Il passo 1 chiude anche il push rimasto indietro: la board è committata in `1ec3226` ma
   `origin/main` è a `b4e022a`. Il push è doc-only e deve lasciare la CI verde.
4. `og.png` si rigenera **senza dipendenze nuove**: Playwright è già in `app/`; si apre `og.svg`
   in Chromium a 1200×630 e si salva lo screenshot. Se non funziona, il ciclo si ferma e lo
   dichiara: `og.svg` e `og.png` non restano disallineati.
5. Un fallimento per ambiente (Docker spento) si riporta, non si aggira.
6. Review finale a contesto fresco con `/review docs/briefs/copy-nazionale-20261212/plan.md`.

## Passi

- 0. Committare il piano | files: `docs/briefs/copy-nazionale-20261212/plan.md` | done: `git show --stat HEAD` elenca il piano e nessun altro file | Stato: DONE
- 1. Riga di diario dell'allineamento board e push | files: `docs/stato-e-diario.md` | done: riga `2026-12-11` in coda che cita `1ec3226`; push su `origin`; CI verde | Stato: DONE
- 2. Test rossi del copy nazionale | files: `backend/tests/test_seo_service.py`, `deploy/tests/test_web_assets.py` | done: asseriscono «Italia» e vietano «Umbria» nei quattro punti di `seo_service.py`; `manifest.json` e `og.svg` senza «Umbria»; rossi sul codice attuale, verdi dopo il passo 3 | Stato: DONE (4 backend + 2 deploy rossi sul codice attuale; verdi col passo 3)
- 3. Copy nazionale | files: `backend/app/services/seo_service.py` (`:29`, `:125`, `:152`, `:178`), `deploy/web/manifest.json` (`:4`), `deploy/web/og.svg` (`:11`, `:25`), `README.md:3` | done: `rg -n "Umbria" backend/app/services/seo_service.py deploy/web` vuoto; test del passo 2 verdi; `AGENTS.md` invariato salvo conferma | Stato: TODO
- 4. Rigenerare l'immagine social | files: `deploy/web/og.png` | done: 1200×630, stesso testo di `og.svg`; `make deploy-test` verde | Stato: TODO
- 5. Chiudere il P2 e diario | files: `docs/problemi-aperti.md`, `docs/stato-e-diario.md` | done: voce P2 cancellata (non barrata); riga di diario della sessione con gate e commit | Stato: TODO
- 6. Gate e commit | files: — | done: `make lint`, `make test`, `make deploy-test` exit 0; `git status --porcelain` pulito; commit atomici (`test:`, `fix(backend):`, `fix(deploy):`, `docs:`) | Stato: TODO
- 7. Review a contesto fresco | files: — | done: `/review docs/briefs/copy-nazionale-20261212/plan.md` senza P0/P1 aperti; referto in `docs/reviews/` committato | Stato: TODO

## Lanes

Un solo scrittore (il padre): i passi sono dipendenti e piccoli (test → fix → immagine → documenti),
la review è a contesto fresco.

- `lane-copy` — passi 2, 3, 4. File: `backend/tests/test_seo_service.py`,
  `deploy/tests/test_web_assets.py`, `backend/app/services/seo_service.py`,
  `deploy/web/manifest.json`, `deploy/web/og.svg`, `deploy/web/og.png`, `README.md`.
- `lane-docs` — passi 1, 5. File: `docs/stato-e-diario.md`, `docs/problemi-aperti.md`.
- `shared` — nessuno.

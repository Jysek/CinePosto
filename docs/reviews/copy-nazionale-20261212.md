# Review — Copy nazionale (2026-12-12)

**Verdetto**: PASS
**Oggetto**: diff `1ec3226...dad786e`, 12 file — copy nazionale in `seo_service.py`, manifest, `og.svg`/`og.png`, `README.md`; test backend e deploy; P1 glyph dei cluster in `mapHtml.js`; piani e diario del ciclo.
**Gate**: verde — `make lint` exit 0, `make test` **296** backend, `make deploy-test` **16**, `rg -n "Umbria" backend/app/services/seo_service.py deploy/web` vuoto; app Jest **259** (37 suite, in serie per i timeout del runner Windows), Playwright **66 passati + 2 skip**, `expo-doctor` **20/20**; CI `48899433393` e Publish images `48899432161` verdi.
**Base**: `1ec3226`; due angoli a contesto fresco: correttezza/sicurezza (`reviewer`) e coerenza col contratto (`reviewer-contract`).

## Finding

- P2 | `README.md:23,43` | i conteggi della vetrina sono 1.300/293/258/14, mentre il gate misura 1.306/296/259/16 | fix: aggiornare le due righe in una passata unica sui conteggi | done: README riporta i numeri misurati. **Disposizione**: registrato in `docs/problemi-aperti.md` (P2 conteggi), fuori dal perimetro del piano copy.
- P2 | `AGENTS.md:30,32,33,52,53,184` | stessi conteggi stanti (293 backend, 258 app, 14 deploy) | fix: aggiornare solo su conferma esplicita dell'utente, come impone il piano | done: righe allineate alla conferma, oppure voce P2 tracciata. **Disposizione**: registrato in `docs/problemi-aperti.md`; il file resta invariato in questo ciclo.
- P2 | `docs/stato-e-diario.md:1060` | la voce del ciclo documentava il rosso→verde del solo P1 `mapHtml`, non dei 5 test copy nuovi | fix: aggiungere l'evidenza della fase rossa | done: il diario cita i 4 backend + 2 deploy rossi prima dei fix. **Disposizione**: chiuso nella voce di review in coda al diario.

## Verifiche positive

- Le decisioni chiuse del piano sono applicate alla lettera in `backend/app/services/seo_service.py:29,125,152,178`, `deploy/web/manifest.json:4`, `deploy/web/og.svg:11,20,25` e `README.md:3`.
- «Umbria» resta dove è storia o dato: `README.md:70`, `README.md:90`, `backend/app/models/cinema.py:35`, `backend/app/seed_from_json.py:97`; `app/src/constants/legal.js` e `docs/legal/termini.md` intatti (P2 legale separato).
- I test nuovi sono rossi sul codice attuale e verdi dopo i fix; il test del P1 isola il layer `cinema-cluster-count` e non indebolisce le asserzioni esistenti.
- `og.png` è 1200×630 e riporta lo stesso testo di `og.svg` (titolo, tagline, riga grande); rigenerato con il Chromium di Playwright, nessuna dipendenza nuova.
- Il P1 glyph (`app/src/components/mapHtml.js`) è una deviazione dichiarata dal perimetro del piano, imposta dalla regola di blocco di `AGENTS.md` e chiusa con test di regressione e gate verde.
- Il piano è coerente: passi 0-6 `DONE`, passo 7 `DONE` con questo referto; la voce P2 del copy è cancellata da `docs/problemi-aperti.md` senza voci barrate.

Applica: /ship applica i P0/P1 di docs/reviews/copy-nazionale-20261212.md

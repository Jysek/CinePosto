# Review — Copy nazionale, seconda passata (2026-12-12)

**Verdetto**: PASS
**Oggetto**: modalità a path — i 13 file nominati da `docs/briefs/copy-nazionale-20261212/plan.md` (copy SEO, manifest, `og.svg`/`og.png`, `README.md`, test backend/deploy, P1 glyph in `mapHtml.js`, piani e diario); `origin/main...HEAD` è vuoto perché HEAD è già sul remoto, quindi il diff `1ec3226...HEAD` è solo supporto.
**Gate**: verde — `make lint` 0; `make test` 296 passed; `make deploy-test` 16 passed; app Jest 259 passed / 37 suite; CI `48900166419` e Publish images `48900166500` verdi su `824fdf7`; `rg -n "Umbria" backend/app/services/seo_service.py deploy/web` nessun match.
**Base**: `1ec3226`; HEAD `824fdf7`; seconda review a contesto fresco dopo `docs/reviews/copy-nazionale-20261212.md`, che resta valido.

## Finding

- P2 | `app/src/screens/LocationTab.js:132` | senza scope il pannello Località titola «Cinema in Umbria» mentre l'elenco è il catalogo nazionale (30 sale, di cui 4 fuori regione): stessa classe del P2 chiuso dal ciclo, fuori dal perimetro dichiarato e non tracciato in `problemi-aperti.md`; i due test che la fissano (`LocationTab.test.js:125`, `smoke.spec.js:371`) coprono la regione scelta, non il fallback | fix: «Cinema in Italia» nel fallback, con test del caso senza scope | done: un test su `LocationTab` senza scope asserisce «Cinema in Italia» e non «Cinema in Umbria».
- P2 | `docs/problemi-aperti.md:3` | l'intestazione dichiara `1ffee4b` / `2026-12-11` ma il file cambia contenuto in questo ciclo (voce conteggi del `2026-12-12`, voce copy cancellata) | fix: aggiornare commit e data della verifica | done: l'intestazione cita HEAD e `2026-12-12`.

## Verifiche positive

- Le cinque decisioni chiuse sono applicate alla lettera: `seo_service.py:29,125,152,178` (description di default, home, description di ripiego e titolo scheda film), `manifest.json:4`, `og.svg:11,20,25`, `README.md:3`.
- «Umbria» resta solo dove è storia o dato: `README.md:70,90`, `cinema.py:35`, `seed_from_json.py:97`, esempi API; il testo legale è fuori scope e tracciato in `problemi-aperti.md:50-53`; `AGENTS.md:8` invariato come richiesto.
- I test nuovi asseriscono il testo esatto del contratto e la negazione di «Umbria»: rossi sul codice vecchio, verdi dopo; l'evidenza rosso→verde è nel diario.
- `og.png` verificato a video: titolo, tagline e riga grande dicono «Italia», 1200×630, coerente con `og.svg` (l'uguaglianza testuale del raster non è testabile senza dipendenze nuove, come da commento nell'SVG).
- Il P1 glyph è isolato al layer `cinema-cluster-count` e dichiarato come deviazione; nessun altro codice fuori perimetro.
- La voce P2 del copy è cancellata senza barrature; l'elenco commit del diario si ferma a `25044a2` perché `dad786e` scrive quella stessa riga e `824fdf7` arriva dopo: append-only, nessuna incoerenza.

## Coda del gate

```
make lint      -> exit 0 (ruff check + format: backend, scraper, deploy)
make test      -> 296 passed, 1 warning in 9.79s
make deploy-test -> 16 passed in 0.28s
app Jest       -> Test Suites: 37 passed; Tests: 259 passed
CI 48900166419 -> success (3m6s); Publish images 48900166500 -> success
rg "Umbria"    -> nessun match (exit 1)
```

Applica: /ship applica i P0/P1 di docs/reviews/copy-nazionale-20261212-2.md

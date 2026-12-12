# Piano - File della ship: cosa e' fatto e cosa resta

> Scritto il `2026-12-12` su `main` (`69de8b1`). Classe M, stile full.
> Origine: richiesta utente "aggiorna i file della ship per cosa abbiamo fatto e cosa resta da
> fare".

## Brief

**Obiettivo**: i tre documenti che raccontano la ship - `docs/release-v1.md` (board e cose da
fare), `docs/product.md` §10 (aperto dopo il lancio), `docs/stato-e-diario.md` (fotografia di oggi
e diario) - dicono cosa e' chiuso e cosa resta al `2026-12-12`, senza affermazioni non verificate.

**Ho capito questo**: "file della ship" sono i documenti di stato della release v1, non il codice
e non la vetrina `README.md`.

**Vincoli**:

- solo documenti: nessun file in `backend/`, `scraper/`, `app/`, `deploy/`; nessun deploy;
- `AGENTS.md:8` e `NOTICE` non si toccano (richiedono conferma esplicita);
- `docs/problemi-aperti.md` non cambia contenuto: le voci restano la fonte di "cosa e' rotto";
- fatti verificati su codice, CI e produzione, non stimati: email e titolare in
  `app/src/constants/legal.js:25-30`; conteggi `296/735/260/16` (1.307 totali); CI verde su
  `69de8b1`; produzione release v19 `deployment-01M9JTFVZTAAPP6GYR7N4XX46V` del `2026-12-11`
  (i fix del 12 non sono deployati); registro 849 sale, 30 coperte su 4 regioni, 792 `pending`;
- `README.md` resta fuori: la vetrina e' un altro perimetro; se il soft launch va raccontato li',
  e' un `-> piano dopo`.

**Decisioni chiuse**:

- D1 - Quali file: `docs/release-v1.md`, `docs/product.md`, `docs/stato-e-diario.md` (piu' questo
  piano e il referto di review).
- D2 - U1 e U2 sono chiusi (email e titolare sono nella privacy 1.2): spariscono da "cosa devi
  fare tu" e da product §10, con una riga che dice dove sono.
- D3 - U3 resta `RIMANDATO` per scelta; non e' piu' "prima del lancio".
- D4 - La produzione e' ferma all'immagine del `2026-12-11`; i fix del 12 dicembre sono su `main`
  con CI verde ma non deployati. Si dichiara, non si deploya.
- D5 - "Cosa resta": copertura visibile da 30 a ~300-400 sale (condizione 2 della release, blocco
  del soft launch), poi `v1-ricavi` (U4), `v1-store` (U5 + 150 euro), misura U3, dominio (P12); i
  P2 restano in `problemi-aperti.md`.
- D6 - Il criterio 2 si legge sulla copertura attiva (30 su 4 regioni), non sulle 849 sale
  verificate del registro: le 792 `pending` non sono sale coperte. La board mostra entrambi i
  numeri.
- D7 - Le fix accettate dalla review sono pre-autorizzate: P0/P1 subito, P2 solo se toccano i file
  del ciclo (altrimenti `problemi-aperti.md` o rinvio). Nessuna nuova decisione di prodotto.

**Criteri di successo**:

- le tre intestazioni di verifica citano `69de8b1` / `2026-12-12`;
- U1/U2 non compaiono piu' come aperti; U3, U4, U5 e dominio si';
- conteggi dei test e copertura coincidono con `git`, CI e `scraper/data/cinemas_master.json`;
- `git diff --check` pulito, `git status --porcelain` pulito a fine ciclo;
- review a contesto fresco senza P0/P1;
- una riga di diario in coda.

**Esclusioni**: `README.md` (vetrina), `docs/problemi-aperti.md` (nessuna voce cambia),
`AGENTS.md`, `NOTICE`, deploy, codice.

## How to resume

1. `git status --porcelain`: se sporco, quello e' il passo in corso; leggilo prima di ripartire.
2. `Select-String -Path docs\briefs\ship-stato-20261212\plan.md -Pattern '\| Stato: TODO'`: parti
   dal primo TODO la cui condizione e' vera.
3. Fatti di riferimento: HEAD `69de8b1`; 296 backend + 735 scraper + 260 app + 16 deploy = 1.307;
   Playwright 68 (66+2); CI verde; produzione release v19
   `deployment-01M9JTFVZTAAPP6GYR7N4XX46V` (`2026-12-11`); registro 849 sale (30 coperte su 4
   regioni, 792 `pending`).
4. Solo documenti. Non lanciare `make scrape`, non deployare, non leggere `.env`.
5. Gate dei documenti: `git diff --check` e i controlli dei fatti; nessun test di codice (nessun
   package toccato). La CI non e' influenzata.
6. Commit atomici: piano; board e prodotto; stato e diario; referto.
7. Review: `reviewer` + `reviewer-contract` a contesto fresco; referto in
   `docs/reviews/ship-stato-20261212.md`.
8. Push su `origin/main` a chiusura, solo con albero pulito e gate verde; poi CI verde.
9. Se un fatto non torna col piano: stop, due righe a confronto, nessuna modifica.

## Passi

- 0. Committare il piano | files: `docs/briefs/ship-stato-20261212/plan.md` | done: `git show --stat HEAD` elenca solo il piano | Stato: DONE
- 1. Board della release | files: `docs/release-v1.md` | done: header `69de8b1`/`2026-12-12`; conteggi 296/735/260/16 e Playwright 68; sezione "Cosa resta" con copertura 30 su 4 regioni contro ~300-400, ricavi, store, U3, dominio, P2; U1/U2 chiusi con prova, U3 RIMANDATO, U4/U5 aperti; produzione v19 del `2026-12-11` e fix del 12 non deployati | Stato: DONE
- 2. Contratto di prodotto | files: `docs/product.md` | done: header a `69de8b1`/`2026-12-12`; §10 "Aperto dopo il lancio" senza U1/U2 (chiusi, con `legal.js:25-30`), con U3/U4/U5 e dominio | Stato: DONE
- 3. Stato e diario | files: `docs/stato-e-diario.md` | done: header e "Stato attuale" a `69de8b1`/`2026-12-12` (v1 chiusa, soft launch 30 sale, fix del 12 su main, produzione v19, prossimo passo copertura); riga di diario in coda | Stato: DONE
- 4. Gate dei documenti | files: - | done: `git diff --check` exit 0; fatti citati verificati (`legal.js`, conteggi, CI, immagine Fly, `cinemas_master.json`); `git status --porcelain` pulito dopo i commit | Stato: DONE
- 5. Review a contesto fresco | files: `docs/reviews/ship-stato-20261212.md` | done: due verdetti (correttezza e contratto), nessun P0/P1; referto committato | Stato: TODO
- 6. Fix dei finding accettati | files: quelli del referto | done: P0/P1 chiusi con prova; P2 accettati chiusi o tracciati; gate del passo 4 rifatto | Stato: TODO
- 7. Push e CI | files: - | done: `git push origin main`; CI verde sul nuovo HEAD; `git status --porcelain` pulito | Stato: TODO

## Lanes

Un solo scrittore (il padre): i file sono tre documenti piccoli e dipendenti (board, prodotto,
stato). La review e' a contesto fresco e in sola lettura.

- `lane-docs` - passi 1, 2, 3. File: `docs/release-v1.md`, `docs/product.md`,
  `docs/stato-e-diario.md`.
- `lane-review` - passo 5. File: `docs/reviews/ship-stato-20261212.md`.
- `shared` - nessuno.

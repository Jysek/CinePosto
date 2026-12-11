# Referto - Qualita' e lancio, seconda revisione (2026-12-11)

> Verificato su main (`dd62fdc`) il `2026-12-11`, poi aggiornato ai commit `da5177c` e
> `a9d24a0` che chiudono i P2 di questa revisione. La verifica e' stata fatta in sola
> lettura, senza modifiche al repo: i gate non erano eseguibili nella sessione del
> revisore e sono stati rilanciati dal padre sul codice finale (tabella `## Gate`).

## Verdetto

**PASS** - nessun P0 e nessun P1. I cinque P1 della prima revisione sono chiusi con codice e
test di regressione; i conteggi tornano con l'output dei comandi, non con una ricostruzione
statica; il deploy resta dichiarato come azione aperta.

## Esiti per P1

| P1 | Esito | Prova |
|---|---|---|
| 1. LCP / Q3 | CHIUSO, criterio rinegoziato per iscritto | Stessi numeri in `plan-brief.md:22,56`, `product.md:110-115,162`, `docs/app/design.md:175-178`, `release-v1.md:20-23`: 2,600 s Playwright CDP 4G+CPU 4x, 3,043 s Lighthouse mobile simulato come diagnostica non gate, 0,40 s di primo paint, 2,736 s di pavimento. `plan.md:45-53,74` dice "non raggiunto / criterio cambiato". `release-v1.md` dichiara esplicitamente che il criterio precedente di 2,5 s non e' stato raggiunto. |
| 2. Legale raggiungibile | CHIUSO | Footer in Home (`FilmsTab.js:420-423`), Cerca (`SearchTab.js:152-157`, tutti i rami) e Localita' (`LocationTab.js:358-361`); rotta `Legal` nei tre stack (`App.js:124,134,145`). E2e `smoke.spec.js:724,740,756` aprono privacy, termini e note da ogni tab; unit test in `SearchTab.test.js:65-72`, `LocationTab.test.js:156-165`, `MovieDetailScreen.test.js:246-263`. |
| 3. Lingua della pagina | CHIUSO | `seo_service.py:343-394` normalizza il tag, idempotente; la fixture del test ora imita l'export reale con `lang="en"` (`test_seo_injection.py:24-37`) e i test asseriscono `it` e l'assenza di `en` (`:127-143`). Lato app `app.json:17-20` (`web.lang`) e `App.js:213-226`; e2e `a11y.spec.js:211-219`. |
| 4. Target mappa | CHIUSO | `mapHtml.js:29` marker 44 px, `:45-49` cluster raggio 22 e punti raggio 22; test sul valore iniettato (`mapHtml.test.js:41-63`) e misura a runtime di ogni marker (`a11y.spec.js:172-208`, `smoke.spec.js:469-472`). Con 40 px falliscono. Il diametro dei cluster vive nel canvas: e' bloccato dal valore iniettato, non misurabile a runtime. |
| 5. URL Home | CHIUSO | `App.js:93-94` separa `FilmsHome` su path vuoto da `FilmsDate` su `oggi/:date`; `FilmsTab.js:97-102` legge la data solo dal deep link. Unit test esatto (`App.test.js:42-72`); e2e senza `undefined` (`smoke.spec.js:204-215`) e deep link datato invariato (`:573-584`). Dopo `a9d24a0` lo smoke pretende esattamente `/`. |

## P0

Nessuno.

## P1

Nessuno.

## P2

Chiusi in `da5177c` e `a9d24a0`:

- `release-v1.md` ometteva "non raggiunto" sul criterio LCP: aggiunto.
- `plan-brief.md` dichiarava la verifica su un commit precedente alla riscrittura di Q3:
  intestazione aggiornata.
- `AGENTS.md` §Debito noto elencava ancora file scoperti: riscritto, debito chiuso e
  regola "un file nuovo senza test e' sempre rosso" conservata.
- Lo smoke sulla radice accettava `/` oppure `/oggi/<data>`: ora pretende `/`, cosi' non
  confonde il fix scelto con l'alternativa scartata.

## Gate

Eseguiti dal padre sul codice finale (`a9d24a0`), non ricostruiti:

| Comando | Esito |
|---|---|
| `cd app; npx jest --ci --silent` | 258 test, 37 suite, exit 0 |
| `cd app; npx expo export --platform web` | exit 0, 5 bundle |
| `cd app; npx playwright test` | 66 passati, 2 skip, exit 0 |
| `cd app; npx expo-doctor` | 20/20 |
| `make check-console` | OK |
| `make test` | 293 test backend, exit 0 |
| `make test-scraper` | 728 test, exit 0 |
| `make deploy-test` | 13 test, exit 0 |
| `make lint` | exit 0 |

## Cosa resta aperto

1. **Push, CI e deploy**: i commit del ciclo sono locali; la produzione serve `6b5d029` del
   10 dicembre (`lang="en"`, 26 fonti). Serve push, CI verde sul commit, poi deploy.
2. **LCP**: 2,600 s e 3,043 s sopra il criterio precedente di 2,5 s; la decisione scritta li
   accetta. Un eventuale ritorno al criterio richiede il pre-render della prima schermata.
3. **Misura attiva (U3)**: `ANALYTICS_SRC` vuota; lancio senza misura per decisione esplicita
   del `2026-12-11`.
4. **Copertura visibile**: 30 sale `covered` e 26 fonti in produzione contro le 300-400
   promesse.
5. **Limite di questa revisione**: il revisore non aveva shell, quindi la prima stesura
   ricostruiva i conteggi staticamente; i gate qui sopra li ha rilanciati il padre. La misura
   LCP non e' stata ripetuta in questa revisione: vale il protocollo registrato in
   `docs/reviews/v1-qualita-lancio-2026-12-11.md`.

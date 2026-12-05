# Piano — loghi dei cinema nella mappa

> Verificato su `main` (`2884564`) il `2026-12-05`. Classe `M`, stile `full`.

> Contratto e decisioni: [plan-brief.md](plan-brief.md). Origine: richiesta utente del `2026-12-05`
> («portare i loghi delle sale nella mappa»; ciclo preparato da `/brief`).

## How to resume

1. **Entry point**: `/exec docs/briefs/loghi-cinema-mappa/plan.md single` — i passi sono a catena
   (gli asset servono al registro, il registro serve a e2e e docs): nessun guadagno dal multi-lane.
2. **Stato**: `grep "Stato: TODO" docs/briefs/loghi-cinema-mappa/plan.md`; si parte dal primo
   `TODO` la cui condizione è vera. `N/A` non è un blocco.
3. **Gate** (in quest'ordine): `make check-console`; `cd app; npm test -- --ci`;
   `cd app; npx expo export --platform web`; `cd app; npx playwright test`;
   `cd app; npx expo-doctor@latest`. Backend/scraper: `N/A`, nessun file Python toccato.
4. **Trappole**: shell PowerShell su Windows (niente `head`, niente `&&` tra comandi separati —
   lanciarne uno per riga); `npm test` scrive rumore su stderr ma esce 0; Playwright richiede
   l'export web **prima**; MapLibre può non partire (rete/WebGL) e lo smoke deve degradare ad
   annotazione, non fallire; non committare `scraper/output/films.json`, `movies.json`,
   `showings.json` (già modificati prima di questo ciclo), né script temporanei, né screenshot.
5. **Limiti**: i siti delle 18 sale sono stati verificati il `2026-12-05` (tutti `200`). Se oggi un
   asset non risponde si prova il candidato ufficiale successivo (apple-touch-icon → og:image →
   favicon grande); se non c'è, la sala resta a iniziali e la si motiva nella tabella. Mai
   hotlink a runtime, mai immagini social/Comune al posto del marchio.
6. **Primo passo**: il passo 1 (icone quadrate già pronte).

## Passi

- 0. Commit del piano con path espliciti | files: docs/briefs/loghi-cinema-mappa/plan.md | done: `git show --stat HEAD` elenca solo `plan.md` | Stato: DONE
- 1. Scaricare e normalizzare le 5 icone quadrate pronte (Astra Gubbio, Caporali, Cinegatti, Clarici, 16noni) a PNG 256×256, logo centrato su tela bianca, ≤80 KB, con script usa-e-getta in `%TEMP%` | files: app/assets/loghi/astra-gubbio.png, app/assets/loghi/caporali.png, app/assets/loghi/cinegatti.png, app/assets/loghi/clarici.png, app/assets/loghi/16noni.png | done: `python -c "from PIL import Image; import glob,os; fs=sorted(glob.glob('app/assets/loghi/*.png')); print(len(fs), all(Image.open(f).size==(256,256) and os.path.getsize(f)<=81920 for f in fs))"` stampa `5 True` | Stato: DONE
- 2. Scaricare e normalizzare gli 8 marchi wordmark/SVG (Esperia, Nido dell'Aquila, Sala Frau, Sala Pegasus, Astra San Giustino, MontoneIn, CineTuscia, Politeama Lucioli) con lo stesso metodo; i 2 SVG (Pegasus, Lucioli) si rasterizzano con il Chromium di Playwright | files: app/assets/loghi/esperia.png, app/assets/loghi/nido-dell-aquila.png, app/assets/loghi/sala-frau.png, app/assets/loghi/sala-pegasus.png, app/assets/loghi/astra-san-giustino.png, app/assets/loghi/montonein.png, app/assets/loghi/cinetuscia.png, app/assets/loghi/politeama-lucioli.png | done: il comando del passo 1 stampa `13 True` | Stato: DONE
- 3. Verifica di leggibilità a 36 px: pagina HTML temporanea con i 13 file, screenshot Playwright in `%TEMP%`, decisione TENUTO/SCARTATO per ogni logo | files: — (nessun file committato) | done: esiste `%TEMP%\loghi-36px.png` e il numero di PNG in `app/assets/loghi/` coincide con le righe TENUTO della bozza di tabella | Stato: DONE
- 4. Popolare `CINEMA_PRESENTATION` con le 16 nuove sale (voci `{ logo: X }`, senza `color`) e creare il test del registro | files: app/src/constants/cinemas.js, app/src/constants/__tests__/cinemas.test.js | done: `cd app; npm test -- --ci` verde e il nuovo test elenca 16 slug nuovi + 2 esclusi e verifica quadrato/≤80 KB di ogni file | Stato: DONE
- 5. Adattare i test dei componenti: `CinemaBadge.test.js` usa `cinema-monicelli` come sala senza logo; `mapHtml.test.js` aggiunge il caso `logoDataUri` non nullo che produce un `<img>` | files: app/src/components/__tests__/CinemaBadge.test.js, app/src/components/__tests__/mapHtml.test.js | done: `cd app; npm test -- --ci` verde e `grep -c "<img"` nel test mappa è ≥1 | Stato: DONE
- 6. Commit 1 (asset + registro + test unitari) | files: app/assets/loghi/, app/src/constants/cinemas.js, app/src/constants/__tests__/cinemas.test.js, app/src/components/__tests__/CinemaBadge.test.js, app/src/components/__tests__/mapHtml.test.js | done: `git show --stat HEAD` elenca 13 PNG + 4 file JS e nessun `scraper/output/*.json` | Stato: DONE
- 7. Aggiornare lo smoke E2E (Località: 26 righe, 26 marker; con MapLibre partito 24 `<img>` e 2 `.cinema-initials`, altrimenti annotazione) e la checklist di `check-app-web.sh` | files: app/e2e/smoke.spec.js, scripts/check-app-web.sh | done: `cd app; npx expo export --platform web` poi `npx playwright test` verde, con i conteggi nel test | Stato: DONE
- 8. Commit 2 (harness) | files: app/e2e/smoke.spec.js, scripts/check-app-web.sh | done: `git show --stat HEAD` elenca solo i due file | Stato: DONE
- 9. Documentare: elenco asset e tabella di provenienza (slug, file, URL sorgente, data, esito) in `docs/app/overview.md`; riga di diario in `docs/stato-e-diario.md`; intestazione di verifica aggiornata | files: docs/app/overview.md, docs/stato-e-diario.md | done: la tabella ha una riga per ognuno dei 16 slug e `grep "2026-12-05" docs/stato-e-diario.md` trova la riga di sessione | Stato: DONE
- 10. Commit 3 (docs) e gate finali | files: docs/app/overview.md, docs/stato-e-diario.md | done: commit creato; `make check-console`, `npx expo export --platform web` e `npx expo-doctor@latest` verdi | Stato: DONE

## Assunzioni

Nessuna: la frontiera del lock è stata chiusa con l'utente il `2026-12-05` («sì a tutte»).

## Criteri di giudizio

Per ogni sala con marchio candidato, esito scritto nella tabella di `docs/app/overview.md`:

- **TENUTO** — file in `app/assets/loghi/`, leggibile a 36 px, referenziato da `cinemas.js`.
- **SCARTATO** — file non committato o rimosso, con motivo (es. «a 36 px il wordmark è una
  striscia») e sala lasciata a iniziali.
- **ASSENTE** — `cinema-monicelli`, `cinema-don-bosco`: nessun marchio ufficiale, iniziali.

`CINEMA_PRESENTATION` mappa le 15 sale TENUTO (12 file); in totale 23 sale con logo
(8 storiche + 15 nuove) e 3 a iniziali. Nota di esecuzione (`2026-12-05`): la stima era
16 sale TENUTO e 24 con logo, ma il passo 3 ha scartato `cinema-teatro-astra-san-giustino`
(marchio solo bianco su trasparente, invisibile sulla tela bianca). L'esito 15/23/3 è
quello coperto dal criterio 1 del brief.

## Lanes

Il piano è a catena: **nessuna lane eseguibile in parallelo**. Le lane qui sotto sono i confini di
proprietà per una sessione `/exec` singola; servono solo a impedire che due scritture si pestino.

- **L1 — asset** (passi 1-3): `app/assets/loghi/`. Padrone unico della cartella.
- **L2 — app** (passi 4-6): `app/src/constants/cinemas.js`,
  `app/src/constants/__tests__/cinemas.test.js`,
  `app/src/components/__tests__/CinemaBadge.test.js`, `app/src/components/__tests__/mapHtml.test.js`.
- **L3 — harness** (passi 7-8): `app/e2e/smoke.spec.js`, `scripts/check-app-web.sh`. Scrittura in
  parallelo a L2, esecuzione dopo.
- **L4 — docs** (passi 9-10): `docs/app/overview.md`, `docs/stato-e-diario.md`.

`shared:` nessuno. Le tre immagini condivise da più slug (Cinegatti, Clarici, CineTuscia/MontoneIn/
16noni) sono file distinti, quindi nessun file è conteso.

## Prompt equivalente

```text
Lavora in CinePosto (Windows, PowerShell). Esegui docs/briefs/loghi-cinema-mappa/plan.md
partendo dal primo passo con "Stato: TODO" (`Select-String -Path docs/briefs/loghi-cinema-mappa/plan.md -Pattern 'Stato: TODO'`).

Regole:
- Un passo per volta; verifica il criterio "done" prima di passare al successivo.
- Prepara i PNG con uno script usa-e-getta in %TEMP%: NON committarlo, non aggiungere dipendenze
  all'app, non toccare i 8 loghi esistenti.
- Scarica solo dagli URL ufficiali già verificati (elenco website in scraper/output/cinemas.json).
  Niente hotlink, niente loop di GET, niente loghi social o del Comune.
- Non eseguire scraping live; non committare scraper/output/films.json, movies.json, showings.json,
  .env*, .db, node_modules, dist, screenshot o file temporanei.
- Tre commit atomici (passi 6, 8, 10), path espliciti con git add, nessun push, nessun --force.
- Gate: make check-console; cd app; npm test -- --ci; cd app; npx expo export --platform web;
  cd app; npx playwright test; cd app; npx expo-doctor@latest. Backend/scraper N/A.
- Se un asset non risponde, prova il candidato ufficiale successivo; altrimenti sala a iniziali
  con motivazione nella tabella. Aggiorna docs/app/overview.md e docs/stato-e-diario.md.
```

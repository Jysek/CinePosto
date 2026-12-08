# Piano - Fondamenta legali, prodotto e identità

> Verificato su main (`d82b111`) il `2026-12-08`. Classe M, stile full.
> Contratto e decisioni: [plan-brief.md](plan-brief.md). Origine: richiesta utente del `2026-12-08`.
> Fase di correzione (referto `docs/reviews/v1-legal-prodotto-2026-12-08.md`, classe L): verificata
> su `main` (`fc0c4e0`) il `2026-12-08`. I passi 12-19 chiudono 1 P0 e 5 P1; i P2 si tracciano soltanto.

## How to resume

1. **Entry point**: `/exec docs/briefs/v1-legal-prodotto/plan.md auto`. Le lane 1 e 2 sono
   disgiunte e possono girare in parallelo; il passo 4 dipende dall'utente, non dal codice.
   La fase di correzione del referto parte dal passo 12 e ha la sua sezione in fondo.
2. **Stato**: `grep '| Stato: TODO' docs/briefs/v1-legal-prodotto/plan.md`. Si parte dal primo
   `TODO` la cui condizione è vera. `N/A` non è un blocco.
3. **Gate** (solo il job `app` è coinvolto; il Python di questo ciclo non si tocca):
   `cd app; npm test` → `npx expo export --platform web` → `npx playwright test` →
   `npx expo-doctor`. `make lint`, `make test`, `make test-scraper` sono `N/A` per questo ciclo.
4. **Trappole**: la prima volta su una macchina nuova serve `npm ci` e
   `npx playwright install --with-deps chromium`. L'export web su Windows impiega 1-2 minuti e
   scrive in `app/dist`: non committarlo.
5. **Limiti**: nessuna fonte esterna. Se l'utente non ha ancora dato l'email di contatto, il
   passo 4 resta `TODO` e il ciclo si ferma lì consapevolmente; tutto il resto può essere pronto.
6. **Primo blocco**: passo 1 (contenuti legali). Il passo 0 è già chiuso. Per la correzione del
   referto, il primo blocco è il passo 12 (test di regressione dei testi).

## Regole di blocco

Un bug reale ferma il ciclo. Un passo si chiude `DONE` solo con gate verde e nessun P0/P1 aperto;
un bug trovato durante il lavoro si corregge **prima** di passare al passo successivo, con un test
di regressione che senza il fix fallisce. Ogni componente nuovo o modificato ha il suo test
automatico: senza test il passo è rosso. Regole complete e tabella per area: `AGENTS.md`
§Regola di blocco e §Test obbligatorio per componente.

## Passi

- 0. Committare prodotto, brief e piano | files: `docs/product.md`, `docs/briefs/v1-legal-prodotto/plan-brief.md`, `docs/briefs/v1-legal-prodotto/plan.md` | done: `git log -1 --name-only` elenca i tre file | Stato: DONE
- 1. Scrivere la privacy policy come dato strutturato in `legal.js`: sezioni, versione, data, titolare | files: `app/src/constants/legal.js` | done: `grep -c "PRIVACY_VERSION\|titolare\|Garante" app/src/constants/legal.js` ≥ 3 | Stato: DONE
- 2. Scrivere termini d'uso e note legali nello stesso file, con la procedura di rimozione per una sala | files: `app/src/constants/legal.js` | done: `grep -c "rimozione\|marchi\|biglietti" app/src/constants/legal.js` ≥ 3 | Stato: DONE
- 3. Archiviare le tre pagine in `docs/legal/` con la stessa versione dichiarata | files: `docs/legal/privacy-policy.md`, `docs/legal/termini.md`, `docs/legal/note-legali.md`, `docs/legal/README.md` | done: `grep -l "PRIVACY_VERSION\|TERMS_VERSION" docs/legal/*.md | wc -l` = 2, e `docs/legal/README.md` esiste | Stato: DONE
- 4. Sostituire il segnaposto del contatto con l'email fornita dall'utente | files: `app/src/constants/legal.js`, `docs/legal/note-legali.md` | done: un test Jest verifica che `EMAIL_CONTATTO` contenga `@` e non la parola `da-definire` | Stato: DONE
- 5. Creare `LegalScreen` che rende le tre sezioni, con titolo, data di versione e link al contatto | files: `app/src/screens/LegalScreen.js` | done: `npx jest src/screens/__tests__/LegalScreen.test.js` verde | Stato: DONE
- 6. Collegare la schermata alla navigazione e a un footer raggiungibile dalla home | files: `app/App.js`, `app/src/components/AppFooter.js`, `app/src/screens/FilmsTab.js` | done: `grep -c "LegalScreen\|AppFooter" app/App.js app/src/screens/FilmsTab.js` ≥ 2 | Stato: DONE
- 7. Aggiungere il footer alle pagine web e ai puntini informativi dove serve, senza rompere il layout mobile | files: `app/src/components/AppFooter.js` | done: export web e screenshot Playwright con il footer visibile a 390×844 e 1280×800 | Stato: DONE
- 8. Test Jest: le tre sezioni non sono vuote, il contatto è un'email, la versione è dichiarata | files: `app/src/screens/__tests__/LegalScreen.test.js`, `app/src/constants/__tests__/legal.test.js` | done: `cd app; npm test` verde con almeno 4 test nuovi | Stato: DONE
- 9. Smoke Playwright: dalla home si raggiungono privacy e termini e si torna indietro | files: `app/e2e/smoke.spec.js` | done: `npx playwright test --grep "legale"` verde | Stato: DONE
- 10. Aggiornare l'indice della documentazione e il diario | files: `docs/index.md`, `docs/stato-e-diario.md` | done: `grep -c "product.md\|legal/" docs/index.md` ≥ 2 e il diario ha la riga del `2026-12-08` | Stato: DONE
- 11. Verifica manuale della checklist GDPR del brief, punto per punto, con esito scritto nel diario | files: `docs/stato-e-diario.md` | done: i dieci punti della privacy policy sono tutti presenti in `legal.js` | Stato: DONE

## Fase di correzione — referto del `2026-12-08`

Contesto: `docs/reviews/v1-legal-prodotto-2026-12-08.md`, verdetto `BLOCK` (1 P0, 5 P1). Le
decisioni sono C1-C6 nel [plan-brief.md](plan-brief.md). I P2 si registrano, non si correggono.

- 12. Test di regressione dei testi e delle copie: nessuna descrizione di posizione o preferiti, nessun "30 giorni", data attesa derivata dall'ISO e versione letta da tutte e tre le copie | files: `app/src/constants/__tests__/legal.test.js` | done: il test è rosso sui testi attuali, verde dopo i passi 13-14; cambiare la versione o la data in una sola copia lo rende rosso | Stato: TODO
- 13. Riscrivere i testi primari: togliere posizione (P0) e preferiti (P1), dichiarare la retention reale del fornitore (P1), nominare `unpkg.com` e gli host delle locandine tra destinatari e trasferimenti (P1) | files: `app/src/constants/legal.js` | done: `Select-String -Path app/src/constants/legal.js -Pattern "geolocalizz|Posizione|preferit|30 giorni"` non trova nulla; `unpkg.com`, `image.tmdb.org`, `storage.googleapis.com` e `7 giorni` sono presenti | Stato: TODO
- 14. Allineare le tre copie d'archivio allo stesso testo, versione e data | files: `docs/legal/privacy-policy.md`, `docs/legal/termini.md`, `docs/legal/note-legali.md` | done: gli stessi grep del passo 13 sulle copie non trovano nulla e il test del passo 12 è verde | Stato: TODO
- 15. Test del footer: i tre link legali e il contatto raggiungibile | files: `app/src/components/__tests__/AppFooter.test.js` (nuovo) | done: `npx jest src/components/__tests__/AppFooter.test.js` verde, con asserzioni su privacy/termini/note e su `mailto:` | Stato: TODO
- 16. Aggiornare il debito noto di `AGENTS.md` (`AppFooter` non è più senza test) e le decisioni L4/L5 del brief | files: `AGENTS.md`, `docs/briefs/v1-legal-prodotto/plan-brief.md` | done: `AppFooter` non compare tra i componenti senza test e il brief non chiede più alla privacy di descrivere funzioni inesistenti | Stato: TODO
- 17. Aggiornare `release-v1.md` (board e lezione del P0) e registrare i P2 residui in `problemi-aperti.md` | files: `docs/release-v1.md`, `docs/problemi-aperti.md` | done: la board dice il ciclo chiuso e ogni P2 del referto ha una voce con `file:riga` e data | Stato: TODO
- 18. Diario e stato del piano | files: `docs/stato-e-diario.md`, `docs/briefs/v1-legal-prodotto/plan.md` | done: riga del `2026-12-08` in coda al diario e passi 12-19 tutti `DONE` o `N/A` | Stato: TODO
- 19. Gate completo del job app | files: — | done: `cd app; npm test`, `npx expo export --platform web`, `npx playwright test`, `npx expo-doctor@latest` verdi | Stato: TODO

## Criteri di giudizio

- **Testo legale**: si chiude `fatto` solo se c'è il titolare, il contatto, le basi giuridiche e
  i diritti; altrimenti resta `TODO` e il ciclo non si dichiara finito.
- **Contatto**: se l'utente non lo fornisce, il passo 4 è `TODO` con nota "in attesa
  dell'utente"; non si inventa un indirizzo.
- **Terze parti**: ogni servizio citato nella privacy policy deve esistere davvero
  nell'architettura di oggi (Fly.io, GitHub, mappe). Non si citano servizi futuri.

## Lanes

- **lane-legale** — passi 1, 2, 3, 4, 8 (test dei contenuti).
  File: `app/src/constants/legal.js`, `docs/legal/*`, `app/src/constants/__tests__/legal.test.js`.
- **lane-ui** — passi 5, 6, 7, 9.
  File: `app/src/screens/LegalScreen.js`, `app/src/components/AppFooter.js`, `app/App.js`,
  `app/src/screens/FilmsTab.js`, `app/src/screens/__tests__/LegalScreen.test.js`,
  `app/e2e/smoke.spec.js`.
- **shared** — `docs/index.md`, `docs/stato-e-diario.md`: proprietario la lane di integrazione
  (passo 10), nessun'altra lane li tocca.
- Nessuna lane tocca `backend/` o `scraper/`.

### Lane della fase di correzione

- **lane-testi** (padre) — passi 12-14. File: `app/src/constants/legal.js`, `docs/legal/*`,
  `app/src/constants/__tests__/legal.test.js`. Testi e copie viaggiano insieme: un solo padrone.
- **lane-footer** (worker) — passo 15. File: `app/src/components/__tests__/AppFooter.test.js`.
- **shared** (padre, dopo il gate) — passi 16-18: `AGENTS.md`, `plan-brief.md`, `release-v1.md`,
  `problemi-aperti.md`, `stato-e-diario.md`, questo piano.
- Wave 1: lane-testi e lane-footer in parallelo (file disgiunti). Wave 2: gate e docs.

## Prompt equivalente

```text
Esegui il ciclo descritto in docs/briefs/v1-legal-prodotto/plan.md.
Leggi prima docs/product.md e plan-brief.md: le decisioni sono chiuse.
Parti dal primo passo con "Stato: TODO". Non toccare backend/ e scraper/.
Se EMAIL_CONTATTO non è stata fornita dall'utente, fermati al passo 4 e segnalalo:
non inventare indirizzi email, non usare esempi plausibili.
Gate: cd app && npm test, npx expo export --platform web, npx playwright test, npx expo-doctor.
Aggiorna docs/stato-e-diario.md con una riga alla fine e committa a blocchi atomici.
Non committare app/dist, app/test-results, .expo.
```

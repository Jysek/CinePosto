# Brief — loghi dei cinema nella mappa

> Verificato su `main` (`7618466`) il `2026-12-05`. Classe `M`, stile `full`.

## Obiettivo

Aprendo Località, ogni sala che pubblica un marchio ufficiale leggibile si riconosce dal logo nel marker della mappa e nel badge, non più dalle sole iniziali. Le due sale che non pubblicano alcun marchio restano riconoscibili dalle iniziali nel colore della sala, senza inventare icone. Geometria dei marker, funzionamento offline e fallback senza WebGL restano quelli di oggi.

## Fatti verificati

- **26 sale, 8 con logo, 18 senza.** `python -c "import json; d=json.load(open('scraper/output/cinemas.json'))['cinemas']; print(len(d))"` → `26`; `app/src/constants/cinemas.js:22-32` mappa 8 slug su 7 file (The Space è condiviso da Corciano e Terni). Le 18 scoperte: `cinema-esperia`, `cinema-nido-dell-aquila`, `cinema-melies`, `sant-angelo-cinematografo`, `multisala-politeama-clarici`, `multisala-supercinema-clarici`, `cinema-astra-gubbio`, `cinema-caporali`, `cinema-sala-frau`, `cinema-sala-pegasus`, `cinema-monicelli`, `cinema-don-bosco`, `multisala-corso`, `politeama-lucioli`, `nuovo-cinema-carpine`, `cinema-teatro-astra-san-giustino`, `cinema-ed-lewis`, `cinema-ridotto-assisi`.
- **Il percorso del logo esiste già.** `app/src/components/mapHtml.js:41` passa `logoDataUri`, `:154-166` disegna il logo o le iniziali; `app/src/screens/LocationTab.js:48-57` converte l'asset in data URI; `app/src/components/CinemaBadge.js:24` legge `CINEMA_LOGOS`. Non serve nuova logica di rendering.
- **L'API non ha un campo logo.** `backend/app/schemas/cinema.py:6-22` e `backend/app/models/cinema.py:26-38` espongono `slug, name, city, address, region, lat, lon, website, phone, maps_place_url`. Il logo è presentazione locale, come già dichiarato in `app/src/constants/cinemas.js:1-3`.
- **Il ciclo precedente ha rimandato i loghi.** `docs/briefs/app-mobile-usabilita-test/plan-brief.md:57-59` (decisione 5: iniziali per le 18) e `:115-116` («procurare i marchi è un ciclo separato, con verifica di rete e diritti»).
- **18/18 siti raggiungibili.** Una GET su ognuna delle 18 `website` di `scraper/output/cinemas.json` con lo UA del progetto, il 2026-12-05: tutte `200`. Comando ripetibile: `curl -s -o /dev/null -w "%{http_code}" <url>`.
- **16 sale hanno un marchio candidato; 2 no.** 8 marchi sono della singola sala: Astra Gubbio, Caporali, Esperia, Nido dell'Aquila, Sala Frau, Sala Pegasus, Politeama Lucioli, Cinema Teatro Astra. 5 marchi coprono le altre 8 sale: Cinegatti (Méliès, Sant'Angelo, Carpine), Clarici (Politeama, Supercinema), CineTuscia Village (Multisala Corso), MontoneIn (Ed Lewis), 16noni (Ridotto).
- **Le due senza marchio.** `cinema-monicelli`: l'HTML di `cinemanarni.com` non espone un logo, solo locandine. `cinema-don-bosco`: `educareallavitabuona.it` è un Google Sites con la favicon generica di Google. Nessuna fonte ufficiale della sala pubblica un marchio.
- **Fonti e formati misurati il 2026-12-05.** Icone quadrate pronte: Astra Gubbio 192×192, Caporali 192×192, Cinegatti 192×192, Clarici 180×180, 16noni 180×180. Wordmark larghi: Esperia 600×283, Nido 1000×608, Frau 1920×1080, Astra San Giustino 329×81, MontoneIn 450×66, CineTuscia 524×128. Due sorgenti sono SVG: Pegasus (viewBox 200×167) e Lucioli (1426×180).
- **A 36 px il wordmark non si legge.** Il marker è un cerchio da 36 px con `object-fit: cover` (`app/src/components/mapHtml.js:64-72`): un file largo 450-1920 px viene tagliato o ridotto a una striscia. Serve l'icona quadrata o un riquadro bianco con margine, non il file originale.
- **Strumenti disponibili.** `python -c "from PIL import Image; print(Image.__version__)"` → `13.0.0`; `cairosvg`, `svglib` e `sharp` assenti; `@playwright/test` è in `app/package.json:36` e può rasterizzare gli SVG; `expo-image` e `react-native-svg` non sono installati (`app/package.json:13-33`) e `Image` di React Native non rende SVG su iOS/Android.
- **I test non coprono il ramo logo della mappa.** `app/src/components/__tests__/mapHtml.test.js:14,22` usa `logoDataUri: null`; lo smoke controlla la larghezza del marker (`app/e2e/smoke.spec.js:195-230`) ma non che il logo sia un `<img>`.
- **La checklist parla già di logo o iniziali.** `scripts/check-app-web.sh:53-58` chiede 26 sale con logo o iniziali e 26 marker da 36 px.
- **Lavoro in corso non correlato.** `git status` mostra `scraper/output/films.json`, `movies.json` e `showings.json` modificati: restano fuori da questo ciclo e dal suo commit.

## Decisioni chiuse

1. **Domanda: cosa vale come logo della sala?** Risposta: il marchio proprio o quello del circuito/associazione che la sala espone sul proprio sito ufficiale. Conseguenza: 16 sale coperte; Monicelli e Don Bosco restano a iniziali; nessun marchio inventato o preso da fonti non ufficiali.
2. **Domanda: su quali superfici?** Risposta: tutte (mappa, lista Località, filtro, dettaglio). Conseguenza: si popola l'unico registro `CINEMA_LOGOS`; nessun secondo elenco da mantenere.
3. **Domanda: cosa mostriamo per i marchi solo wordmark?** Risposta: prima l'icona quadrata del sito, poi il wordmark su riquadro bianco; se a 36 px non si legge, iniziali. Conseguenza: marker fermi a 36 px; un marchio può essere scartato, ma con motivazione scritta nella tabella di provenienza.
4. **Domanda: come prepariamo i file?** Risposta: PNG quadrato 256×256, logo centrato con margine, ≤80 KB, `cover` invariato. Conseguenza: gli 8 loghi esistenti non si toccano e il codice della mappa non cambia.
5. **Domanda: da dove arrivano i loghi a runtime?** Risposta: asset locale in `app/assets` più `CINEMA_PRESENTATION`. Conseguenza: nessun campo API nuovo; un cinema nuovo richiede un rebuild per il logo.
6. **Domanda: dove tracciamo la provenienza?** Risposta: tabella in `docs/app/overview.md` (slug, file, URL sorgente, data) più commento in `cinemas.js`; `NOTICE` invariato. Conseguenza: ogni logo è verificabile e i diritti restano coperti dalla clausola marchi già presente.
7. **Domanda: SVG o PNG?** Risposta: PNG per tutti; i due SVG si rasterizzano una volta. Conseguenza: nessuna dipendenza nuova, nessun auto-trace dei raster, badge invariato.

## Vincoli

- `AGENTS.md`: italiano in commenti e documenti; niente emoji; messaggi di console ASCII (`make check-console`); niente scraping live.
- **Nessun cambio di contratto**: non si toccano `scraper/`, `backend/`, `data/**`, `.env*`, `NOTICE`. Il logo resta presentazione dell'app.
- **Nessuna dipendenza nuova** nell'app: niente `expo-image`, `react-native-svg` o librerie di immagini. Pillow e Playwright sono strumenti di preparazione, non runtime.
- **Niente modifiche agli 8 loghi esistenti** né alla geometria della mappa (MapLibre 5.24.0, marker 36 px, popup 10/20, fallback WebGL invariato).
- **Solo asset locali**: nessun hotlink a siti terzi a runtime; le immagini scaricate restano in `app/assets`.
- Uso identificativo e informativo dei marchi, come da `NOTICE`; nessun logo alterato o ricostruito.
- Web e nativo condividono la stessa codebase; l'accettazione visiva è sull'export web (Playwright), non su telefono fisico.
- Il commit dell'app non include i tre JSON di `scraper/output/` già modificati.

## Criteri di successo

1. `CINEMA_LOGOS` contiene le 16 sale con un marchio candidato (o 15 sale su 12 file se un'icona è scartata con motivazione nella tabella); ogni file referenziato esiste in `app/assets`, è quadrato e pesa ≤80 KB. `cinema-monicelli` e `cinema-don-bosco` restano senza logo.
2. `cd app && npm test` verde, con test che fissano i 16 slug attesi e i 2 esclusi, e verificano che `buildMapHtml` con `logoDataUri` non nullo produca un `<img>`.
3. `cd app && npx playwright test` verde: Località mostra 26 righe e 26 marker; quando MapLibre parte, i marker con logo contengono un `<img>` e quelli senza mostrano le iniziali.
4. `cd app && npx expo export --platform web` e `npx expo-doctor` verdi; la somma dei nuovi asset resta ≤1 MB e l'export web non peggiora oltre quell'incremento.
5. `scripts/check-app-web.sh` aggiornato con il conteggio effettivo dei loghi e il controllo «logo o iniziali» su Località, filtro e dettaglio.
6. `docs/app/overview.md` aggiornato (elenco asset e tabella di provenienza con URL e data); riga in coda a `docs/stato-e-diario.md`.
7. `NOTICE`, `scraper/`, `backend/` e `data/**` invariati; il commit dell'app non contiene `.env`, `.db`, `node_modules/`, `dist/` né `scraper/output/`.

## Esclusioni

- **Monicelli e Don Bosco**: nessun logo, restano iniziali. Non si usano loghi del Comune, della parrocchia o immagini social al posto del marchio della sala.
- **Nessun campo `logo_url`** e nessun hosting dei loghi nel backend: il contratto resta quello di oggi.
- **Nessun SVG** e nessun auto-trace dei raster; niente `expo-image` o `react-native-svg`.
- **Nessun ridisegno della mappa**: marker 36 px, popup e fallback invariati; il logo non entra nel popup.
- **Nessun nuovo cinema e nessun dato di programmazione**: solo la presentazione delle 26 sale esistenti.
- **Nessun controllo su telefono fisico**, come nel ciclo precedente: vale l'export web.
- **Nessuna run di scraping**: le 18 GET di ricognizione sono già state fatte e non si ripetono.

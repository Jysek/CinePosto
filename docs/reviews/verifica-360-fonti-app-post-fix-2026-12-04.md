# Verifica 360° fonti vs app — post-fix 2026-12-04

> Verificato su `e7f2929` (2026-12-04). Accettazione del fix dei finding di
[`verifica-360-fonti-app-2026-12-03.md`](verifica-360-fonti-app-2026-12-03.md), che resta intatto.

## Verdetto

La programmazione di **26 sale su 26** è stata riconfrontata con i siti ufficiali su **8 date**
(`2026-12-04` … `2026-12-11`), con due run complete (A e B) e la web app di produzione.

- **208 celle sala×data**: 95 identiche, 72 vuote da entrambi i lati, 14 con almeno un delta, 1 sala muta solo in app, 0 con orari su date non pubblicate dal sito, 26 celle D0 parziali.
- **Tuple orario**: sito 1279 / app 1276 (A) e 1279 / 1276 (B).
- **Delta confermati in A e in B**: 69. Drift tra le due run: **0**.
- **Finding**: nessun difetto imputabile al codice tra i 28 finding del 2026-12-03. Restano **4 nuove mancanze P0** (Melies, `2026-12-11`: il connettore legge i microdata, che coprono fino al 10, e non la prosa della scheda film) e **65 voci non valutabili in produzione** (64 forme di titolo e 1 orario del The Space: l'API ufficiale risponde 403 da Fly e CineMap pubblica il titolo canonico).
- **Chiusura dei 28 finding del 2026-12-03**: 22 chiusi (6 prova, 16 titolo), 2 N/A-data-passata, 4 non valutabili (solo The Space, fonte indiretta), 0 regressioni.
- **Web app**: 182 celle su 182 mostrano esattamente i film dell'API; 0 differenze; 82 delle 182 celle con filtro hanno almeno una forma di sala da mostrare (210 righe dell'API con `display_title`); 0 errori di console, 0 richieste fallite.
- **Poster**: 48 su 48 raggiungibili e immagini valide, 0 rotti, 0 senza poster.
- **Doppioni**: 0 coppie confermate, 0 spettacoli ripetuti, 0 orari duplicati.

I **4 orari del Melies del 10 dicembre** (P0 del referto) e le proiezioni di **Detective Conan** del 7-9
dicembre (P1) sono in produzione: la causa era la run delle 03:00, che leggeva i siti prima della
pubblicazione. La run delle 09:00 (passo 20) chiude la classe in modo strutturale, senza toccare i
parser.

## Metodo

| Voce | Valore |
|---|---|
| Giorno dell'audit (D) | `2026-12-04`, finestra 8 date fino a `2026-12-11` |
| Ora di inizio | 2026-12-04 10:26:42 Europe/Rome |
| Dataset di produzione | `latest_scraped_at` = `2026-12-04T09:19:02.593000+00:00`, 1105 spettacoli, 26 cinema, `is_stale` = false |
| Run live autorizzata | 2026-12-04 10:14 Europe/Rome, 48 film attivi, 23 fonti fresche, 1 errore (Astra San Giustino: timeout) |
| Run A | lane 1-6 lette il 2026-12-04 tra le 10:27 e le 11:00 |
| Run B | stessi URL tra le 10:40 e le 11:05 (intervallo preflight A-B: **13.2 minuti**) |
| D0 (`2026-12-04`) | **parziale**: giudicato solo sugli orari successivi alle 10:26 |
| Fonti indirette | The Space in produzione: 403 Cloudflare → CineMap (`cinemap`); le lane di audit hanno letto l'API ufficiale. Don Bosco via CineMap; Astra San Giustino, Ed Lewis: fonte muta, dichiarata |
| App | produzione `https://cineposto.fly.dev`, viewport 1280×1600, orologio reale (nessuna alterazione) |

Metodo per sala: una GET per pagina per run, 1 req/s per host, massimo 3 tentativi, User-Agent
del progetto, snapshot grezzo salvato prima del parsing. I delta sono calcolati sulle tuple
`(sala, data, titolo normalizzato, orario)`; la forma pubblicata dalla sala (`display_title`) vale
come titolo mostrato. Un delta è finding **solo se compare in A e in B**.

## Chiusura dei finding del 2026-12-03

| ID | Gravità | Sala | Data/forma | Esito | Prova |
|---|---|---|---|---|---|
| F018 | P0 | cinema-melies | 2026-12-10 15:00 | **chiuso-prova** | sito A+B "XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO”" 2026-12-10 15:00; API titolo "XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO”" |
| F019 | P0 | cinema-melies | 2026-12-10 16:00 | **chiuso-prova** | sito A+B "XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO”" 2026-12-10 16:00; API titolo "XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO”" |
| F020 | P0 | cinema-melies | 2026-12-10 18:00 | **chiuso-prova** | sito A+B "XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO”" 2026-12-10 18:00; API titolo "XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO”" |
| F021 | P0 | cinema-melies | 2026-12-10 21:00 | **chiuso-prova** | sito A+B "XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO”" 2026-12-10 21:00; API titolo "XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO”" |
| F001 | P1 | cinema-esperia | 2026-12-03 21:00 | **N/A-data-passata** | il sito non ripubblica 2026-12-03 (0 tuple in A e in B) |
| F002 | P1 | cinema-esperia | 2026-12-03 21:00 | **N/A-data-passata** | il sito non ripubblica 2026-12-03 (0 tuple in A e in B) |
| F003 | P1 | cinema-esperia | 2026-12-04 21:00 | **chiuso-titolo** | sito A+B "HOME" 2026-12-04 21:00; API display_title "HOME" |
| F004 | P1 | cinema-esperia | 2026-12-04 21:00 | **chiuso-titolo** | sito A+B "HOME" 2026-12-04 21:00; API display_title "HOME" |
| F127 | P1 | uci-perugia | 2026-12-07 15:10 | **chiuso-titolo** | sito A+B "Detective Conan - L'angelo ribelle dell'autostrada C.A." 2026-12-07 15:10; API display_title "Detective Conan - L'angelo ribelle dell'autostrada C.A." |
| F128 | P1 | uci-perugia | 2026-12-07 20:00 | **chiuso-titolo** | sito A+B "Detective Conan - L'angelo ribelle dell'autostrada C.A." 2026-12-07 20:00; API display_title "Detective Conan - L'angelo ribelle dell'autostrada C.A." |
| F136 | P1 | uci-perugia | 2026-12-08 11:30 | **chiuso-titolo** | sito A+B "Detective Conan - L'angelo ribelle dell'autostrada C.A." 2026-12-08 11:30; API display_title "Detective Conan - L'angelo ribelle dell'autostrada C.A." |
| F137 | P1 | uci-perugia | 2026-12-08 16:40 | **chiuso-titolo** | sito A+B "Detective Conan - L'angelo ribelle dell'autostrada C.A." 2026-12-08 16:40; API display_title "Detective Conan - L'angelo ribelle dell'autostrada C.A." |
| F146 | P1 | uci-perugia | 2026-12-09 17:00 | **chiuso-titolo** | sito A+B "Detective Conan - L'angelo ribelle dell'autostrada C.A." 2026-12-09 17:00; API display_title "Detective Conan - L'angelo ribelle dell'autostrada C.A." |
| F034 | P2 | the-space-corciano, the-space-terni | SHREK - 25MO ANNIVERSARIO (n=45) | **non-valutabile** | il sito pubblica la forma (the-space-corciano 2026-12-04 16:00, +77) ma l'API non la espone: in produzione The Space si legge da CineMap (403 sull'API ufficiale), che pubblica il titolo canonico |
| F101 | P2 | uci-perugia | Scrooge: Gli spiriti del Natale (n=15) | **chiuso-titolo** | uci-perugia 2026-12-04 20:10: sito "Scrooge: Gli spiriti del Natale"; API canonico "Scrooge e gli spiriti del Natale", display_title "Scrooge: Gli spiriti del Natale" |
| F099 | P2 | uci-perugia | Il re dei re (n=13) | **chiuso-titolo** | uci-perugia 2026-12-04 16:45: sito "Il re dei re"; API canonico "Il re dei re - La più grande storia mai raccontata", display_title "Il re dei re" |
| F024 | P2 | multisala-supercinema-clarici | NOVEMBRE 1963 - L’ASSASSINIO DI J.F. KENNEDY (n=10) | **chiuso-prova** | multisala-supercinema-clarici 2026-12-04 19:15: sito "NOVEMBRE 1963 - L’ASSASSINIO DI J.F. KENNEDY"; API canonico "Novembre 1963 - L Assassinio di J.F. Kennedy" |
| F050 | P2 | the-space-corciano, the-space-terni | ROCKY 4K - 50° ANNIVERSARIO (n=10) | **non-valutabile** | il sito pubblica la forma (the-space-corciano 2026-12-07 21:10, +23) ma l'API non la espone: in produzione The Space si legge da CineMap (403 sull'API ufficiale), che pubblica il titolo canonico |
| F009 | P2 | cinema-melies | XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO” (n=9) | **chiuso-prova** | cinema-melies 2026-12-07 16:00: sito "XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO”"; API canonico "XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO”" |
| F098 | P2 | uci-perugia | Kiki - Consegne a domicilio C.A. (n=7) | **chiuso-titolo** | uci-perugia 2026-12-04 19:30: sito "Kiki - Consegne a domicilio C.A."; API canonico "Kiki – Consegne a domicilio", display_title "Kiki - Consegne a domicilio C.A." |
| F059 | P2 | the-space-corciano, the-space-terni | I SWEAR - È PIÙ FORTE DI ME (n=5) | **non-valutabile** | il sito pubblica la forma (the-space-corciano 2026-12-09 16:30, +13) ma l'API non la espone: in produzione The Space si legge da CineMap (403 sull'API ufficiale), che pubblica il titolo canonico |
| F005 | P2 | cinema-esperia | Hexe (n=4) | **chiuso-titolo** | cinema-esperia 2026-12-05 16:00: sito "Hexe"; API canonico "Hexe - Il regno delle streghe", display_title "Hexe" |
| F063 | P2 | the-space-corciano, the-space-terni | DUNE (RE-RELEASE) (n=4) | **non-valutabile** | il sito pubblica la forma (the-space-corciano 2026-12-09 21:30, +11) ma l'API non la espone: in produzione The Space si legge da CineMap (403 sull'API ufficiale), che pubblica il titolo canonico |
| F100 | P2 | uci-perugia | Lorenzo - L’incredibile avventura di Jovanotti C.A. (n=3) | **chiuso-titolo** | uci-perugia 2026-12-05 19:40: sito "Lorenzo - L’incredibile avventura di Jovanotti C.A."; API canonico "Lorenzo - L’incredibile avventura di Jovanotti", display_title "Lorenzo - L’incredibile avventura di Jovanotti C.A." |
| F125 | P2 | uci-perugia | Rocky 4K - 50° Anniversario C.A. (n=3) | **chiuso-titolo** | uci-perugia 2026-12-07 21:50: sito "Rocky 4K - 50° Anniversario C.A."; API canonico "Rocky", display_title "Rocky 4K - 50° Anniversario C.A." |
| F140 | P2 | uci-perugia | Dune C.A. (n=3) | **chiuso-titolo** | uci-perugia 2026-12-09 17:40: sito "Dune C.A."; API canonico "Dune", display_title "Dune C.A." |
| F022 | P2 | cinema-zenith | I Swear – È più forte di me (n=2) | **chiuso-titolo** | cinema-zenith 2026-12-09 16:00: sito "I Swear – È più forte di me"; API canonico "I Swear", display_title "I Swear – È più forte di me" |
| F147 | P2 | uci-perugia | Puella Magi Madoka Magica - Il risveglio di Walpurgis C.A. (n=1) | **chiuso-titolo** | uci-perugia 2026-12-10 21:20: sito "Puella Magi Madoka Magica - Il risveglio di Walpurgis C.A."; API canonico "Puella Magi Madoka Magica the Movie - Il risveglio di Walpurgis", display_title "Puella Magi Madoka Magica - Il risveglio di Walpurgis C.A." |

Le 15 righe P2 sommano n = 134.

## Titoli per sala

`display_title` è valorizzato in **210 righe** dell'API nella finestra, 15 sale.
La forma della sala compare nella griglia Home con il filtro cinema attivo e come sottotitolo
nel gruppo cinema del dettaglio; testa del dettaglio e griglia senza filtro restano canoniche.

| Sala | Righe con forma di sala | Esempi |
|---|---|---|
| cinema-caporali | 15 | «SUCCEDERÀ QUESTA NOTTE» → «Succederà questa notte»; «BEHEMOTH! UNA VITA DA RICOMPORRE» → «Behemoth! - Una vita. Da ricomporre.»; «HEXE – Il regno delle streghe» → «Hexe - Il regno delle streghe» |
| cinema-esperia | 5 | «HOME» → «Hexe - Il regno delle streghe»; «Hexe» → «Hexe - Il regno delle streghe» |
| cinema-metropolis | 2 | «Hexe: Il Regno delle Streghe» → «Hexe - Il regno delle streghe» |
| cinema-monicelli | 6 | «SUCCEDERÀ QUESTA NOTTE» → «Succederà questa notte» |
| cinema-nido-dell-aquila | 6 | «SUCCEDERÀ QUESTA NOTTE» → «Succederà questa notte» |
| cinema-sala-frau | 10 | «HEXE – IL REGNO DELLE STREGHE» → «Hexe - Il regno delle streghe»; «BEHEMOTH! UNA VITA. DA RICOMPORRE.» → «Behemoth! - Una vita. Da ricomporre.» |
| cinema-teatro-concordia | 13 | «MUSTANG» → «Mustang»; «IL FUOCO CHE TI PORTI DENTRO» → «Il fuoco che ti porti dentro»; «SE DOMANI NON TORNO» → «Se domani non torno» |
| cinema-zenith | 12 | «Behemoth! – Una vita da ricomporre» → «Behemoth! - Una vita. Da ricomporre.»; «Club kid» → «Club Kid»; «I Swear – È più forte di me» → «I Swear» |
| multisala-corso | 6 | «Hexe: Il Regno delle Streghe» → «Hexe - Il regno delle streghe» |
| multisala-politeama-clarici | 24 | «SUCCEDERÀ QUESTA NOTTE» → «Succederà questa notte»; «SCROOGE E GLI SPIRITI DEL NATALE» → «Scrooge e gli spiriti del Natale»; «HUNGER GAMES - L'ALBA SULLA MIETITURA» → «Hunger Games - L'alba sulla mietitura» |
| multisala-supercinema-clarici | 20 | «UN'ALTRA NOTTE VIOLENTA E SILENZIOSA» → «Un'altra notte violenta e silenziosa»; «TI PRESENTO I FOTTER» → «Ti presento i Fotter»; «LA NOTTE DELLE FRAGOLE» → «La notte delle fragole» |
| nuovo-cinema-castello | 9 | «Hexe – Il regno delle streghe» → «Hexe - Il regno delle streghe»; «Behemoth! – Una vita da ricomporre» → «Behemoth! - Una vita. Da ricomporre.» |
| politeama-lucioli | 36 | «Succedera Questa Notte» → «Succederà questa notte»; «La Notte delle Fragole» → «La notte delle fragole»; «Hexe: Il Regno delle Streghe» → «Hexe - Il regno delle streghe» |
| the-space-corciano | 6 | «Kiki - Consegne a domicilio» → «Kiki – Consegne a domicilio» |
| uci-perugia | 40 | «Il re dei re» → «Il re dei re - La più grande storia mai raccontata»; «Kiki - Consegne a domicilio C.A.» → «Kiki – Consegne a domicilio»; «Scrooge: Gli spiriti del Natale» → «Scrooge e gli spiriti del Natale» |

## Matrice 26×8 — sito / API

Celle = tuple orario del sito / tuple dell'API per quella sala e data. `parziale` = D0.

| Sala | 12-04 | 12-05 | 12-06 | 12-07 | 12-08 | 12-09 | 12-10 | 12-11 |
|---|---|---|---|---|---|---|---|---|
| cinema-astra-gubbio | 2/2 (parziale) | 3/3 | 3/3 | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-esperia | 5/5 (parziale) | 7/7 | 7/7 | 4/4 | 7/7 | 4/4 | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-monicelli | 3/3 (parziale) | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-metropolis | 2/2 (parziale) | 2/2 | 3/3 | 2/2 | 3/3 | 2/2 | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-nido-dell-aquila | 2/2 (parziale) | 3/3 | 3/3 | 2/2 | 2/2 | 2/2 | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-sala-frau | 2/2 (parziale) | 3/3 | 3/3 | 2/2 | 3/3 | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-teatro-astra-san-giustino | 0/0 (parziale) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-teatro-concordia | 2/2 (parziale) | 3/3 | 4/4 | 2/2 | 3/3 | 2/2 | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-don-bosco | 0/0 (parziale) | 1/1 | 2/2 | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-zenith | 6/6 (parziale) | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-ridotto-assisi | 0/0 (parziale) | 0/0 (vuoto) | 1/1 | 0/0 (vuoto) | 0/0 (vuoto) | 1/1 | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-sala-pegasus | 2/2 (parziale) | 3/3 | 3/3 | 2/2 | 3/3 | 2/2 | 0/0 (vuoto) | 0/0 (vuoto) |
| politeama-lucioli | 21/21 (parziale) | 21/21 | 21/21 | 21/21 | 21/21 | 21/21 | 0/0 (vuoto) | 0/0 (vuoto) |
| multisala-corso | 4/4 (parziale) | 6/6 | 6/6 | 4/4 | 6/6 | 4/4 | 0/0 (vuoto) | 0/0 (vuoto) |
| multisala-politeama-clarici | 11/11 (parziale) | 15/15 | 15/15 | 15/15 | 13/13 | 1/1 | 0/0 (vuoto) | 0/0 (vuoto) |
| multisala-supercinema-clarici | 8/8 (parziale) | 10/10 | 10/10 | 10/10 | 10/10 | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-caporali | 4/4 (parziale) | 8/8 | 8/8 | 6/6 | 8/8 | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) |
| nuovo-cinema-carpine | 1/1 (parziale) | 2/2 | 3/3 | 0/0 (vuoto) | 2/2 | 1/1 | 0/0 (vuoto) | 0/0 (vuoto) |
| nuovo-cinema-castello | 6/6 (parziale) | 8/8 | 8/8 | 6/6 | 8/8 | 5/5 | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-melies | 2/2 (parziale) | 3/3 | 3/3 | 3/3 | 4/4 | 4/4 | 4/4 | 4/0 (sala-muta) |
| postmodernissimo | 9/9 (parziale) | 10/10 | 10/10 | 10/10 | 10/10 | 9/9 | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-ed-lewis | 0/0 (parziale) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) |
| sant-angelo-cinematografo | 0/0 (parziale) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) |
| the-space-corciano | 30/31 (parziale) | 38/38 (delta) | 45/45 (delta) | 33/33 (delta) | 46/46 (delta) | 28/28 (delta) | 5/5 (delta) | 5/5 (delta) |
| the-space-terni | 25/25 (parziale) | 31/31 (delta) | 38/38 (delta) | 24/24 (delta) | 37/37 (delta) | 22/22 (delta) | 5/5 (delta) | 5/5 (delta) |
| uci-perugia | 30/30 (parziale) | 42/42 | 49/49 | 44/44 | 49/49 | 28/28 | 1/1 | 3/3 |

Legenda: `ok` = identiche; `vuoto` = nessun orario né sul sito né in app (coerente); `delta` =
almeno una differenza; `sala-muta` = il sito pubblica e l'app no; `non-pubblicato-sito` = l'app
ha orari su una data che il sito non pubblica; `parziale` = D0, giudicato solo sugli orari futuri.

## Matrice 26×7 — web app vs API

Titoli visibili nella griglia per ogni cinema e data, confrontati con l'API della stessa data.

| Sala | 7 date | Celle ok | Delta |
|---|---|---|---|
| cinema-astra-gubbio | 7 | 7 | 0 |
| cinema-esperia | 7 | 7 | 0 |
| cinema-monicelli | 7 | 7 | 0 |
| cinema-metropolis | 7 | 7 | 0 |
| cinema-nido-dell-aquila | 7 | 7 | 0 |
| cinema-sala-frau | 7 | 7 | 0 |
| cinema-teatro-astra-san-giustino | 7 | 7 | 0 |
| cinema-teatro-concordia | 7 | 7 | 0 |
| cinema-don-bosco | 7 | 7 | 0 |
| cinema-zenith | 7 | 7 | 0 |
| cinema-ridotto-assisi | 7 | 7 | 0 |
| cinema-sala-pegasus | 7 | 7 | 0 |
| politeama-lucioli | 7 | 7 | 0 |
| multisala-corso | 7 | 7 | 0 |
| multisala-politeama-clarici | 7 | 7 | 0 |
| multisala-supercinema-clarici | 7 | 7 | 0 |
| cinema-caporali | 7 | 7 | 0 |
| nuovo-cinema-carpine | 7 | 7 | 0 |
| nuovo-cinema-castello | 7 | 7 | 0 |
| cinema-melies | 7 | 7 | 0 |
| postmodernissimo | 7 | 7 | 0 |
| cinema-ed-lewis | 7 | 7 | 0 |
| sant-angelo-cinematografo | 7 | 7 | 0 |
| the-space-corciano | 7 | 7 | 0 |
| the-space-terni | 7 | 7 | 0 |
| uci-perugia | 7 | 7 | 0 |

Totale: **182/182** celle identiche all'API; errori di console: **0**; richieste fallite: **0**.

## Dettagli film (48 film dell'inventario)

Verifica su schermata di dettaglio: titolo, poster (URL dell'API e `naturalWidth > 0`), durata,
regia, generi, anno, trama, orari della data selezionata e sottotitolo di sala nei gruppi cinema.

| Film | Data | Titolo | Poster | Durata | Regia | Generi | Anno | Trama | Orari | Forma sala |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 · Fjord | 2026-12-04 | si | si | si | si | si | si | si | si | n.p. |
| 2 · L’essere amato | 2026-12-04 | si | si | si | si | si | si | si | si | n.p. |
| 3 · Wild Horse Nine | 2026-12-04 | si | si | si | si | si | si | si | si | n.p. |
| 4 · LOOK BACK | 2026-12-05 | si | si | si | si | si | si | si | si | n.p. |
| 8 · Hexe - Il regno delle streghe | 2026-12-04 | si | si | si | si | si | si | si | si | si |
| 10 · Hunger Games - L'alba sulla mietitura | 2026-12-04 | si | si | si | si | si | si | si | si | si |
| 11 · Il gatto col cappello | 2026-12-05 | si | si | si | si | si | si | si | si | n.p. |
| 13 · La notte delle fragole | 2026-12-04 | si | si | si | si | si | si | si | si | si |
| 16 · Se domani non torno | 2026-12-04 | si | si | si | si | si | si | si | si | n.p. |
| 17 · Ti presento i Fotter | 2026-12-04 | si | si | si | si | si | si | si | si | si |
| 18 · Un weekend artificiale | 2026-12-05 | si | si | si | si | si | si | si | si | n.p. |
| 23 · Spider-Man: (Brand New) Brand New Day | 2026-12-04 | si | si | si | si | si | si | si | si | n.p. |
| 25 · Shrek | 2026-12-04 | si | si | si | si | si | si | si | si | n.p. |
| 26 · Succederà questa notte | 2026-12-04 | si | si | si | si | si | si | si | si | si |
| 27 · Storie parallele | 2026-12-04 | si | si | si | si | si | si | si | si | n.p. |
| 28 · Il fuoco che ti porti dentro | 2026-12-04 | si | si | si | si | si | si | si | si | si |
| 34 · Scrooge e gli spiriti del Natale | 2026-12-04 | si | si | si | si | si | si | si | si | si |
| 35 · Lorenzo - L’incredibile avventura di Jovanotti | 2026-12-05 | si | si | si | si | si | si | si | si | si |
| 36 · Il rumore delle cose nuove | 2026-12-05 | si | si | si | si | si | si | si | si | n.p. |
| 37 · Dio ride | 2026-12-04 | si | si | si | si | si | si | si | si | si |
| 38 · Un'altra notte violenta e silenziosa | 2026-12-04 | si | si | si | si | si | si | si | si | si |
| 40 · Kiki – Consegne a domicilio | 2026-12-04 | si | si | si | si | si | si | si | si | si |
| 42 · Il re dei re - La più grande storia mai raccontata | 2026-12-04 | si | si | si | si | si | si | si | si | si |
| 43 · Buddy | 2026-12-04 | si | si | si | si | si | si | si | si | n.p. |
| 44 · Behemoth! - Una vita. Da ricomporre. | 2026-12-04 | si | si | si | si | si | si | si | si | si |
| 45 · Rocky | 2026-12-07 | si | si | si | si | si | si | si | si | si |
| 47 · Taddeo l’esploratore e la lampada magica | 2026-12-06 | si | si | si | si | si | si | si | si | n.p. |
| 48 · Mustang | 2026-12-04 | si | si | si | si | si | si | si | si | si |
| 49 · Club Kid | 2026-12-04 | si | si | si | si | si | si | si | si | n.p. |
| 50 · DIVORZIO ALL’ITALIANA | 2026-12-06 | si | si | si | si | n.p. | si | si | si | n.p. |
| 57 · Lei che brilla nella battaglia | 2026-12-04 | si | si | n.p. | si | n.p. | si | si | si | n.p. |
| 58 · Butterfly Jam | 2026-12-04 | si | si | si | si | n.p. | si | si | si | n.p. |
| 59 · L'AMORE CHE RIMANE | 2026-12-08 | si | si | si | si | si | n.p. | si | si | n.p. |
| 61 · Novembre 1963 - L Assassinio di J.F. Kennedy | 2026-12-04 | si | si | si | si | si | si | si | si | si |
| 66 · E andata cosi | 2026-12-04 | si | si | si | si | si | si | si | si | n.p. |
| 67 · I Swear | 2026-12-08 | si | si | si | si | si | si | si | si | n.p. |
| 68 · Dune | 2026-12-09 | si | si | si | si | si | si | si | si | si |
| 69 · Ice Cream Man | 2026-12-05 | si | si | si | si | si | si | si | si | n.p. |
| 70 · Il gruffalò e la strega Rossella | 2026-12-06 | si | si | si | si | si | n.p. | si | si | n.p. |
| 72 · NATALE ACIDO | 2026-12-09 | si | si | si | si | si | n.p. | si | si | n.p. |
| 73 · The Neon Demon | 2026-12-06 | si | si | si | si | si | si | si | si | n.p. |
| 75 · I figli della scimmia | 2026-12-04 | si | si | n.p. | si | n.p. | si | si | si | n.p. |
| 76 · Puella Magi Madoka Magica the Movie - Il risveglio di Walpurgis | 2026-12-10 | si | si | si | si | si | si | si | si | si |
| 77 · Exit 8 | 2026-12-10 | si | si | si | si | si | si | si | si | n.p. |
| 78 · Detective Conan: L'angelo ribelle dell'autostrada | 2026-12-07 | si | si | si | si | si | si | si | si | si |
| 79 · Quello che Resta di Noi | — | — | — | — | — | — | — | — | — | — |
| 80 · XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO” | 2026-12-07 | si | si | n.p. | n.p. | n.p. | n.p. | si | si | n.p. |
| 81 · Lolita | 2026-12-09 | si | si | si | si | si | si | si | si | n.p. |

Fuori dalla finestra di 7 date della UI: 79 (Quello che Resta di Noi). Non osservabile, non è un difetto.

## Metadati

Confronto per campo tra i 60 titoli pubblicati dalle fonti e i 48 film dell'API.
Il poster si giudica nella sezione successiva (HTTP + visivo): qui conta solo se la fonte lo pubblica.

| Campo | Giusto | Non pubblicato | Divergente |
|---|---|---|---|
| titolo | 46 | 0 | 11 |
| durata | 28 | 3 | 25 |
| regia | 37 | 11 | 8 |
| generi | 44 | 8 | 5 |
| anno | 36 | 9 | 10 |
| titolo_originale | 0 | 54 | 2 |
| trama | 52 | 5 | 0 |

Le divergenze sono le stesse del 2026-12-03 (schede editoriali diverse): fuori perimetro per la
decisione 1 del brief. Nessuna trama descrive un altro film. I 3 titoli che il confronto segnala
come «film non presente» sono forme di sala già chiuse da `display_title`: «HOME» (Esperia),
«Scrooge: Gli spiriti del Natale» e «Puella Magi Madoka Magica - Il risveglio di Walpurgis C.A.»
(UCI); il film canonico esiste, cambia solo la forma mostrata.

## Poster

| Voce | Valore |
|---|---|
| Film | 48 |
| URL distinti richiesti (una volta ciascuno) | 48 |
| HTTP 200 + `image/*` + byte > 0 | 48 |
| Rotti (4xx/5xx, non immagine, 0 byte) | 0 |
| Senza poster | 0 |

Il poster del film 57 è dello stesso film (verifica manuale del 2026-12-03): non è un finding.

## Doppioni

| Controllo | Candidati | Confermati | Falsi positivi |
|---|---|---|---|
| Coppie di schede film | 0 | 0 | 0 |
| Spettacoli ripetuti | 0 | 0 | — |
| Orari ripetuti in `times` | 0 | 0 | — |

## Schede sala

| Sala | Nome | Indirizzo | Sito | Telefono |
|---|---|---|---|---|
| cinema-astra-gubbio | ok | ok | ok | app senza telefono |
| cinema-esperia | n.p. | ok | ok | app senza telefono |
| cinema-monicelli | n.p. | ok | ok | app senza telefono |
| cinema-metropolis | n.p. | ok | ok | app senza telefono |
| cinema-nido-dell-aquila | n.p. | ok | ok | app senza telefono |
| cinema-sala-frau | ok | ok | ok | app senza telefono |
| cinema-teatro-astra-san-giustino | n.p. | n.p. | ok | n.p. |
| cinema-teatro-concordia | n.p. | ok | ok | app senza telefono |
| cinema-don-bosco | ok | ok | n.p. | app senza telefono |
| cinema-zenith | n.p. | ok | ok | app senza telefono |
| cinema-ridotto-assisi | n.p. | ok | ok | n.p. |
| cinema-sala-pegasus | ok | ok | ok | app senza telefono |
| politeama-lucioli | n.p. | ok | ok | app senza telefono |
| multisala-corso | ok | n.p. | ok | app senza telefono |
| multisala-politeama-clarici | ok | n.p. | ok | n.p. |
| multisala-supercinema-clarici | ok | n.p. | ok | n.p. |
| cinema-caporali | n.p. | ok | ok | app senza telefono |
| nuovo-cinema-carpine | n.p. | ok | ok | app senza telefono |
| nuovo-cinema-castello | n.p. | ok | ok | app senza telefono |
| cinema-melies | n.p. | ok | ok | app senza telefono |
| postmodernissimo | n.p. | ok | ok | n.p. |
| cinema-ed-lewis | n.p. | n.p. | n.p. | n.p. |
| sant-angelo-cinematografo | n.p. | ok | ok | app senza telefono |
| the-space-corciano | n.p. | ok | ok | n.p. |
| the-space-terni | n.p. | ok | ok | n.p. |
| uci-perugia | n.p. | n.p. | n.p. | n.p. |

Nessuna divergenza residua tra scheda sala e pagina ufficiale.

## Finding

Nessun delta confermato in A e in B è imputabile al codice di questo ciclo. Restano due gruppi,
entrambi fuori dal perimetro della decisione 9.

### Nuovi finding (non presenti nel referto del 2026-12-03)

| Classe | Gravità | Sala | Data | Titolo | Orario | Prova |
|---|---|---|---|---|---|---|
| mancante | **P0** | cinema-melies | 2026-12-11 | XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO” | 15:00 | il sito pubblica la proiezione in prosa («venerdì 11 proiezioni ore 15.00 - 16.00 - 18.00 - 21.00»); l'API non la espone. Presente in A e in B. |
| mancante | **P0** | cinema-melies | 2026-12-11 | XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO” | 16:00 | idem, orario 16:00 |
| mancante | **P0** | cinema-melies | 2026-12-11 | XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO” | 18:00 | idem, orario 18:00 |
| mancante | **P0** | cinema-melies | 2026-12-11 | XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO” | 21:00 | idem, orario 21:00 |

È la stessa classe del P0 del 10/12: la scheda film del Melies annuncia i giorni in prosa, il
connettore legge solo i microdata (che oggi coprono fino a giovedì 10). Il 10/12 entra perché è
ormai nei microdata, l'11 no. Non si corregge in questo ciclo (decisione 9): voce in
[`problemi-aperti.md`](../problemi-aperti.md).

### Non valutabili in produzione (fonte indiretta)

| Voce | Valore |
|---|---|
| Forme di titolo del The Space assenti dall'API | 64 orari, 4 forme: «SHREK - 25MO ANNIVERSARIO», «ROCKY 4K - 50° ANNIVERSARIO», «I SWEAR - È PIÙ FORTE DI ME», «DUNE (RE-RELEASE)» |
| Orario extra del The Space | `the-space-corciano` 2026-12-04 22:40 «Buddy» |

Queste voci sono pubblicate dall'API ufficiale di The Space ma non da CineMap. In produzione l'API
ufficiale risponde **403** (Cloudflare sull'ASN del datacenter, voce in `problemi-aperti.md`) e il
ripiego CineMap pubblica il titolo canonico («Shrek», «Rocky», «Dune», «I Swear») e un palinsesto
diverso: da Fly quelle forme non sono raggiungibili. Con la fonte ufficiale leggibile il meccanismo
funziona, come dimostrano le **40 righe** di `display_title` dell'UCI e quella del Corciano per
«Kiki - Consegne a domicilio» (differenza di trattino che CineMap sì pubblica).

Nessun altro delta confermato: le tuple del sito e dell'API coincidono in 95 celle e nelle 72 celle
vuote da entrambi i lati.

## Limiti

- **D0 parziale**: la giornata di oggi è stata giudicata solo sugli orari successivi alle 10:26.
- **Drift check**: le due run distano 13.2 minuti (soglia 30); un cambiamento dopo la run B non è coperto.
- **The Space**: in produzione l'API ufficiale risponde 403 (Cloudflare) e i dati arrivano da
  CineMap; le lane di audit hanno letto l'API ufficiale, quindi il confronto è indiretto per la produzione.
- **Fonti mute**: Astra San Giustino (timeout/astrazioni.net), Ed Lewis (solo eventi comunali),
  Sant'Angelo (in allestimento): dichiarate, non valutabili.
- **App nativa** non pilotata: condivide la codebase con il web.
- **Metadati**: dove il sito pubblica solo una tagline la «trama» non è confrontabile parola per parola.

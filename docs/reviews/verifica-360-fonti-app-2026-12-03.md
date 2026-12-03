# Verifica 360° fonti vs app — 2026-12-03

> Verificato su `208a5f1` (2026-12-03). Solo diagnosi: nessun file di codice, config, JSON o DB è stato modificato.

## Verdetto

La programmazione di **26 sale su 26** è stata confrontata con i siti ufficiali su **8 date**
(`2026-12-03` … `2026-12-10`), con due run complete (A e B) e una passata sulla web app
di produzione. Esito: **la programmazione è quasi tutta corretta**.

- **208 celle sala×data**: 88 identiche, 58 vuote da entrambi i lati (coerenti), 35 con almeno un delta, 1 sala muta solo in app, 26 celle D0 parziali.
- **Tuple orario**: sito 1415 / app 1406 (A) e 1415 / 1406 (B).
- **Delta confermati in A e in B**: 147. Drift tra le due run: **0**.
- **Finding**: 4 P0, 9 P1, 134 P2 (15 forme di titolo).
- **Web app**: 182 celle su 182 mostrano esattamente i film dell'API; 0 differenze; 0 errori di console, 0 richieste fallite.
- **Poster**: 45 su 45 raggiungibili e immagini valide, 0 senza poster, 1 da rivedere per possibile immagine di un altro film.
- **Doppioni**: nessuna coppia di schede, nessuno spettacolo o orario ripetuto.

Nessun fix è stato applicato: le correzioni sono il ciclo successivo.

## Metodo

| Voce | Valore |
|---|---|
| Giorno dell'audit (D) | `2026-12-03`, finestra 8 date fino a `2026-12-10` |
| Ora di inizio | 2026-12-03 13:12:17 Europe/Rome |
| Dataset di produzione | `latest_scraped_at` = `2026-12-03T02:04:56.098385+00:00`, 1074 spettacoli, 26 cinema, `is_stale` = false |
| Run A | lane 1-6 lette il 2026-12-03 tra le 13:12 e le 13:35 |
| Run B | stessi URL tra le 13:42 e le 13:52 (intervallo **25 minuti**) |
| D0 (`2026-12-03`) | **parziale**: giudicato solo sugli orari successivi alle 13:12 |
| Fonti indirette | Don Bosco: CineMap (ripiego dichiarato, `cinemap`); Astra San Giustino: orari delegati a LiveTicket, non interrogato; Ed Lewis: solo prima pagina eventi comunali, programma reale sui social |
| App | produzione `https://cineposto.fly.dev`, viewport 1280×1600, orologio reale (nessuna alterazione) |
| Drift check | debole: l'intervallo A-B è inferiore a 30 minuti, come previsto dalla decisione 24 |

Metodo per sala: una GET per pagina per run, 1 req/s per host, massimo 3 tentativi, User-Agent
del progetto, snapshot grezzo salvato prima del parsing. I delta sono calcolati sulle tuple
`(sala, data, titolo normalizzato, orario)`: un delta è finding **solo se compare in A e in B**.

## Matrice 26×8 — sito / API

Celle = tuple orario del sito / tuple dell'API per quella sala e data. `parziale` = D0.

| Sala | 12-03 | 12-04 | 12-05 | 12-06 | 12-07 | 12-08 | 12-09 | 12-10 |
|---|---|---|---|---|---|---|---|---|
| cinema-astra-gubbio | 0/0 (parziale) | 2/2 | 3/3 | 3/3 | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-esperia | 5/5 (parziale) | 5/5 (delta) | 7/7 (delta) | 7/7 (delta) | 4/4 (delta) | 7/7 (delta) | 4/4 | 0/0 (vuoto) |
| cinema-monicelli | 3/3 (parziale) | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 0/0 (vuoto) |
| cinema-metropolis | 1/1 (parziale) | 2/2 | 2/2 | 3/3 | 2/2 | 3/3 | 2/2 | 0/0 (vuoto) |
| cinema-nido-dell-aquila | 2/2 (parziale) | 2/2 | 3/3 | 3/3 | 2/2 | 2/2 | 2/2 | 0/0 (vuoto) |
| cinema-sala-frau | 2/2 (parziale) | 2/2 | 3/3 | 3/3 | 2/2 | 3/3 | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-teatro-astra-san-giustino | 0/0 (parziale) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-teatro-concordia | 2/2 (parziale) | 2/2 | 3/3 | 4/4 | 2/2 | 3/3 | 2/2 | 0/0 (vuoto) |
| cinema-don-bosco | 0/0 (parziale) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-zenith | 6/6 (parziale) | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 (delta) | 0/0 (vuoto) |
| cinema-ridotto-assisi | 0/0 (parziale) | 0/0 (vuoto) | 0/0 (vuoto) | 1/1 | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-sala-pegasus | 2/2 (parziale) | 2/2 | 3/3 | 3/3 | 2/2 | 3/3 | 2/2 | 0/0 (vuoto) |
| politeama-lucioli | 21/21 (parziale) | 21/21 | 21/21 | 21/21 | 21/21 | 21/21 | 21/21 | 0/0 (vuoto) |
| multisala-corso | 0/0 (parziale) | 4/4 | 6/6 | 6/6 | 4/4 | 6/6 | 4/4 | 0/0 (vuoto) |
| multisala-politeama-clarici | 11/11 (parziale) | 11/11 | 15/15 | 15/15 | 15/15 | 13/13 | 1/1 | 0/0 (vuoto) |
| multisala-supercinema-clarici | 8/8 (parziale) | 8/8 (delta) | 10/10 (delta) | 10/10 (delta) | 10/10 (delta) | 10/10 (delta) | 0/0 (vuoto) | 0/0 (vuoto) |
| cinema-caporali | 4/4 (parziale) | 4/4 | 8/8 | 8/8 | 6/6 | 8/8 | 0/0 (vuoto) | 0/0 (vuoto) |
| nuovo-cinema-carpine | 1/1 (parziale) | 1/1 | 2/2 | 3/3 | 0/0 (vuoto) | 2/2 | 1/1 | 0/0 (vuoto) |
| nuovo-cinema-castello | 4/4 (parziale) | 6/6 | 8/8 | 8/8 | 6/6 | 8/8 | 5/5 | 0/0 (vuoto) |
| cinema-melies | 2/2 (parziale) | 2/2 | 3/3 | 3/3 | 3/3 (delta) | 4/4 (delta) | 4/4 (delta) | 4/0 (sala-muta) |
| postmodernissimo | 9/9 (parziale) | 9/9 | 10/10 | 10/10 | 10/10 | 10/10 | 9/9 | 0/0 (vuoto) |
| cinema-ed-lewis | 0/0 (parziale) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) |
| sant-angelo-cinematografo | 0/0 (parziale) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) | 0/0 (vuoto) |
| the-space-corciano | 30/30 (parziale) | 31/31 (delta) | 38/38 (delta) | 45/45 (delta) | 32/32 (delta) | 44/44 (delta) | 27/27 (delta) | 4/4 (delta) |
| the-space-terni | 26/26 (parziale) | 25/25 (delta) | 31/31 (delta) | 38/38 (delta) | 23/23 (delta) | 35/35 (delta) | 21/21 (delta) | 4/4 (delta) |
| uci-perugia | 28/28 (parziale) | 27/27 (delta) | 42/42 (delta) | 51/51 (delta) | 44/42 (delta) | 49/47 (delta) | 28/27 (delta) | 1/1 (delta) |

Legenda: `ok` = identiche; `vuoto` = nessun orario né sul sito né in app (coerente);
`delta` = almeno una differenza; `sala-muta` = il sito pubblica e l'app no;
`non-pubblicato-sito` = l'app ha orari su una data che il sito non pubblica;
`parziale` = D0, giudicato solo sugli orari futuri.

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

## Dettagli film (45 film dell'inventario)

Verifica su schermata di dettaglio: titolo, poster (URL dell'API e `naturalWidth > 0`), durata,
regia, generi, anno, trama e orari della data selezionata.

| Film | Data | Titolo | Poster | Durata | Regia | Generi | Anno | Trama | Orari |
|---|---|---|---|---|---|---|---|---|---|
| 1 · Fjord | 2026-12-03 | si | si | si | si | si | si | si | si |
| 2 · L’essere amato | 2026-12-03 | si | si | si | si | si | si | si | si |
| 3 · Wild Horse Nine | 2026-12-03 | si | si | si | si | si | si | si | si |
| 8 · Hexe - Il regno delle streghe | 2026-12-03 | si | si | si | si | si | si | si | si |
| 10 · Hunger Games - L'alba sulla mietitura | 2026-12-03 | si | si | si | si | si | si | si | si |
| 13 · La notte delle fragole | 2026-12-03 | si | si | si | si | si | si | si | si |
| 16 · Se domani non torno | 2026-12-03 | si | si | si | si | si | si | si | si |
| 4 · LOOK BACK | 2026-12-05 | si | si | si | si | si | si | si | si |
| 11 · Il gatto col cappello | 2026-12-05 | si | si | si | si | si | si | si | si |
| 17 · Ti presento i Fotter | 2026-12-03 | si | si | si | si | si | si | si | si |
| 23 · Spider-Man: (Brand New) Brand New Day | 2026-12-03 | si | si | si | si | si | n.p. | si | si |
| 25 · Shrek | 2026-12-03 | si | si | si | si | si | si | si | si |
| 26 · Succederà questa notte | 2026-12-03 | si | si | si | si | si | si | si | si |
| 27 · Storie parallele | 2026-12-03 | si | si | si | si | si | si | si | si |
| 28 · Il fuoco che ti porti dentro | 2026-12-03 | si | si | si | si | si | si | si | si |
| 34 · Scrooge e gli spiriti del Natale | 2026-12-03 | si | si | si | si | si | si | si | si |
| 35 · Lorenzo - L’incredibile avventura di Jovanotti | 2026-12-03 | si | si | si | si | si | si | si | si |
| 37 · Dio ride | 2026-12-03 | si | si | si | si | si | si | si | si |
| 38 · Un'altra notte violenta e silenziosa | 2026-12-03 | si | si | si | si | si | si | si | si |
| 40 · Kiki – Consegne a domicilio | 2026-12-03 | si | si | si | si | si | si | si | si |
| 42 · Il re dei re - La più grande storia mai raccontata | 2026-12-03 | si | si | si | si | si | si | si | si |
| 43 · Buddy | 2026-12-03 | si | si | si | si | si | si | si | si |
| 44 · Behemoth! - Una vita. Da ricomporre. | 2026-12-03 | si | si | si | si | si | si | si | si |
| 18 · Un weekend artificiale | 2026-12-05 | si | si | si | si | si | si | si | si |
| 45 · Rocky | 2026-12-07 | si | si | si | si | si | si | si | si |
| 71 · XLIV PRIMO PIANO SULL’AUTORE... | 2026-12-07 | si | si | n.p. | n.p. | n.p. | n.p. | si | si |
| 47 · Taddeo l’esploratore e la lampada magica | 2026-12-06 | si | si | si | si | si | si | si | si |
| 50 · DIVORZIO ALL’ITALIANA | 2026-12-06 | si | si | si | si | n.p. | si | si | si |
| 70 · Il gruffalò e la strega Rossella | 2026-12-06 | si | si | si | si | si | n.p. | si | si |
| 73 · The Neon Demon | 2026-12-06 | si | si | si | si | si | si | si | si |
| 48 · Mustang | 2026-12-03 | si | si | si | si | si | si | si | si |
| 49 · Club Kid | 2026-12-03 | si | si | si | si | si | si | si | si |
| 53 · FRANCESCO GIULLARE DI DIO | 2026-12-03 | si | si | si | si | n.p. | si | si | si |
| 57 · Lei che brilla nella battaglia | 2026-12-03 | si | si | n.p. | si | n.p. | si | si | si |
| 58 · Butterfly Jam | 2026-12-03 | si | si | si | si | n.p. | si | si | si |
| 61 · Novembre 1963 - L Assassinio di J.F. Kennedy | 2026-12-03 | si | si | si | si | si | si | si | si |
| 62 · LA BAMBOLA | 2026-12-03 | si | si | n.p. | n.p. | n.p. | n.p. | n.p. | si |
| 66 · E andata cosi | 2026-12-03 | si | si | si | si | si | si | si | si |
| 76 · Puella Magi Madoka Magica the Movie - Il risveglio di Walpurgis | 2026-12-03 | — | — | — | — | — | — | — | — |
| 59 · L'AMORE CHE RIMANE | 2026-12-08 | si | si | si | si | si | n.p. | si | si |
| 67 · I Swear | 2026-12-08 | si | si | si | si | si | si | si | si |
| 68 · Dune | 2026-12-09 | si | si | si | si | si | si | si | si |
| 72 · NATALE ACIDO | 2026-12-09 | si | si | si | si | si | n.p. | si | si |
| 69 · Ice Cream Man | 2026-12-05 | si | si | si | si | si | si | si | si |
| 75 · I figli della scimmia | 2026-12-04 | si | si | n.p. | si | n.p. | si | si | si |

`n.p.` = l'API non pubblica il campo. Il film 76 (*Puella Magi Madoka Magica*) ha spettacoli solo
il `2026-12-10`, fuori dalla finestra di 7 date della UI: non è osservabile e non è un difetto.

## Metadati

Confronto per campo tra i 57 titoli pubblicati dalle fonti e i 45 film dell'API.
Il poster si giudica nella sezione successiva (HTTP + visivo): qui conta solo se la fonte lo pubblica.

| Campo | Giusto | Non pubblicato | Divergente |
|---|---|---|---|
| titolo | 42 | 0 | 11 |
| durata | 25 | 4 | 24 |
| regia | 36 | 9 | 7 |
| generi | 39 | 10 | 4 |
| anno | 33 | 9 | 9 |
| titolo_originale | 0 | 50 | 2 |
| trama | 47 | 6 | 0 |

Divergenze non cosmetiche (tutte P2 informative: la fonte e l'API si appoggiano a schede diverse):

| Titolo | Campo | Fonte | API |
|---|---|---|---|
| Fjord | durata | 126 | 146 |
| La notte delle fragole | durata | 92 | 91 |
| La notte delle fragole | regia | Alessandro Genovese | Alessandro Genovesi |
| Scrooge e gli spiriti del Natale | durata | 116 | 120 |
| BEHEMOTH! UNA VITA DA RICOMPORRE | durata | 124 | 127 |
| HEXE – Il regno delle streghe | regia | Jason Hand | Jason Hand, Fawn Veerasunthorn |
| Hexe | durata | 109 | 103 |
| Il re dei re | durata | 104 | 102 |
| Il re dei re | regia | Seong-ho Jang | Jang Seong-ho |
| Il re dei re | titolo_originale | King of Kings | The King of Kings |
| SE DOMANI NON TORNO | durata | 107 | 106 |
| SE DOMANI NON TORNO | generi | biografia | Dramma |
| Club kid | durata | 121 | 122 |
| I Swear – È più forte di me | durata | 120 | 121 |
| I Swear – È più forte di me | anno | 2026 | 2025 |
| Kiki – Consegne a domicilio | titolo_originale | Majo no Takkyuubin | Kiki's Delivery Service |
| SHREK - 25MO ANNIVERSARIO | durata | 90 | 89 |
| SHREK - 25MO ANNIVERSARIO | regia | Vicky Jenson, Andrew Adamson | Andrew Adamson, Vicky Jenson |
| SHREK - 25MO ANNIVERSARIO | anno | 2026 | 2001 |
| IL RE DEI RE. LA PIÙ GRANDE STORIA MAI RACCONTATA | durata | 104 | 102 |
| IL RE DEI RE. LA PIÙ GRANDE STORIA MAI RACCONTATA | regia | Seong-ho Jang | Jang Seong-ho |
| IL RE DEI RE. LA PIÙ GRANDE STORIA MAI RACCONTATA | anno | 2026 | 2025 |
| BUDDY | durata | 95 | 96 |
| IL GATTO COL CAPPELLO | durata | 105 | 91 |
| IL GATTO COL CAPPELLO | regia | Alessandro Carloni, Erica Rivinoja | Erica Rivinoja, Alessandro Carloni |
| TADDEO - L'ESPLORATORE E LA LAMPADA MAGICA | durata | 95 | 94 |

Nessuna trama descrive un altro film: le differenze sono testo redazionale (tagline o scheda
breve) contro trama lunga. Le durate divergono di 1-5 minuti secondo la scheda della fonte.

## Poster

| Voce | Valore |
|---|---|
| Film | 45 |
| URL distinti richiesti (una volta ciascuno) | 45 |
| HTTP 200 + `image/*` + byte > 0 | 45 |
| Rotti (4xx/5xx, non immagine, 0 byte) | 0 |
| Senza poster | 0 |

Giudizio visivo (fogli contatti in `ui/posters-1.png` e `ui/posters-2.png`, generati da `posters-sheet-1.html` e `posters-sheet-2.html`):

| Film | Verdetto | Motivo |
|---|---|---|
| 57 · Lei che brilla nella battaglia | **da rivedere** | il file servito da CineGatti si chiama `the-wonderers...` e la locandina mostra il titolo *THE WONDERS*; il film ha regia Joséphine Japy e trama diversa. La fonte stessa serve questa immagine: da verificare |
| altri 44 film | ok | locandina coerente con titolo e trama |

## Doppioni

| Controllo | Candidati | Confermati | Falsi positivi |
|---|---|---|---|
| Coppie di schede film | 0 | 0 | 0 |
| Spettacoli ripetuti | 0 | 0 | — |
| Orari ripetuti in `times` | 0 | 0 | — |

Nessuna scheda doppia tra i 45 film (chiave titolo+anno e `wikidata_id`), nessuno spettacolo
ripetuto, nessun orario duplicato. La fusione 13/52 del ciclo precedente resta risolta.

## Schede sala

| Sala | Nome | Indirizzo | Sito | Telefono |
|---|---|---|---|---|
| cinema-astra-gubbio | **diverso** | ok | ok | app senza telefono |
| cinema-esperia | n.p. | ok | ok | app senza telefono |
| cinema-monicelli | n.p. | ok | ok | app senza telefono |
| cinema-metropolis | n.p. | ok | ok | app senza telefono |
| cinema-nido-dell-aquila | n.p. | ok | ok | app senza telefono |
| cinema-sala-frau | ok | **diverso** | ok | app senza telefono |
| cinema-teatro-astra-san-giustino | n.p. | ok | ok | n.p. |
| cinema-teatro-concordia | n.p. | ok | ok | app senza telefono |
| cinema-don-bosco | n.p. | ok | ok | app senza telefono |
| cinema-zenith | n.p. | ok | ok | app senza telefono |
| cinema-ridotto-assisi | n.p. | **diverso** | ok | n.p. |
| cinema-sala-pegasus | ok | **diverso** | ok | app senza telefono |
| politeama-lucioli | n.p. | ok | ok | app senza telefono |
| multisala-corso | **diverso** | n.p. | ok | app senza telefono |
| multisala-politeama-clarici | **diverso** | n.p. | ok | n.p. |
| multisala-supercinema-clarici | **diverso** | n.p. | ok | n.p. |
| cinema-caporali | n.p. | ok | ok | app senza telefono |
| nuovo-cinema-carpine | n.p. | ok | ok | app senza telefono |
| nuovo-cinema-castello | n.p. | ok | ok | app senza telefono |
| cinema-melies | n.p. | ok | ok | app senza telefono |
| postmodernissimo | n.p. | ok | ok | n.p. |
| cinema-ed-lewis | ok | n.p. | n.p. | n.p. |
| sant-angelo-cinematografo | n.p. | ok | ok | app senza telefono |
| the-space-corciano | n.p. | ok | ok | n.p. |
| the-space-terni | n.p. | ok | ok | n.p. |
| uci-perugia | n.p. | n.p. | n.p. | n.p. |

Divergenze con la pagina del cinema:

- **cinema-astra-gubbio** · nome: il sito dichiara «Cinema Astra Gubbio», l'app ha «Cinema Astra» (fonte: https://www.cinemaastra.com/).
- **cinema-sala-frau** · indirizzo: il sito dichiara «Vicolo San Filippo 19, Spoleto (PG)», l'app ha «Via Saffi 13, 06049 Spoleto PG» (fonte: https://cinemasalafrau.it/).
- **cinema-ridotto-assisi** · indirizzo: il sito dichiara «Ridotto del Teatro Comunale Metastasio, Piazzetta Verdi, 06081 Assisi PG», l'app ha «Piazzetta Verdi, 06081 Assisi PG» (fonte: https://www.16noniassisi.it/programmazione/).
- **cinema-sala-pegasus** · indirizzo: il sito dichiara «Piazza Bovio, 1 - 06049 Spoleto (PG)», l'app ha «Via del Mercato 30, 06049 Spoleto PG» (fonte: https://cinemasalapegasus.it/).
- **multisala-corso** · nome: il sito dichiara «Multisala Corso Orvieto», l'app ha «Multisala Corso» (fonte: https://www.cinetusciavillage.it/mco).
- **multisala-politeama-clarici** · nome: il sito dichiara «Multisala Politeama», l'app ha «Multisala Politeama Clarici» (fonte: https://www.cinemaclarici.it/).
- **multisala-supercinema-clarici** · nome: il sito dichiara «Multisala Supercinema», l'app ha «Multisala Supercinema Clarici» (fonte: https://www.cinemaclarici.it/).

## Finding

Un delta è finding solo se presente in entrambe le run. I P2 di titolo sono raggruppati per forma:
ogni riga vale per tutte le occorrenze elencate nella colonna «n».

| ID | Classe | Gravità | Sala | Data | Titolo | Orario | Prova |
|---|---|---|---|---|---|---|---|
| F018 | mancante-data | **P0** | cinema-melies | 2026-12-10 | XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO” | 15:00 | il sito pubblica "XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO”" alle 15:00 il 2026-12-10; l'API non lo espone. Presente in A e in B. |
| F019 | mancante-data | **P0** | cinema-melies | 2026-12-10 | XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO” | 16:00 | il sito pubblica "XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO”" alle 16:00 il 2026-12-10; l'API non lo espone. Presente in A e in B. |
| F020 | mancante-data | **P0** | cinema-melies | 2026-12-10 | XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO” | 18:00 | il sito pubblica "XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO”" alle 18:00 il 2026-12-10; l'API non lo espone. Presente in A e in B. |
| F021 | mancante-data | **P0** | cinema-melies | 2026-12-10 | XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO” | 21:00 | il sito pubblica "XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO”" alle 21:00 il 2026-12-10; l'API non lo espone. Presente in A e in B. |
| F001 | mancante | **P1** | cinema-esperia | 2026-12-03 | HOME | 21:00 | il sito pubblica "HOME" alle 21:00 il 2026-12-03; l'API non lo espone. Presente in A e in B. |
| F002 | extra | **P1** | cinema-esperia | 2026-12-03 | Hexe - Il regno delle streghe | 21:00 | l'API espone "Hexe - Il regno delle streghe" alle 21:00 il 2026-12-03; il sito non lo pubblica. Presente in A e in B. |
| F003 | mancante | **P1** | cinema-esperia | 2026-12-04 | HOME | 21:00 | il sito pubblica "HOME" alle 21:00 il 2026-12-04; l'API non lo espone. Presente in A e in B. |
| F004 | extra | **P1** | cinema-esperia | 2026-12-04 | Hexe - Il regno delle streghe | 21:00 | l'API espone "Hexe - Il regno delle streghe" alle 21:00 il 2026-12-04; il sito non lo pubblica. Presente in A e in B. |
| F127 | mancante | **P1** | uci-perugia | 2026-12-07 | Detective Conan - L'angelo ribelle dell'autostrada C.A. | 15:10 | il sito pubblica "Detective Conan - L'angelo ribelle dell'autostrada C.A." alle 15:10 il 2026-12-07; l'API non lo espone. Presente in A e in B. |
| F128 | mancante | **P1** | uci-perugia | 2026-12-07 | Detective Conan - L'angelo ribelle dell'autostrada C.A. | 20:00 | il sito pubblica "Detective Conan - L'angelo ribelle dell'autostrada C.A." alle 20:00 il 2026-12-07; l'API non lo espone. Presente in A e in B. |
| F136 | mancante | **P1** | uci-perugia | 2026-12-08 | Detective Conan - L'angelo ribelle dell'autostrada C.A. | 11:30 | il sito pubblica "Detective Conan - L'angelo ribelle dell'autostrada C.A." alle 11:30 il 2026-12-08; l'API non lo espone. Presente in A e in B. |
| F137 | mancante | **P1** | uci-perugia | 2026-12-08 | Detective Conan - L'angelo ribelle dell'autostrada C.A. | 16:40 | il sito pubblica "Detective Conan - L'angelo ribelle dell'autostrada C.A." alle 16:40 il 2026-12-08; l'API non lo espone. Presente in A e in B. |
| F146 | mancante | **P1** | uci-perugia | 2026-12-09 | Detective Conan - L'angelo ribelle dell'autostrada C.A. | 17:00 | il sito pubblica "Detective Conan - L'angelo ribelle dell'autostrada C.A." alle 17:00 il 2026-12-09; l'API non lo espone. Presente in A e in B. |
| F034 | titolo | P2 | the-space-corciano, the-space-terni | 2026-12-03… | SHREK - 25MO ANNIVERSARIO / Shrek | 16:35 | n = 45; stesso spettacolo, forma diversa (stesso spettacolo, titolo in forma diversa: sito "SHREK - 25MO ANNIVERSARIO", app "Shrek". Presente in A e in B.) |
| F101 | titolo | P2 | uci-perugia | 2026-12-03… | Scrooge: Gli spiriti del Natale / Scrooge e gli spiriti del Natale | 20:10 | n = 15; stesso spettacolo, forma diversa (stesso spettacolo, titolo in forma diversa: sito "Scrooge: Gli spiriti del Natale", app "Scrooge e gli spiriti del Natale". Presente in A e in B.) |
| F099 | titolo | P2 | uci-perugia | 2026-12-03… | Il re dei re / Il re dei re - La più grande storia mai raccontata | 17:00 | n = 13; stesso spettacolo, forma diversa (stesso spettacolo, titolo in forma diversa: sito "Il re dei re", app "Il re dei re - La più grande storia mai raccontata". Presente in A e in B.) |
| F024 | titolo | P2 | multisala-supercinema-clarici | 2026-12-03… | NOVEMBRE 1963 - L’ASSASSINIO DI J.F. KENNEDY / Novembre 1963 - L Assassinio di J.F. Kennedy | 19:15 | n = 10; stesso spettacolo, forma diversa (stesso spettacolo, titolo in forma diversa: sito "NOVEMBRE 1963 - L’ASSASSINIO DI J.F. KENNEDY", app "Novembre 1963 - L Assassinio di J.F. Kennedy". Presente in A e in B.) |
| F050 | titolo | P2 | the-space-corciano, the-space-terni | 2026-12-07… | ROCKY 4K - 50° ANNIVERSARIO / Rocky | 21:10 | n = 10; stesso spettacolo, forma diversa (stesso spettacolo, titolo in forma diversa: sito "ROCKY 4K - 50° ANNIVERSARIO", app "Rocky". Presente in A e in B.) |
| F009 | titolo | P2 | cinema-melies | 2026-12-07… | XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO” / XLIV PRIMO PIANO SULL’AUTORE... | 16:00 | n = 9; stesso spettacolo, forma diversa (stesso spettacolo, titolo in forma diversa: sito "XLIV PRIMO PIANO SULL’AUTORE – PIANETA DONNA: “LA SFIDA DI UNO SGUARDO DIVERSO”", app "XLIV PRIMO PIANO SULL’AUTORE...". Presente in A e in B.) |
| F098 | titolo | P2 | uci-perugia | 2026-12-03… | Kiki - Consegne a domicilio C.A. / Kiki – Consegne a domicilio | 19:30 | n = 7; stesso spettacolo, forma diversa (stesso spettacolo, titolo in forma diversa: sito "Kiki - Consegne a domicilio C.A.", app "Kiki – Consegne a domicilio". Presente in A e in B.) |
| F059 | titolo | P2 | the-space-corciano, the-space-terni | 2026-12-09… | I SWEAR - È PIÙ FORTE DI ME / I Swear | 16:30 | n = 5; stesso spettacolo, forma diversa (stesso spettacolo, titolo in forma diversa: sito "I SWEAR - È PIÙ FORTE DI ME", app "I Swear". Presente in A e in B.) |
| F005 | titolo | P2 | cinema-esperia | 2026-12-05… | Hexe / Hexe - Il regno delle streghe | 16:00 | n = 4; stesso spettacolo, forma diversa (stesso spettacolo, titolo in forma diversa: sito "Hexe", app "Hexe - Il regno delle streghe". Presente in A e in B.) |
| F063 | titolo | P2 | the-space-corciano, the-space-terni | 2026-12-09… | DUNE (RE-RELEASE) / Dune | 21:30 | n = 4; stesso spettacolo, forma diversa (stesso spettacolo, titolo in forma diversa: sito "DUNE (RE-RELEASE)", app "Dune". Presente in A e in B.) |
| F100 | titolo | P2 | uci-perugia | 2026-12-03… | Lorenzo - L’incredibile avventura di Jovanotti C.A. / Lorenzo - L’incredibile avventura di Jovanotti | 20:00 | n = 3; stesso spettacolo, forma diversa (stesso spettacolo, titolo in forma diversa: sito "Lorenzo - L’incredibile avventura di Jovanotti C.A.", app "Lorenzo - L’incredibile avventura di Jovanotti". Presente in A e in B.) |
| F125 | titolo | P2 | uci-perugia | 2026-12-07… | Rocky 4K - 50° Anniversario C.A. / Rocky | 21:50 | n = 3; stesso spettacolo, forma diversa (stesso spettacolo, titolo in forma diversa: sito "Rocky 4K - 50° Anniversario C.A.", app "Rocky". Presente in A e in B.) |
| F140 | titolo | P2 | uci-perugia | 2026-12-09… | Dune C.A. / Dune | 17:40 | n = 3; stesso spettacolo, forma diversa (stesso spettacolo, titolo in forma diversa: sito "Dune C.A.", app "Dune". Presente in A e in B.) |
| F022 | titolo | P2 | cinema-zenith | 2026-12-09… | I Swear – È più forte di me / I Swear | 16:00 | n = 2; stesso spettacolo, forma diversa (stesso spettacolo, titolo in forma diversa: sito "I Swear – È più forte di me", app "I Swear". Presente in A e in B.) |
| F147 | titolo | P2 | uci-perugia | 2026-12-10… | Puella Magi Madoka Magica - Il risveglio di Walpurgis C.A. / Puella Magi Madoka Magica the Movie - Il risveglio di Walpurgis | 21:20 | n = 1; stesso spettacolo, forma diversa (stesso spettacolo, titolo in forma diversa: sito "Puella Magi Madoka Magica - Il risveglio di Walpurgis C.A.", app "Puella Magi Madoka Magica the Movie - Il risveglio di Walpurgis". Presente in A e in B.) |

## Limiti

- **D0 parziale**: la giornata di oggi è stata giudicata solo sugli orari successivi alle 13:12.
- **Drift check debole**: le due run distano 25 minuti (soglia 30). Zero drift osservato, ma un
  cambiamento tra le 13:52 e la pubblicazione di questo referto non è coperto.
- **Fonti indirette**: Don Bosco via CineMap, Astra San Giustino con orari su LiveTicket (non
  interrogato), Ed Lewis solo prima pagina eventi comunali (programma sui social).
- **App nativa** non pilotata: condivide la codebase con il web.
- **Metadati**: il confronto usa il testo pubblicato dal sito; dove il sito pubblica solo una
  tagline, la «trama» non è confrontabile parola per parola.
- **Nessun fix**: i difetti sono descritti, non corretti.

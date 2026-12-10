# Registro nazionale delle sale cinematografiche

> Verificato su `main` (`1254f1f`) il `2026-12-09`. Dato versionato:
> `scraper/data/cinemas_master.json`. Le 26 sale dell'Umbria restano la base manuale con gli
> stessi slug; altre 4 sale sono coperte da connettori di piattaforma verificati dal censimento
> del `2026-12-09`; il resto del registro è classificato con uno stato esplicito. Il censimento
> ha letto una home per 50 sale, nessuna run completa sui siti.

## A cosa serve

Il registro è un file dati versionato, non un dizionario Python. Ogni voce ha `slug`, `name`,
`city`, `province`, `region`, `lat`, `lon`, `status` e `source`; i campi opzionali sono
`address`, `website`, `phone`, `chain`, `mic_id`, `osm_id`, `verified_at` e `note`. La chiave
`slug` è stabile: le 26 sale manuali la mantengono identica a `CINEMA_LOCATIONS`; le 4 sale di
piattaforma usano lo slug del registro, che è anche la chiave del connettore.
`mic_id` è un identificativo sintetico e stabile (hash dei campi MiC), non un codice
ministeriale: il PDF non ne espone uno.

Gli stati sono quattro: `covered` (connettore e run live), `pending` (sala nel registro, in
attesa di connettore), `excluded` (sala chiusa, con nota) e `seasonal` (arena o drive-in
all'aperto, fuori perimetro per la regola stagionale). Le fonti sono `manual` (le 26 sale),
`mic` (anagrafica MiC + coordinate OSM) e `osm` (solo OpenStreetMap). La copertura di una sala
di piattaforma è dichiarata in `scraper/scraper/tools/registry_data.py` → `PLATFORM_COVERED`:
la fonte anagrafica resta MiC/OSM, cambia solo lo stato.

## Fonti

| Fonte | URL | Licenza | Accesso | Cosa fornisce |
|---|---|---|---|---|
| MiC - DGCA, Elenco sale storiche attive (giugno 2026) | [https://cinema.cultura.gov.it/wp-content/uploads/2026/07/Elenco-Sale-Storiche-Attive_06-26.pdf](https://cinema.cultura.gov.it/wp-content/uploads/2026/07/Elenco-Sale-Storiche-Attive_06-26.pdf) | Documento pubblico della PA; la pagina non dichiara una licenza, riuso con attribuzione | 2026-12-08 | 980 righe, 977 uniche, 3 duplicati interni |
| OpenStreetMap / Overpass | [https://overpass-api.de/api/interpreter](https://overpass-api.de/api/interpreter) | ODbL 1.0 (OpenStreetMap contributors) | 2026-12-08 | 20 regioni, 1.465 elementi grezzi, 1.373 cinema con nome e coordinate |
| Tabella di supporto comuni (ISTAT/ANCI, comuni-json) | [https://raw.githubusercontent.com/matteocontrini/comuni-json/master/comuni.json](https://raw.githubusercontent.com/matteocontrini/comuni-json/master/comuni.json) | Dati ISTAT/ANCI; i CAP non sono garantiti | 2026-12-08 | 7904 comuni per comune -> provincia/regione e CAP -> provincia; non è una fonte di sale |

`dati.gov.it` non espone un dataset nazionale delle sale: la ricerca CKAN (`package_search`)
su "cinema" e "anagrafica sale" restituisce solo dataset locali o regionali. La fonte MiC
disponibile è quindi l'elenco DGCA delle sale storiche attive, aggiornato a giugno 2026. Il PDF
grezzo è in `scraper/data/raw/mic-sale-storiche-2026-06.pdf`; la tabella è stata estratta in
`scraper/data/raw/mic-sale-storiche-2026-06.csv` e il PDF resta la fonte. La tabella dei comuni
serve solo a normalizzare comune, provincia e CAP di MiC e OSM: le sale vengono da MiC e OSM.

## Metodo

1. **MiC**: l'elenco legale delle sale storiche attive viene letto dal CSV, normalizzato e
   deduplicato per nome, comune, provincia e regione.
2. **OSM**: una query per regione con `area["ISO3166-2"]`, una cache per regione in
   `scraper/data/raw/osm-<regione>.json`, nessun ciclo e nessun retry illimitato. Se la cache
   esiste, il comando non esce in rete.
3. **Fusione**: MiC e OSM si incontrano per nome normalizzato + **stesso comune**; non esiste
   un fallback per regione. Le 26 sale manuali assorbono la riga MiC e l'elemento OSM
   corrispondenti. Le sale OSM senza riga MiC entrano solo se hanno un comune e una provincia
   ricavabili da OSM, dalla tabella comuni o dal CAP; in ultima istanza si usa la sala
   georeferenziata più vicina entro 3 km per il comune e 15 km per la provincia, con una nota.
   Mai il nome di una sala MiC senza comune OSM. Le righe MiC il cui comune non appartiene
   alla regione dichiarata restano fuori e sono elencate in `meta.incoherent_mic`.
4. **Deduplica**: stesso nome normalizzato, stesso comune e distanza inferiore a 150 m. I casi
   dubbi restano `pending` con una nota.
5. **Verifica**: `python -m scraper.tools.ingest_cinemas --check` controlla schema, 20 regioni,
   30 coperte, coordinate, slug, id, distanze, città dentro la regione e `osm_id` MiC nella
   stessa città; rifiuta un registro sotto le 800 sale. Le verifiche manuali, come il Pavone
   chiuso, stanno in `ENTRY_OVERRIDES` con la data.
6. **Piattaforme**: le sale lette da un connettore di piattaforma verificato dal censimento
   sono promosse a `covered` da `PLATFORM_COVERED`, con `verified_at` e una nota che cita il
   connettore. Il reingest non le perde: se lo slug manca o lo stato non torna, `--check`
   esce 1.

## Numeri veri

| Regione | Totale | Coperte | In attesa | Escluse | Stagionali |
|---|---:|---:|---:|---:|---:|
| Valle d'Aosta | 1 | 0 | 1 | 0 | 0 |
| Piemonte | 61 | 0 | 61 | 0 | 0 |
| Lombardia | 140 | 2 | 135 | 2 | 1 |
| Trentino-Alto Adige | 9 | 0 | 9 | 0 | 0 |
| Veneto | 68 | 1 | 66 | 1 | 0 |
| Friuli-Venezia Giulia | 13 | 0 | 13 | 0 | 0 |
| Liguria | 33 | 0 | 32 | 0 | 1 |
| Emilia-Romagna | 100 | 0 | 97 | 0 | 3 |
| Toscana | 100 | 0 | 92 | 0 | 8 |
| Umbria | 28 | 26 | 0 | 2 | 0 |
| Marche | 34 | 0 | 33 | 0 | 1 |
| Lazio | 76 | 0 | 75 | 0 | 1 |
| Abruzzo | 23 | 0 | 22 | 0 | 1 |
| Molise | 1 | 0 | 1 | 0 | 0 |
| Campania | 48 | 0 | 46 | 2 | 0 |
| Puglia | 45 | 0 | 43 | 0 | 2 |
| Basilicata | 7 | 0 | 6 | 1 | 0 |
| Calabria | 14 | 0 | 14 | 0 | 0 |
| Sicilia | 40 | 0 | 39 | 0 | 1 |
| Sardegna | 8 | 1 | 7 | 0 | 0 |
| **Italia** | **849** | **30** | **792** | **8** | **19** |

I numeri sono quelli del JSON, non stime. `--check` confronta i conteggi e la tabella per
regione con le voci, quindi una modifica a mano che li lascia disallineati fa fallire il gate.
Le colonne `Escluse` e `Stagionali` sono incluse nel totale: una sala chiusa non si cancella,
si dichiara.

La rimozione dei match senza prova di città ha portato il registro da 1.141 a 849 sale.
Dei 416 match MiC persi: 337 avevano un OSM senza `addr:city`, 55 un OSM con città diversa,
2 sono match nella stessa città persi dal nuovo `name_score` e 22 sono voci che la vecchia
fusione contava come MiC ma che il nuovo registro non associa più (restano OSM-only o cambiano
slug). Tolte le 2 righe incoerenti, l'aumento di `unmatched_mic` è 414 (275 → 689); gli
elementi OSM senza un'ancora entro 3 km/15 km restano nel percorso deferred. La soglia di
accettazione è 800 sale (decisione del `2026-12-09`); l'obiettivo 1.000+ richiede una fonte
di geocoding dei comuni, in un ciclo successivo.

## Le 30 sale coperte

### Le 26 sale manuali dell'Umbria

| # | Slug | Sala | Comune | Provincia | OSM |
|---|---|---|---|---|---|
| 1 | `postmodernissimo` | PostModernissimo | Perugia | Perugia | node/3366294910 |
| 2 | `the-space-corciano` | The Space Cinema Corciano | Corciano | Perugia | node/1737773293 |
| 3 | `the-space-terni` | The Space Cinema Terni | Terni | Terni | way/86257887 |
| 4 | `uci-perugia` | UCI Cinemas Perugia | Perugia | Perugia | node/1514200378 |
| 5 | `cinema-zenith` | Cinema Zenith | Perugia | Perugia | node/1731560125 |
| 6 | `nuovo-cinema-castello` | Nuovo Cinema Castello | Città di Castello | Perugia | node/3833641114 |
| 7 | `cinema-teatro-concordia` | Cinema Teatro Concordia | Marsciano | Perugia | node/3227768173 |
| 8 | `cinema-metropolis` | Cinema Metropolis | Umbertide | Perugia | node/1664061614 |
| 9 | `cinema-esperia` | Cinema Esperia | Bastia Umbra | Perugia | — |
| 10 | `cinema-nido-dell-aquila` | Cinema Nido dell'Aquila | Todi | Perugia | — |
| 11 | `cinema-melies` | Nuovo Cinema Méliès | Perugia | Perugia | node/2494949679 |
| 12 | `sant-angelo-cinematografo` | Sant'Angelo Cinematografo | Perugia | Perugia | node/1728788965 |
| 13 | `multisala-politeama-clarici` | Multisala Politeama | Foligno | Perugia | node/5117036310 |
| 14 | `multisala-supercinema-clarici` | Multisala Supercinema | Foligno | Perugia | node/2616045820 |
| 15 | `cinema-astra-gubbio` | Cinema Astra Gubbio | Gubbio | Perugia | node/3154005232 |
| 16 | `cinema-caporali` | Nuovo Cinema Caporali | Castiglione del Lago | Perugia | node/6173256429 |
| 17 | `cinema-sala-frau` | Cinema Sala Frau | Spoleto | Perugia | node/4748438540 |
| 18 | `cinema-sala-pegasus` | Cinéma Sala Pegasus | Spoleto | Perugia | node/6722954603 |
| 19 | `cinema-monicelli` | Cinema Mario Monicelli | Narni | Terni | way/1282915872 |
| 20 | `cinema-don-bosco` | Cinema Teatro Don Bosco | Gualdo Tadino | Perugia | — |
| 21 | `multisala-corso` | Multisala Corso Orvieto | Orvieto | Terni | node/1449350664 |
| 22 | `politeama-lucioli` | Cityplex Politeama Lucioli | Terni | Terni | node/12409850301 |
| 23 | `nuovo-cinema-carpine` | Nuovo Cinema Carpine | Magione | Perugia | — |
| 24 | `cinema-teatro-astra-san-giustino` | Cinema Teatro Astra | San Giustino | Perugia | node/5203142521 |
| 25 | `cinema-ed-lewis` | Sala Cinema Ed Lewis | Montone | Perugia | node/13620289065 |
| 26 | `cinema-ridotto-assisi` | Cinema al Ridotto | Assisi | Perugia | — |

Tutte e 26 sono in Umbria, hanno `status: covered` e `source: manual`. Lo slug è la chiave
stabile già usata da database, API e documentazione; il test di regressione confronta nome,
città e coordinate a meno di 50 metri da `CINEMA_LOCATIONS`. Il dettaglio della ricognizione
umbra, con le esclusioni e le arene, resta in appendice.

### Le 4 sale di piattaforma

Verificate dal censimento del `2026-12-09` e coperte dal connettore Creaweb/Webtic. La fonte
anagrafica resta quella del registro (`osm` o `mic`); il connettore e la fixture sono la prova
della copertura.

| Slug | Sala | Comune | Regione | Connettore | Verificata |
|---|---|---|---|---|---|
| `cinema-moretto-brescia` | Cinema Moretto | Brescia | Lombardia | `RegnoDelCinemaConnector` | 2026-12-09 |
| `multisala-oz-brescia` | Multisala Oz | Brescia | Lombardia | `RegnoDelCinemaConnector` | 2026-12-09 |
| `notorious-cinemas-cagliari-cagliari` | Notorious Cinemas Cagliari | Cagliari | Sardegna | `NotoriousCinemasConnector` | 2026-12-09 |
| `notorious-cinemas-rovigo-rovigo` | Notorious Cinemas - Rovigo | Rovigo | Veneto | `NotoriousCinemasConnector` | 2026-12-09 |

Le altre sale della stessa piattaforma restano `pending`: lo schema di URL è identico, ma senza
una fixture non si dichiara coperta una sala. I dettagli e i limiti stanno in
[piattaforme.md](piattaforme.md) e nelle schede
[regnodelcinema.md](connettori/regnodelcinema.md) e [notorious.md](connettori/notorious.md).

## Da verificare

| Regione | Righe MiC senza coordinate | Elementi OSM senza comune/provincia |
|---|---:|---:|
| Valle d'Aosta | 1 | 7 |
| Piemonte | 61 | 45 |
| Lombardia | 109 | 82 |
| Trentino-Alto Adige | 8 | 25 |
| Veneto | 58 | 54 |
| Friuli-Venezia Giulia | 8 | 10 |
| Liguria | 43 | 26 |
| Emilia-Romagna | 79 | 39 |
| Toscana | 75 | 33 |
| Umbria | 2 | 1 |
| Marche | 20 | 10 |
| Lazio | 36 | 27 |
| Abruzzo | 2 | 1 |
| Molise | 1 | 3 |
| Campania | 32 | 24 |
| Puglia | 38 | 37 |
| Basilicata | 9 | 3 |
| Calabria | 21 | 18 |
| Sicilia | 77 | 67 |
| Sardegna | 9 | 12 |
| **Italia** | **689** | **524** |

Queste righe non entrano nel registro. Le righe MiC non hanno coordinate; gli elementi OSM
hanno coordinate ma non un comune/provincia ricavabile entro le soglie (3 km per il comune,
15 km per la provincia dalla sala georeferenziata più vicina). Non si inventa un'etichetta:
l'elenco completo è in `meta.unmatched_mic` e `meta.skipped_osm` del JSON, il dato grezzo resta
in `scraper/data/raw/`. Duplicati rimossi nella fusione: 5.

Due righe MiC hanno un comune che non appartiene alla regione dichiarata e non compaiono in
questa tabella: `Cinema Teatro al Duomo` (Rovigo, dichiarato in Trentino-Alto Adige) e `Lux`
(Borgosesia, dichiarato in Veneto). Il PDF giugno 2026 le riporta così; restano fuori dal
registro e sono in `meta.incoherent_mic` con la motivazione. Nessuna coordinata inventata.

## Regola di espansione

1. **Catene nazionali** (The Space, UCI e le altre catene con una fonte unica).
2. **Capoluoghi di provincia**.
3. **Resto dei comuni**.

Il registro è l'elenco di partenza; i connettori arrivano nel ciclo `v1-scraper-nazionale`. Le
arene restano fuori perimetro con la regola stagionale: lo scope si apre ogni anno almeno 30
giorni prima dell'apertura della stagione e si chiude a settembre.

---

# Umbria — dettaglio della ricognizione 2026-12-01

> Questa parte è il verbale della ricognizione umbra che ha portato alle 26 sale umbre coperte.
> Resta come prova delle esclusioni e delle arene; il registro nazionale sopra è la fonte di
> verità per le sale e i conteggi.

## Perimetro

Due categorie, una regola per ciascuna.

**1. Sale permanenti — in perimetro.** Esercizi cinematografici attivi durante l'anno: cinema,
multisala e cine-teatri, compresi quelli che programmano a rassegne invece che tutti i giorni
(il **Cinema al Ridotto** di Assisi fa due o tre serate a settimana). Sono le sale della tabella
successiva. Criterio d'ingresso: una **fonte leggibile** — sito ufficiale, oppure ripiego
CineMap dichiarato con la prova che il sito ufficiale manca o non è leggibile.

**2. Arene, rassegne e luoghi occasionali — fuori perimetro.** Proiezioni che esistono solo
dentro una stagione: arene estive, festival, rassegne itineranti, cineforum senza calendario
pubblicato. **Regola stagionale**: lo scope dedicato alle arene si apre ogni anno almeno
**30 giorni prima dell'apertura** della stagione (aprile-maggio, per le arene che partono a
giugno) e si chiude a settembre; fino ad allora non si scrive codice per queste voci. Le arene
note sono 12 e stanno nella tabella «Confronto fra l'unione delle fonti e il registro»; i
comuni con sole arene o rassegne sono segnati nella tabella della spunta.

**3. Voci non implementabili — fuori perimetro con prova.** Sale chiuse o senza alcuna fonte
leggibile: restano documentate con URL tentati e data in
[«Voci non implementabili — esito definitivo»](#voci-non-implementabili--esito-definitivo-2026-12-01),
senza connettore e senza fonte social fragile.

## Riepilogo

| Metrica | Valore |
|---|---|
| Comuni dell'Umbria | 92 |
| Comuni con almeno una sala permanente | 19 |
| Comuni senza sala permanente | 73 |
| **Sale permanenti nel perimetro** | **26** |
| Sale implementate | 26 |
| Sale in implementazione | 0 |
| Voci non implementabili con prova | 3 (Cascia, Impero di Norcia, Eden) |
| Voci chiuse perché non sono una sala | 1 (Palazzo del Monte Frumentario) |
| Sale escluse con motivazione | 11 |
| Arene e rassegne note, fuori perimetro | 12 |

Le 26 sale del perimetro sono le 23 schede permanenti di CineMap, il **Cinema Teatro Astra di
San Giustino** (attivo dal dicembre 2023, assente da CineMap), la **Sala Cinema Ed Lewis** di
Montone (senza sito proprio) e il **Cinema al Ridotto** di Assisi, entrato il 2026-12-01 con il
sito ufficiale `16noniassisi.it`. Ed Lewis resta 🟠: la sala è nel perimetro, la sua fonte è
fragile e il debito è rimandato a un piano dedicato.

### Gate V — run live del 2026-12-01

Una sola run completa, autorizzata dal piano: **26 cinema, 53 film attivi, 506 spettacoli, 0
errori**, `validate_output.py` senza errori critici (3 avvisi di poster mancante),
`healthcheck.py` con tutti i 25 endpoint a `200`. Hanno prodotto film 19 sale su 26. Le sette
senza film nella finestra 01–08/12 sono casi legittimi, non fonti rotte:

| Sala | Esito della run | Perché |
|---|---|---|
| Cinema Astra (Gubbio) | 0 film | La homepage mostra un'altra settimana: nessuna data dentro 01–08/12 |
| Sant'Angelo Cinematografo | 0 film | Stessa piattaforma del Méliès, nessun evento pubblicato questa settimana |
| Cinema Teatro Don Bosco | 0 film | CineMap non ha eventi per la sala |
| Nuovo Cinema Carpine | 0 film | La pagina ufficiale CineGatti segna «IN ALLESTIMENTO» dal 1 al 7 dicembre: nessun orario pubblicato |
| Cinema Teatro Astra (San Giustino) | 0 film | La view della pagina `Programmazione` è vuota |
| Cinema Sala Frau | 0 film | La categoria `in-programmazione` ha solo un post del marzo 2025: nessuna settimana pubblicata |
| Sala Cinema Ed Lewis | 0 film | Il programma esce sui social, non sull'elenco eventi comunale |

Questi sette esiti sono «fonte verificata, nessuna programmazione osservata (01/12/2026)»: il
connettore è pronto e riprenderà i dati alla prima settimana pubblicata. Nel run non è stato
scritto `errors.json`: zero errori di scraping.

### Canarino delle fonti — 2026-12-05

Il canarino copre **26/26 sale** per la struttura: ogni voce di `CANARY_SOURCES` ha il marcatore
del contenitore o dell'ancora che il parser usa. Il conteggio atteso dalle fixture copre **24/26
sale**; restano a solo marcatore **PostModernissimo** e **UCI**, che non hanno una fixture nel
repository (decisione 16, nessuna GET nuova). Il livello live (`make canary`) distingue «sano»,
«struttura rotta», «mute da N giorni» e «non valutabile»; una sala `occasionale` (Astra San
Giustino, Ed Lewis, Ridotto Assisi, Sala Frau e, dal canarino live del 2026-12-05, Sant'Angelo) non
produce falsi allarmi di silenzio. Dettaglio
del funzionamento in [architecture.md](architecture.md#helpers-condivisi).

### Sale a zero dopo la run del 2026-12-05

La run live del `2026-12-05` (48 film attivi, 0 rimossi, 0 errori, 705 showings locali su 8 date,
`validate_output.py` verde con 48/48 sale con showing, poster e descrizione) lascia a zero tre
sale: `cinema-teatro-astra-san-giustino`, `sant-angelo-cinematografo` e `cinema-ed-lewis`. Sono le
stesse tre a zero della baseline di produzione del `2026-12-05` (1.129 showings, `is_stale=false`,
26 fonti). Sono esiti legittimi, non fonti rotte: Astra San Giustino è `occasionale` e la
programmazione corrente è vuota (l'archivio si ferma al 2025), Sant'Angelo ha la settimana vuota
sulla piattaforma CineGatti ed è passata a `occasionale` dopo il canarino live dello stesso giorno, Ed Lewis espone eventi comunali fuori dalla finestra o oltre il tetto
di 5 pagine/30 eventi. **Nessuna sala `settimanale` è a zero** e le altre 23 fonti su 26 sono
fresche.

## Metodo

1. **Elenco sale**: unione di fonti pubbliche incrociate — CineMap (sitemap e schede),
   [ANEC Umbria](https://www.umbriacinema.it/) (sale associate), elenco MiC delle sale
   storiche attive, decreti MiC del Piano per il potenziamento del circuito delle sale,
   ricerche web per le voci incerte. **OpenStreetMap/Overpass** è stato interrogato il
   `2026-12-01` via mirror `maps.mail.ru` (47 elementi `amenity=cinema`, 25 in Umbria); le
   istanze ufficiali restano in errore.
2. **Elenco comuni**: 92 comuni (59 in provincia di Perugia, 33 in provincia di Terni),
   elenco amministrativo verificato il 2026-12-01. La query OSM del 2026-12-01 copre solo
   `amenity=cinema`: i confini `admin_level=8` non sono stati riletti, quindi la ripartizione
   resta quella ufficiale dei comuni umbri, non un dato OSM.
3. **Verifica per ogni sala**: raggiungibilità del sito, `robots.txt`, tipo di fonte (HTML,
   microdata schema.org, JSON-LD, API), sempre con lo User-Agent identificabile del progetto:
   `CinePosto/1.0 (+https://github.com/Jysek/CinePosto; 55837328+Jysek@users.noreply.github.com)`.
4. **Nessuno scraping ripetuto**: una GET per pagina per la ricognizione e per le fixture;
   1 req/s per host; nessun ciclo.

### Fonti consultate nella ricognizione del 2026-12-01

| Fonte | URL consultato | Esito | Sale viste in Umbria |
|---|---|---|---|
| CineMap, sitemap | `https://www.cinemap.it/sitemap.xml` | `200`, 1.793.092 byte, 9.885 URL di cui 1.204 schede cinema | 26 schede in Umbria |
| CineMap, schede cinema | le 26 schede `/cinema/` dei comuni umbri | `200` su 26, tutte con JSON-LD `MovieTheater` | 23 permanenti + 3 arene estive |
| ANEC Umbria, sale associate | `https://www.umbriacinema.it/sale-sitemap.xml` | `200`, 9.274 byte, 26 schede | 15 permanenti + 11 arene e rassegne |
| MiC, elenco sale storiche attive (giugno 2026, pubblicato il 15/07/2026) | `https://cinema.cultura.gov.it/wp-content/uploads/2026/07/Elenco-Sale-Storiche-Attive_06-26.pdf` | `200`, 19 pagine | 21 righe marcate `11-UMBRIA`: 19 permanenti (tutte in registro) + 2 arene |
| MiC, Piano potenziamento sale, anno 2024 linee A-D (D.D. 336, 337, 510, 1491 del 2026) | 4 PDF degli allegati "Elenco beneficiari" | `200` | 0 beneficiari in Umbria |
| MiC, Piano potenziamento sale, anno 2025 linea E (D.D. 3375 del 6/11/2026) | 1 PDF | `200` | 0 beneficiari in Umbria |
| OpenStreetMap/Overpass | `https://maps.mail.ru/osm/tools/overpass/api/interpreter` (mirror VK Maps) | `200`, 12.565 byte, ~8,9 s (1 tentativo) | 47 elementi `amenity=cinema`, 25 in Umbria; le istanze ufficiali restano in errore |

Note sulle fonti:

- Il PDF MiC delle sale storiche, edizione **giugno 2026** (19 pagine), elenca **21 righe
  `11-UMBRIA`**: **19 sale permanenti**, tutte già nel registro (Esperia, Caporali, Castello,
  Clarici ×2, Don Bosco, Astra Gubbio, Concordia, Méliès, Sant'Angelo, PostModernissimo,
  Zenith, Frau, Pegasus, Nido dell'Aquila, Metropolis, Monicelli, Multisala Corso, Cityplex
  Politeama), e **2 arene** — Arena estiva Giardini del Frontone (Perugia) e Piattaforma
  (Umbertide) — fuori perimetro per la regola stagionale.
- L'edizione precedente (6° aggiornamento, 3/11/2025) è superata. Il vecchio elenco marcava
  `11-UMBRIA` **Arena Santo Janni — Formia (Latina)**: era un errore di classificazione del
  registro ministeriale, e il PDF di giugno 2026 lo corregge in **`12-LAZIO`**. La sala non è
  mai entrata nel perimetro.
- L'elenco è delle sale **storiche**: non comprende i multiplex UCI e The Space né le sale
  Astra di San Giustino, Ed Lewis di Montone e Ridotto di Assisi, che restano documentate da
  altre fonti.
- I decreti del Piano potenziamento non elencano alcuna sala umbra tra i beneficiari:
  nessuna sala nuova arriva da lì.
- CineMap elenca 23 schede permanenti in Umbria: le stesse 23 del registro. Astra di San
  Giustino e Ed Lewis di Montone non hanno scheda CineMap, come già documentato.

### Confronto fra l'unione delle fonti e il registro

L'unione delle fonti commerciali e istituzionali produce **25 sale permanenti** (tutte già nel
registro) e **12 arene o occasioni stagionali** (fuori perimetro). Nessuna sala del registro
scompare dalle fonti. La sala nuova di questo ciclo non arriva da qui: è la **spunta dei comuni**
che trova il Cinema al Ridotto di Assisi, assente da CineMap, ANEC e MiC.

| Voce dell'unione | Comune | Fonti | Stato |
|---|---|---|---|
| Le 25 sale permanenti del registro | 18 comuni | CineMap (23), ANEC (15), MiC storiche (19) | implementate, righe 1-25 della tabella |
| Cinema al Ridotto | Assisi | sito ufficiale `16noniassisi.it` (fuori da CineMap/ANEC/MiC) | implementato, riga 26 della tabella |
| Roccacinema | Castiglione del Lago | CineMap, ANEC | arena estiva del Caporali, fuori perimetro |
| Frontone Cinema all'aperto | Perugia | CineMap, ANEC | arena estiva, fuori perimetro |
| Méliès en plein air | Perugia | CineMap | arena estiva, fuori perimetro |
| Arena Perugia (itinerante: Pila, Ponte S. Giovanni, S. Martino in Campo, Ponte Pattoli, Pian di Massiano, Monteluce) | Perugia | ANEC | arena estiva dei quattro cinema cittadini, fuori perimetro |
| Il Cinema in Giardino | Marsciano | ANEC | arena estiva del Concordia, fuori perimetro |
| Cinema in Piattaforma | Umbertide | ANEC, CineMap (scheda Metropolis) | arena estiva del Metropolis, fuori perimetro |
| Spazio Collicola | Spoleto | ANEC | "cinema e spettacoli in cortile", fuori perimetro |
| Cinema con vista (Ninfeo di Villa Fabri) | Trevi | ANEC | rassegna estiva, fuori perimetro |
| Cinelido Esperia | Bastia Umbra | ANEC | arena estiva dell'Esperia, fuori perimetro |
| Arena del Nido dell'Aquila | Todi | ANEC | arena estiva, fuori perimetro |
| Arena Supercinema | Foligno | ANEC | arena estiva del Clarici, fuori perimetro |
| Nuova Arena Castello | Città di Castello | ANEC | arena estiva del Castello, fuori perimetro |

## Doppio check 2026-12-01

Verifica indipendente dell'inventario delle sale umbre condotta il **2026-12-01** sulle fonti
del ciclo — CineMap, ANEC, MiC giugno 2026 e OSM. Per ogni fonte si registrano URL, data,
esito HTTP e sale viste in Umbria.

| Fonte | URL | Data | Esito HTTP | Sale viste in Umbria | Note |
|---|---|---|---|---|---|
| CineMap, sitemap e schede cinema | `https://www.cinemap.it/sitemap.xml` | `2026-12-01` | `200`, 1.793.092 byte | 26 schede `/cinema/` (23 permanenti + 3 arene) | 9.885 URL `<loc>` totali, di cui 1.204 schede cinema; una GET per pagina con l'UA del progetto. Le 23 permanenti coincidono con 23 delle 26 sale del registro; le 3 del registro senza scheda CineMap sono Astra di San Giustino, Ed Lewis di Montone e Cinema al Ridotto di Assisi. Le 3 arene (Roccacinema, Frontone, Méliès en plein air) sono fuori perimetro. Tutte e 26 le schede umbre hanno risposto `200` con JSON-LD `MovieTheater`. |
| ANEC Umbria, sitemap sale | `https://www.umbriacinema.it/sale-sitemap.xml` | `2026-12-01` | `200`, 9.274 byte | 26 schede (15 permanenti + 11 arene e rassegne) | 27 `<loc>`: 1 indice `/sale/` + 26 schede sala; una GET con l'UA del progetto. Le 11 arene e rassegne stagionali restano fuori perimetro. |
| MiC, elenco sale storiche attive giugno 2026 | `https://cinema.cultura.gov.it/wp-content/uploads/2026/07/Elenco-Sale-Storiche-Attive_06-26.pdf` | `2026-12-01` | `200`, 478.931 byte | 21 righe `11-UMBRIA` (19 permanenti + 2 arene) | 19 pagine, pubblicato il 15/07/2026. Le 19 permanenti sono tutte già nel registro; le 2 arene (Arena estiva Giardini del Frontone a Perugia, Piattaforma di Umbertide) sono fuori perimetro. |
| OpenStreetMap/Overpass | `https://maps.mail.ru/osm/tools/overpass/api/interpreter` (mirror VK Maps) | `2026-12-01` | `200`, 12.565 byte, ~8,9 s | 47 elementi (25 in Umbria) | 1 tentativo su un massimo di due. Query nodi+way+relation `amenity=cinema` nel bbox `(42.3,11.8,43.7,13.3)`; fallback `overpass-api.de` non usato perché le istanze ufficiali restano in errore. |

### OSM/Overpass — 2026-12-01

Endpoint `https://maps.mail.ru/osm/tools/overpass/api/interpreter` (mirror VK Maps), **1
tentativo** su un massimo di due, con lo User-Agent del progetto. Bbox `(42.3,11.8,43.7,13.3)`,
il rettangolo che contiene l'Umbria.

```text
[out:json][timeout:90];
(node["amenity"="cinema"](42.3,11.8,43.7,13.3);
way["amenity"="cinema"](42.3,11.8,43.7,13.3);
relation["amenity"="cinema"](42.3,11.8,43.7,13.3););
out center tags;
```

Esito: `200`, 12.565 byte, ~8,9 secondi, **47 elementi** `node`/`way`/`relation` taggati
`amenity=cinema`, di cui **25 in Umbria**. Le istanze ufficiali restano in errore lo stesso
giorno (`overpass-api.de` 406/timeout, `z.overpass-api.de` 502, `overpass.private.coffee`
timeout): il fallback non è stato necessario.

**Riconciliazione con il registro.** I **25 elementi umbri** sono **24 cinema** — 21 righe del
registro, più il Pavone (escluso), la sala multimediale di Cascia e il Cinema Eden (non
implementabili) — e **1 arena** taggata `open_air=yes`, l'arena estiva del Caporali
(**Roccacinema**). Gli altri **22 elementi** dei 47 ricadono fuori dall'Umbria (Marche, Lazio,
Toscana) e non entrano nella tabella.

- Le **5 sale del registro assenti da OSM** sono l'**Esperia** di Bastia Umbra (riga 9), il
  **Nido dell'Aquila** di Todi (riga 10), il **Don Bosco** di Gualdo Tadino (riga 20), il
  **Carpine** di Magione (riga 23) e il **Ridotto** di Assisi (riga 26).
- La voce OSM «Cinema Corso» di Orvieto è la **Multisala Corso** (riga 21 del registro).
- **Nessun candidato nuovo** e nessun elemento resta «da verificare». La presenza in OSM non
  prova che una sala sia attiva: Pavone, Eden e Cascia sono taggate ma chiuse o non attive.
- Nota di conteggio: il [`plan-brief.md`](../../briefs/_archivio/copertura-verifica-osm/plan-brief.md)
  parla di «24 elementi umbri»; sono i **24 cinema**, il venticinquesimo elemento è l'arena
  `open_air`.

| Elemento OSM | Nome OSM | Comune | Esito | Riga del registro / nota |
|---|---|---|---|---|
| `node 3366294910` | PostModernissimo | Perugia | registro | riga 1 |
| `node 1737773293` | The Space Cinema | Corciano | registro | riga 2 |
| `node 1514200378` | UCI Cinemas | Perugia | registro | riga 3 |
| `node 1731560125` | Zenith | Perugia | registro | riga 4 |
| `node 3833641114` | Nuovo Cinema Castello | Città di Castello | registro | riga 5 |
| `node 3227768173` | Cinema Concordia | Marsciano | registro | riga 6 |
| `node 1664061614` | Metropolis cinema | Umbertide | registro | riga 7 |
| `way 86257887` | The Space Cinema | Terni | registro | riga 8 |
| `node 2494949679` | Nuovo Cinema Méliès | Perugia | registro | riga 11 |
| `node 1728788965` | Sant'Angelo Cinematografo Teatro | Perugia | registro | riga 12 |
| `node 5117036310` | Multisala Politeama Clarici | Foligno | registro | riga 13 |
| `node 2616045820` | Multisala Supercinema Clarici | Foligno | registro | riga 14 |
| `node 3154005232` | Cinema Astra | Gubbio | registro | riga 15 |
| `node 6173256429` | Cinema Teatro Cesare Caporali | Castiglione del Lago | registro | riga 16 |
| `node 4748438540` | Sala Frau | Spoleto | registro | riga 17 |
| `node 6722954603` | Sala Pegasus | Spoleto | registro | riga 18 |
| `way 1282915872` | Mario Monicelli | Narni | registro | riga 19 |
| `node 1449350664` | Cinema Corso | Orvieto | registro | riga 21 — è la **Multisala Corso** |
| `node 12409850301` | Cityplex Politeama Lucioli | Terni | registro | riga 22 |
| `node 5203142521` | Cinema Teatro Astra | San Giustino | registro | riga 24 |
| `node 13620289065` | Cinema Ed Lewis | Montone | registro | riga 25 |
| `node 1942098827` | Cinema Pavone | Perugia | escluso | attività cinematografica cessata; la presenza in OSM non prova che sia attivo |
| `node 6899472873` | Sala multimediale | Cascia | non implementabile | cantiere; vedi voce chiusa |
| `node 1480423640` | Cinema Eden | Città di Castello | non implementabile | nessuna fonte leggibile; tag OSM non prova attività |
| `way 952021179` | (senza nome, `open_air=yes`) | Castiglione del Lago | arena, fuori perimetro | arena estiva del Caporali, **Roccacinema** (ANEC) |

### Riverifica delle voci chiuse e delle arene — 2026-12-01

Riverifica con una GET al sito ufficiale dove esiste, con l'UA del progetto. Ogni esito è
definitivo e datato: nessuna voce torna «da verificare».

| Voce | Esito 2026-12-01 | Prova |
|---|---|---|
| Palazzo del Monte Frumentario (Assisi) | Non implementabile: non è una sala (definitivo) | Nessun sito ufficiale e nessuna programmazione; il cinema di Assisi è al **Ridotto** (`16noniassisi.it`, riga 26 del registro). Il Palazzo non è un esercizio cinematografico. |
| Sala multimediale di Cascia | Non implementabile nel 2026; ricontrollo a fine lavori (2027) | Nessun sito ufficiale. Cantiere da 560.000 € avviato ad aprile 2026 per trasformare l'ex cinema in un luogo di aggregazione (Corriere dell'Umbria, 9/4/2026): nel 2026 non c'è sala né programmazione. |
| Cinema Impero di Norcia | Non implementabile (definitivo) | Nessun sito ufficiale; sala chiusa dopo il terremoto, MYmovies 20407 senza film in programmazione, nessuna scheda CineMap. |
| Cinema Eden di Città di Castello | Non implementabile (definitivo) | `cinemaeden.net` → DNS **NXDOMAIN** il 2026-12-01; `cinemaeden.it` → HTTP `200`, 20.132 byte, ma è l'**Eden Cinema di Giarre (CT)** (meta description «Sala cinema di Giarre in provincia di Catania»): un omonimo, non la sala umbra. |
| Arena estiva Giardini del Frontone (Perugia) | Fuori perimetro, arena stagionale | `https://www.umbriacinema.it/sale/giardini-del-frontone-cinema-allaperto/` → HTTP `200`, 37.035 byte, «Cinema all'aperto … Arena estiva»; presente anche nel PDF MiC giugno 2026. |
| Cinema in Piattaforma di Umbertide | Fuori perimetro, arena stagionale | `https://www.umbriacinema.it/sale/cinema-in-piattaforma/` → HTTP `200`, 38.777 byte, «durante i mesi estivi l'attività del Cinema Metropolis si sposta nei luoghi del centro storico»; presente anche nel PDF MiC giugno 2026. |

Nessuna di queste voci ha una fonte leggibile, quindi nessun connettore nuovo: le 4 voci
restano 🟠/chiuse con la prova datata e le 2 arene restano fuori perimetro con la regola
stagionale.

## Sale dell'Umbria — stato di implementazione

La colonna **Prova** riporta l'esito osservato il 2026-11-30 (stato HTTP, numero di
`ScreeningEvent`, forma del dato), tranne le righe 18, 22, 23 e 26, riverificate il
2026-12-01. Una GET per pagina, con l'UA del progetto. La colonna **Sala** usa il nome
pubblico ufficiale, lo stesso che finisce in `cinemas.json`.

| # | Sala | Comune | Prov. | Sito ufficiale | robots.txt | Fonte / tecnica | Stato | Prova (2026-11-30, salvo 18/22/23/26 al 2026-12-01) |
|---|---|---|---|---|---|---|---|---|
| 1 | PostModernissimo | Perugia | PG | postmodernissimo.com | consentito | payload RSC + HTML | ✅ | già implementato |
| 2 | The Space Cinema Corciano | Corciano | PG | thespacecinema.it | consentito | API REST microservice (venue 1027) + ripiego CineMap | ✅ | già implementato |
| 3 | UCI Cinemas Perugia | Perugia | PG | ucicinemas.it | consentito | API JSON (Cloud Run) | ✅ | già implementato |
| 4 | Cinema Zenith | Perugia | PG | cinemazenith.it | `Disallow:` vuoto → ok | JSON-LD schema.org (fallback microdata settimana) | ✅ | già implementato |
| 5 | Nuovo Cinema Castello | Città di Castello | PG | nuovocinemacastello.it | ok | JSON-LD schema.org (tema `zen25`) | ✅ | già implementato |
| 6 | Cinema Teatro Concordia | Marsciano | PG | cineconcordia.it | ok | microdata schema.org `startDate` | ✅ | già implementato |
| 7 | Cinema Metropolis | Umbertide | PG | cinemametropolis.it | ok | microdata schema.org `startDate` (homepage → `/films/<slug>/`) | ✅ | già implementato |
| 8 | The Space Cinema Terni | Terni | TR | thespacecinema.it | ok | API REST microservice (venue 1006) + ripiego CineMap | ✅ | `403` Cloudflare da Fly `80ee113b137e28` (2026-12-05, `CF-RAY a654b6ab8e2a1e1c-FRA`, `Cf-Mitigated: challenge`): CineMap ripiego accettato; numero di sala, attributi di sessione e prenotazione per-sessione non valutabili |
| 9 | Cinema Esperia | Bastia Umbra | PG | cinemaesperiabastia.it | `Disallow:` vuoto → ok | microdata schema.org: 10 `ScreeningEvent`, 37 `Movie` | ✅ | `200`, 126 KB, microdata |
| 10 | Cinema Nido dell'Aquila | Todi | PG | cinemanidodellaquila.it | `Disallow:` vuoto → ok | microdata schema.org: 14 `ScreeningEvent`, 44 `Movie` | ✅ | `200`, 123 KB, microdata |
| 11 | Nuovo Cinema Méliès | Perugia | PG | cinegatti.it/sale/cinema-melies/ | `Disallow:` vuoto → ok | microdata schema.org: 16 `ScreeningEvent` | ✅ | `200`, 221 KB; `/melies.asp` oggi `404` |
| 12 | Sant'Angelo Cinematografo | Perugia | PG | cinegatti.it/sale/cinema-sant-angelo/ | `Disallow:` vuoto → ok | stessa piattaforma del Méliès, un connettore parametrizzato | ✅ | `200`, 130 KB, 0 `ScreeningEvent` questa settimana |
| 13 | Multisala Politeama | Foligno | PG | cinemaclarici.it | `/kubrick/` escluso | SPA React su API ufficiale `/backend/movies.json` | ✅ | `200`; `movies.json` 13 film, orari per `Politeama`/`Supercinema` |
| 14 | Multisala Supercinema | Foligno | PG | cinemaclarici.it | `/kubrick/` escluso | come il Politeama, stessa API, chiave di sala distinta | ✅ | come sopra |
| 15 | Cinema Astra Gubbio | Gubbio | PG | cinemaastra.com | `Disallow:` vuoto → ok | HTML WordPress: orari in homepage, dettagli in `/movies/` | ✅ | `200`, 63 KB; nessun dato strutturato |
| 16 | Nuovo Cinema Caporali | Castiglione del Lago | PG | nuovocinemacaporali.it | `Disallow:` vuoto → ok | microdata schema.org: 9 `ScreeningEvent`, 65 elementi | ✅ | `200`, 162 KB, microdata |
| 17 | Cinema Sala Frau | Spoleto | PG | cinemasalafrau.it (senza `www`: il certificato `www` è invalido) | `Disallow:` vuoto → ok | WordPress: `/category/in-programmazione/` + pagine film | ✅ | `200` senza `www`, 96 KB; con `www` errore TLS |
| 18 | Cinéma Sala Pegasus | Spoleto | PG | cinemasalapegasus.it | `Disallow:` vuoto → ok | HTML Visual Composer: titoli `h3` + righe `GIO. 26 NOVEMBRE - 18:00` | ✅ | `200`; il vecchio host `.wordpress.com` era un altro sito; run live 4 film |
| 19 | Cinema Mario Monicelli | Narni | TR | cinemanarni.com | solo `wp-admin` escluso | HTML WordPress: tabella orari in homepage + PDF mensile | ✅ | `200`, 30 KB, orari in tabella |
| 20 | Cinema Teatro Don Bosco | Gualdo Tadino | PG | educareallavitabuona.it | consentito | Google Sites senza dati strutturati → ripiego CineMap dichiarato | ✅ indiretta | `200` (TLS tornato valido), 0 `ScreeningEvent`; CineMap 0 eventi. Attenti agli omonimi di Marsala e Carugate |
| 21 | Multisala Corso Orvieto | Orvieto | TR | ferretticinema.it → cinetusciavillage.it/mco | consentito | HTML CineTuscia, nessun dato strutturato | ✅ | `ferretticinema.it` è un iframe verso CineTuscia; `mco` `200`, 44 KB |
| 22 | Cityplex Politeama Lucioli | Terni | TR | cinemapoliteamaterni.it | consentito | HTML ufficiale: indice film + schede con `.turn` `GIO 26/11/2026 20:45` | ✅ | `200`; il dominio della ricognizione (`cinematernipoliteama.it`) era sbagliato; run live 10 film |
| 23 | Nuovo Cinema Carpine | Magione | PG | cinegatti.it/sale/nuovo-cinema-carpine/ | `Disallow:` vuoto → ok | microdata schema.org sulla pagina sala CineGatti | ✅ | `200`; 1-7 dicembre «IN ALLESTIMENTO», nessun orario pubblicato; CineMap non più usato |
| 24 | Cinema Teatro Astra | San Giustino | PG | astrazioni.net | consentito | HTML WordPress con pagina `Programmazione` | ✅ | `200`; sede attiva, riaperta nel dicembre 2023; assente da CineMap |
| 25 | Cinema Ed Lewis | Montone | PG | nessun sito (programma su social/WhatsApp) | — | attivo, ma solo canali social | 🟠 | eventi 2026 su montonein.it; nessuna fonte strutturata |
| 26 | Cinema al Ridotto | Assisi | PG | 16noniassisi.it | `Disallow:` vuoto → ok | JSON-LD schema.org `ScreeningEvent` su `/programmazione/` | ✅ | `200`, 53 KB; 2 `ScreeningEvent` letti, calendario fino a gennaio 2027 |
| 27 | Palazzo del Monte Frumentario | Assisi | PG | nessun sito | — | progetto «Assisi in Pellicola», fonte comunale/Facebook | 🟠 | chiuso il 2026-12-01: il cinema di Assisi è al Ridotto (riga 26), il Palazzo non è una sala |
| 28 | Ex cinema | Cascia | PG | nessun sito | — | cantiere avviato ad aprile 2026 per farne un luogo di aggregazione | 🟠 | chiuso il 2026-12-01: non implementabile, da ricontrollare a fine lavori (2027) |
| 29 | Cinema Impero | Norcia | PG | nessun sito | — | sala chiusa dopo il terremoto | 🟠 | chiuso il 2026-12-01: MYmovies 20407 senza film; nessuna scheda CineMap |
| 30 | Cinema Eden | Città di Castello | PG | `cinemaeden.net` (DNS assente) | — | nessuna fonte leggibile | 🟠 | chiuso il 2026-12-01: il dominio `cinemaeden.it` è un omonimo a Giarre (CT), il sito giusto non risolve |
| 31 | Cinema Pavone | Perugia | PG | — | — | attività cinematografica cessata | ⛔ | `latramontanaperugia.it`: la sala cessa l'attività, i Cinegatti se ne sono andati |

## Voci non implementabili — esito definitivo (2026-12-01)

Le quattro voci chiuse con prova. Regola (brief, decisione 3): se il sito ufficiale manca o non è
leggibile, la voce resta «non implementabile» con prova datata, senza connettore.

| Voce | Esito | Prova del 2026-12-01 |
|---|---|---|
| **Palazzo del Monte Frumentario** (Assisi) | Chiusa: non è una sala | Il cinema è tornato ad Assisi in un'altra sede, il **Ridotto del Teatro Metastasio** gestito da sedici:noni, con sito ufficiale e JSON-LD (riga 26). Il Palazzo non ha sito, non ha programmazione e non è un esercizio cinematografico. |
| **Sala multimediale** (Cascia) | Non implementabile, da ricontrollare nel 2027 | Cantiere da 560.000 € avviato ad aprile 2026 per trasformare l'ex cinema in un luogo di aggregazione (Corriere dell'Umbria, 9/4/2026): nel 2026 non c'è sala né programmazione. |
| **Cinema Impero** (Norcia) | Non implementabile | La sala si chiama **Impero** (corso Sertorio 54), non «Carovana»: è chiusa dopo il terremoto per dichiarazione della famiglia che la gestiva, MYmovies non ha film in programmazione e CineMap non ha scheda. |
| **Cinema Eden** (Città di Castello) | Non implementabile | Il dominio `cinemaeden.it`, citato come «da confermare», è un **omonimo**: la pagina Contatti indica Via A. De Gasperi 45, 95014 **Giarre (CT)**. Il dominio che MYmovies indica come sito ufficiale, `cinemaeden.net`, non ha record DNS. MYmovies e ComingSoon elencano la sala senza alcun film in programmazione. |

Nessuna delle quattro ha una fonte leggibile: nessuna entra nel perimetro, nessuna ha un
connettore. Restano 🟠 nel registro con la prova, così un ricontrollo non riparte da zero.

> Riverifica del 2026-12-01 di queste 4 voci e delle 2 arene del MiC giugno 2026: vedi la
> sottosezione «Riverifica delle voci chiuse e delle arene — 2026-12-01» nella sezione
> «Doppio check 2026-12-01».

## Escluse con motivazione

| Sala / voce | Motivo |
|---|---|
| **Cinema Pavone** (Perugia) | Attività cinematografica cessata: i Cinegatti hanno lasciato la sala e l'Accademia del Pavone non ha riaperto (`latramontanaperugia.it`). |
| **Cinema Castello** (`cinemacastello.it`) | È a **Firenze** (via Reginaldo Giuliani 374), non in Umbria. Non va aggiunto. |
| **CineTuscia Village** (Viterbo/Vitorchiano) | Il circuito è del Lazio. La sala umbra dello stesso circuito è **Multisala Corso di Orvieto**, che resta nel perimetro (riga 21). |
| **Cinema Perla** (Amelia) | OSM lo marca **chiuso** (`disused:amenity=cinema`); il sito non pubblica programmazione e MYmovies riporta la scheda senza film (2026-12-01). |
| **Spello** | Nessuna sala permanente: solo rassegne estive e il Festival del Cinema di Spello. |
| **Passignano Super Cinema Estate** | Arena all'aperto **stagionale** (estate). |
| **Frontone Cinema all'aperto** (cinegatti.it) | Arena **stagionale**. |
| **Méliès en plein air** (cinegatti.it) | Arena **stagionale**. |
| **Roccacinema** (CineMap, Castiglione del Lago) | Arena **stagionale** del Nuovo Cinema Caporali. |
| **Arene estive in genere** | Fuori perimetro per decisione del brief: sono stagionali. |
| **Multiplex 2000** (`multiplex2000.it`) | Comune non identificabile dal sito: da chiarire, probabilmente fuori Umbria. |

## Spunta dei comuni — 2026-12-01

L'Umbria ha **92 comuni** (59 in provincia di Perugia, 33 in provincia di Terni). **19** hanno
almeno una sala permanente: i 17 già noti, più **Montone** (Ed Lewis, riga 25) e **Assisi**
(cinema al Ridotto, riga 26, entrato il 2026-12-01). Gli altri **73** sono stati spuntati uno
per uno, comune per comune; per ognuno la tabella riporta esito, fonte e data.

La spunta ha corretto due errori del registro precedente: l'elenco «75 comuni senza sala nota»
enumerava in realtà **73 nomi** (mancavano Spello e Passignano sul Trasimeno) e comprendeva
Montone e Assisi, che una sala ce l'hanno. I comuni senza sala permanente sono **73**.

Legenda: **sala permanente** = esercizio attivo tutto l'anno, mappato a una riga della tabella
sale · **nessuna sala** = nessun esercizio cinematografico nel comune · **arena/rassegna
stagionale** = proiezioni solo dentro arene, festival, rassegne o stagioni teatrali ·
**sala chiusa** = sala esistita e oggi non attiva.

| Comune | Esito | Fonte consultata | Data |
|---|---|---|---|
| Acquasparta | nessuna sala | MYmovies, scheda senza film; ANEC assente | 2026-12-01 |
| Allerona | nessuna sala | ANEC assente; ricerca web senza sale | 2026-12-01 |
| Alviano | arena/rassegna stagionale | proiezioni estive all'Oasi WWF; ANEC assente | 2026-12-01 |
| Amelia | nessuna sala | MYmovies 6387, Cinema Perla senza film | 2026-12-01 |
| Arrone | nessuna sala | MYmovies 6557, Cinema Teatro Valnerina senza film | 2026-12-01 |
| Assisi | sala permanente | sito ufficiale `16noniassisi.it` (sala nuova, vedi riga 26) | 2026-12-01 |
| Attigliano | nessuna sala | ANEC assente; ricerca web senza sale | 2026-12-01 |
| Avigliano Umbro | nessuna sala | MYmovies 21669, Castello di Sismano senza film | 2026-12-01 |
| Baschi | nessuna sala | ricerca web; ANEC assente | 2026-12-01 |
| Bastia Umbra | sala permanente | riga 9 della tabella sale | 2026-12-01 |
| Bettona | arena/rassegna stagionale | MYmovies: Arena di Santa Caterina; Teatro Excelsior fa prosa | 2026-12-01 |
| Bevagna | arena/rassegna stagionale | MYmovies: Cinemadivino, rassegna itinerante | 2026-12-01 |
| Calvi dell'Umbria | arena/rassegna stagionale | Umbriatourism: Calvi Festival; rassegna ANPI al Monastero | 2026-12-01 |
| Campello sul Clitunno | nessuna sala | Art Bonus: auditorium comunale senza programmazione | 2026-12-01 |
| Cannara | nessuna sala | cannara.info e sito del Comune, nessuna sala | 2026-12-01 |
| Cascia | sala chiusa | Corriere dell'Umbria 9/4/2026: ex cinema in lavori | 2026-12-01 |
| Castel Giorgio | nessuna sala | Umbriatourism; corriere.it locale | 2026-12-01 |
| Castel Ritaldi | nessuna sala | castelritaldi.eu, nessuna sala | 2026-12-01 |
| Castel Viscardo | nessuna sala | Umbriatourism; corriere.it locale | 2026-12-01 |
| Castiglione del Lago | sala permanente | riga 16 della tabella sale | 2026-12-01 |
| Cerreto di Spoleto | nessuna sala | OrariCinema, nessuna sala | 2026-12-01 |
| Citerna | nessuna sala | Umbriatourism; OrariCinema | 2026-12-01 |
| Citt├á della Pieve | nessuna sala | PagineGialle; Teatro Avvaloranti fa prosa | 2026-12-01 |
| Citt├á di Castello | sala permanente | riga 5 della tabella sale | 2026-12-01 |
| Collazzone | nessuna sala | Umbriatourism; corriere.it locale | 2026-12-01 |
| Corciano | sala permanente | riga 2 della tabella sale | 2026-12-01 |
| Costacciaro | arena/rassegna stagionale | ANSA: Tito Film Festival all'auditorium San Marco | 2026-12-01 |
| Deruta | nessuna sala | postounicoderuta.it: teatro, cinema non confermato | 2026-12-01 |
| Fabro | arena/rassegna stagionale | Corriere dell'Umbria: Kinocaravan estivo in piazza | 2026-12-01 |
| Ferentillo | nessuna sala | prolocoferentillo.it, nessuna sala | 2026-12-01 |
| Ficulle | nessuna sala | corriere.it locale, nessuna sala | 2026-12-01 |
| Foligno | sala permanente | righe 13-14 della tabella sale | 2026-12-01 |
| Fossato di Vico | arena/rassegna stagionale | Suoni Controvento: proiezione estiva in piazza | 2026-12-01 |
| Fratta Todina | nessuna sala | comune.frattatodina.pg.it, nessuna sala | 2026-12-01 |
| Giano dell'Umbria | nessuna sala | umbriaonline.com, solo eventi | 2026-12-01 |
| Giove | arena/rassegna stagionale | FilmFreeway: Giove Short Film Festival alla Sala San Giovanni | 2026-12-01 |
| Gualdo Cattaneo | nessuna sala | corriere.it locale, nessuna sala | 2026-12-01 |
| Gualdo Tadino | sala permanente | riga 20 della tabella sale | 2026-12-01 |
| Guardea | nessuna sala | comune.guardea.tr.it, nessuna sala | 2026-12-01 |
| Gubbio | sala permanente | riga 15 della tabella sale | 2026-12-01 |
| Lisciano Niccone | nessuna sala | ComingSoon provincia PG, nessuna sala | 2026-12-01 |
| Lugnano in Teverina | arena/rassegna stagionale | OrvietoNews: Animare Cartoon Film Festival | 2026-12-01 |
| Magione | sala permanente | riga 23 della tabella sale | 2026-12-01 |
| Marsciano | sala permanente | riga 6 della tabella sale | 2026-12-01 |
| Massa Martana | arena/rassegna stagionale | Soulplace Film Festival al Teatro Consortium | 2026-12-01 |
| Monte Castello di Vibio | nessuna sala | Umbriatourism: Teatro della Concordia fa prosa | 2026-12-01 |
| Monte Santa Maria Tiberina | nessuna sala | Umbria Film Festival ┬½Fuori Festival┬╗, Palazzo chiuso | 2026-12-01 |
| Montecastrilli | nessuna sala | ComingSoon provincia TR, nessuna sala | 2026-12-01 |
| Montecchio | nessuna sala | Umbriatourism, nessuna sala | 2026-12-01 |
| Montefalco | arena/rassegna stagionale | Strada del Sagrantino: proiezioni nella stagione teatrale | 2026-12-01 |
| Montefranco | nessuna sala | ComingSoon provincia TR, nessuna sala | 2026-12-01 |
| Montegabbione | nessuna sala | Italy for Movies: La Scarzuola ├¿ una location, non una sala | 2026-12-01 |
| Monteleone d'Orvieto | nessuna sala | Corriere dell'Umbria: Teatro dei Rustici chiuso dal 2016 | 2026-12-01 |
| Monteleone di Spoleto | arena/rassegna stagionale | comune: Teatro Innocenzi, proiezioni occasionali | 2026-12-01 |
| Montone | sala permanente | riga 25 della tabella sale (Ed Lewis) | 2026-12-01 |
| Narni | sala permanente | riga 19 della tabella sale | 2026-12-01 |
| Nocera Umbra | nessuna sala | MYmovies 22517, senza film | 2026-12-01 |
| Norcia | sala chiusa | MYmovies 20407: Cinema Impero chiuso dopo il terremoto | 2026-12-01 |
| Orvieto | sala permanente | riga 21 della tabella sale | 2026-12-01 |
| Otricoli | nessuna sala | PagineGialle, nessuna sala | 2026-12-01 |
| Paciano | nessuna sala | UmbriaBimbo: Teatro Ex Cinema fa teatro per famiglie | 2026-12-01 |
| Panicale | arena/rassegna stagionale | Umbria24: Sagra del cinema on the road | 2026-12-01 |
| Parrano | nessuna sala | parrano.it, nessuna sala | 2026-12-01 |
| Passignano sul Trasimeno | nessuna sala | MYmovies 6700: Auditorium Urbani senza film | 2026-12-01 |
| Penna in Teverina | nessuna sala | Virgilio: il Cinema Tevere ├¿ a Castiglione in Teverina (VT) | 2026-12-01 |
| Perugia | sala permanente | righe 1, 3, 4, 11, 12 della tabella sale | 2026-12-01 |
| Piegaro | arena/rassegna stagionale | Umbria24: Sagra del cinema on the road | 2026-12-01 |
| Pietralunga | arena/rassegna stagionale | eventiok.it: rassegna ┬½Ciak... si mangia┬╗ | 2026-12-01 |
| Poggiodomo | nessuna sala | PagineBianche, nessuna sala | 2026-12-01 |
| Polino | nessuna sala | PagineGialle, nessuna sala | 2026-12-01 |
| Porano | nessuna sala | bellaumbria: Teatro Santa Cristina fa teatro | 2026-12-01 |
| Preci | nessuna sala | MYmovies: la sala pi├╣ vicina ├¿ ad Arrone | 2026-12-01 |
| San Gemini | arena/rassegna stagionale | ┬½Cinema sotto le stelle┬╗ estivo; multisalagemini.it ├¿ a Brescia | 2026-12-01 |
| San Giustino | sala permanente | riga 24 della tabella sale | 2026-12-01 |
| San Venanzo | arena/rassegna stagionale | kissinggorbaciov.com: proiezioni estive al castello | 2026-12-01 |
| Sant'Anatolia di Narco | arena/rassegna stagionale | PerugiaToday: rassegna estiva in piazza San Rufo | 2026-12-01 |
| Scheggia e Pascelupo | nessuna sala | educareallavitabuona.it: il cinema ├¿ a Gualdo Tadino | 2026-12-01 |
| Scheggino | nessuna sala | teatro.it: sala polivalente, non cinema | 2026-12-01 |
| Sellano | nessuna sala | PagineGialle, nessuna sala | 2026-12-01 |
| Sigillo | nessuna sala | comune.sigillo.pg.it; ANEC assente | 2026-12-01 |
| Spello | arena/rassegna stagionale | MYmovies: Teatro Subasio senza film; rassegna ┬½Sotto il cielo di Spello┬╗ | 2026-12-01 |
| Spoleto | sala permanente | righe 17-18 della tabella sale | 2026-12-01 |
| Stroncone | arena/rassegna stagionale | TerniToday: Borghi in Cinema, proiezioni estive | 2026-12-01 |
| Terni | sala permanente | righe 8 e 22 della tabella sale | 2026-12-01 |
| Todi | sala permanente | riga 10 della tabella sale | 2026-12-01 |
| Torgiano | nessuna sala | Regione Umbria: CineClub 8┬¢ alla sala Sant'Antonio, nessuna programmazione online | 2026-12-01 |
| Trevi | arena/rassegna stagionale | comune.trevi.pg.it: ┬½Nuovo Cinema Trevi┬╗ e Cinema con Vista al Ninfeo | 2026-12-01 |
| Tuoro sul Trasimeno | nessuna sala | Teatro Stabile dell'Umbria: Teatro dell'Accademia fa prosa | 2026-12-01 |
| Umbertide | sala permanente | riga 7 della tabella sale | 2026-12-01 |
| Valfabbrica | nessuna sala | comune.valfabbrica.pg.it, nessuna sala | 2026-12-01 |
| Vallo di Nera | nessuna sala | comune.vallodinera.pg.it, nessuna sala | 2026-12-01 |
| Valtopina | nessuna sala | comune.valtopina.pg.it, nessuna sala | 2026-12-01 |

Note sulla spunta:

- **Cascia**: l'ex cinema è un cantiere da 560.000 € avviato ad aprile 2026 per diventare un
  luogo di aggregazione (Corriere dell'Umbria, 9/4/2026). Da ricontrollare a fine lavori.
- **Norcia**: il Cinema Impero (corso Sertorio 54) è chiuso dopo il terremoto; MYmovies non ha
  film in programmazione. Non è il «Cinema Carovana» delle voci precedenti: il nome corretto
  della sala è Impero.
- **Torgiano**: il CineClub 8½ tiene cicli di film in lingua originale alla sala Sant'Antonio,
  ma non pubblica un calendario online: senza una fonte leggibile resta fuori dal perimetro.
- **Trevi**: «Nuovo Cinema Trevi» (novembre 2026, ingresso libero, chiesa di San Francesco) e
  «Cinema con Vista» al Ninfeo di Villa Fabri sono rassegne, non una sala.
- **Spello**: il Teatro Subasio è un teatro di prosa (MYmovies lo censisce senza film); il
  cinema è solo la rassegna estiva «Sotto il cielo di Spello».
- **Tuoro sul Trasimeno**: il Teatro dell'Accademia è un ex cine-teatro oggi gestito dal Teatro
  Stabile dell'Umbria come teatro di prosa; nessun titolo o orario 2026.
- **Deruta**: l'ex cinema è oggi l'associazione Posto Unico (teatro); proiezioni non confermate.
- **San Gemini**: attenzione all'omonimia, `multisalagemini.it` è un cinema della provincia di
  Brescia.

Controprova aggregata (non prova, indizio): nessuno dei 73 comuni compare nell'elenco ANEC
delle sale associate, nell'elenco MiC delle sale storiche attive, né nelle directory
OrariCinema/ComingSoon consultate. La verifica OSM è stata fatta il `2026-12-01` e non ha
trovato sale nuove; restano i limiti noti di OSM, dove una sala non mappata può sfuggire.

## La scorciatoia che riduce il lavoro

Le sale **Zenith, Nuovo Cinema Castello, Concordia e Metropolis** usano lo stesso vocabolario di
dati: gli spettacoli sono marcati con [schema.org](https://schema.org/ScreeningEvent)
`Movie` + `ScreeningEvent`. **Attenzione alla forma**, che non è unica (verificato 30/11/2026):
Zenith e Castello espongono la settimana in **JSON-LD** `@graph` nella homepage; Concordia in
**microdata** con `div[itemprop=startDate][content]`; Metropolis in **microdata** ma solo sulle
pagine `/films/<slug>/`.

Dalla ricognizione del 30/11/2026 la stessa forma `ScreeningEvent` copre anche **Esperia**,
**Nido dell'Aquila**, **Méliès/Sant'Angelo/Carpine** e **Caporali**: sei sale nuove senza un
parser nuovo, grazie a `SchemaOrgExtractor`. Il **Cinema al Ridotto** di Assisi (2026-12-01) è la
settima: JSON-LD `@graph` con la sinossi sull'evento invece che sul film, recuperata
dall'estrattore condiviso.

```html
<div itemscope itemtype="http://schema.org/Movie" itemid="https://.../film/<slug>/">
  <span itemprop="name">Titolo</span>
  ...
  <div itemscope itemtype="http://schema.org/ScreeningEvent">
    <meta itemprop="workPresented" content="Titolo">
    <time datetime="2026-09-19T17:15:00+02:00" itemprop="startDate">17:15</time>
  </div>
</div>
```

I temi CSS sono diversi (`zen25`, `postmetro`, `concordia`…) e le classi pure (`pw_row`,
`pw_show`): **il parser deve agganciarsi ai microdata, non alle classi del tema**. Così un solo
connettore parametrizzato copre più cinema (DRY) invece di N connettori quasi identici.

## Ondate concluse

Le schede di implementazione sono in [`connettori/`](connettori/README.md).

| Ondata | Contenuto | Sale coperte dopo |
|---|---|---|
| **0** | Connettore "schema.org microdata" + Zenith come pilota, con test | 4 |
| **1** | Stessa famiglia: Castello, Concordia, Metropolis — più The Space Terni (indipendente, refactor `thespace.py`) | 8 |
| **2** | Esperia, Nido dell'Aquila, Méliès, Sant'Angelo, Caporali (schema.org) | 13 |
| **3** | Clarici ×2 (API `movies.json`), Astra Gubbio, Sala Frau, Monicelli, Astra San Giustino (HTML) | 19 |
| **4** | Pegasus, Don Bosco, Multisala Corso, Lucioli, Carpine, Ed Lewis (CineMap, HTML CineTuscia e siti ufficiali) | 25 |
| **5** | Cinema al Ridotto di Assisi (JSON-LD `@graph`), dalla chiusura della copertura del 2026-12-01 | 26 |

Le voci 🟠 restano fuori perimetro con la prova: Cascia (cantiere), Cinema Impero di Norcia
(chiuso dal terremoto), Cinema Eden di Città di Castello (nessuna fonte). Ed Lewis è nel
perimetro: la sala è coperta, il debito è la qualità della fonte. Il Palazzo del Monte
Frumentario è chiuso: non è una sala.

Ogni ondata: aggiornare **questo documento**, `scraper/scraper/config.py` (costanti e
`CINEMA_LOCATIONS`), `scraper/scraper/main.py` (registrazione), aggiungere i test in
`scraper/tests/`, e verificare `validate_output.py`.

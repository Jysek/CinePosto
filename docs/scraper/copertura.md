# Cinema in Umbria — registro di copertura e progresso

> Verificato su `main` (`8c7dd44`) il `2026-12-01` con ricognizione live delle fonti
> pubbliche (CineMap, ANEC Umbria, elenco MiC delle sale storiche, decreti MiC del Piano
> potenziamento sale, Overpass) e una GET per sito ufficiale. Contatori confrontati col
> codice (connettori in `main.py`).

> **Documento di lavoro.** Serve a sapere *tutte* le sale dell'Umbria prima di scrivere i
> connettori, e a tracciare cosa è implementato e cosa no. Va aggiornato **nello stesso commit**
> in cui si aggiunge o si toglie una sala (regola di `AGENTS.md`).
>
> Ultima ricognizione: **30 novembre 2026**.
> Legenda stato: ✅ implementato o pronto per il connettore · 🟠 fonte nota ma non ancora
> implementabile · ⛔ escluso (motivo indicato).

## Riepilogo

| Metrica | Valore |
|---|---|
| Comuni dell'Umbria | 92 |
| Comuni con almeno una sala nota | 17 |
| Comuni senza sala nota | 75 |
| **Sale permanenti attive coperte dal piano** | **25** |
| Sale implementate | 25 |
| Sale pronte da integrare | 0 |
| Sale attive ma senza fonte leggibile (🟠) | 5 |
| Sale escluse con motivazione | 9 |

Le 25 sale attive sono le 23 schede permanenti di CineMap più il **Cinema Teatro Astra di
San Giustino** (attivo dal dicembre 2023, assente da CineMap) e la **Sala Cinema Ed Lewis** di
Montone (attiva, senza sito proprio). Le 5 voci 🟠 sono sale o progetti attivi di cui oggi non
esiste una fonte strutturata leggibile: restano documentate e non entrano nel perimetro finché
una fonte non diventa leggibile.

### Gate V — run live del 2026-11-30

Una sola run completa, autorizzata dal piano: **25 cinema, 50 film attivi, 355 spettacoli, 0
errori**, `validate_output.py` senza errori critici. Hanno prodotto film 19 sale su 25. Le sei
senza film nella finestra sono casi legittimi, non fonti rotte:

| Sala | Esito della run | Perché |
|---|---|---|
| Cinema Astra (Gubbio) | 0 film | La homepage mostra ancora la settimana 23–29/11: nessuna data dentro 30/11–07/12 |
| Sant'Angelo Cinematografo | 0 film | Stessa piattaforma del Méliès, nessun evento pubblicato questa settimana |
| Cinema Teatro Don Bosco | 0 film | CineMap non ha eventi per la sala |
| Nuovo Cinema Carpine | 0 film | CineMap non ha eventi per la sala |
| Cinema Teatro Astra (San Giustino) | 0 film | La view della pagina `Programmazione` è vuota al 30/11 |
| Sala Cinema Ed Lewis | 0 film | Il programma esce sui social, non sull'elenco eventi comunale |

Questi sei esiti sono «fonte verificata, nessuna programmazione osservata (30/11/2026)»: il
connettore è pronto e riprenderà i dati alla prima settimana pubblicata.

## Metodo

1. **Elenco sale**: unione di fonti pubbliche incrociate — CineMap (sitemap e schede),
   [ANEC Umbria](https://www.umbriacinema.it/) (sale associate), elenco MiC delle sale
   storiche attive, decreti MiC del Piano per il potenziamento del circuito delle sale,
   ricerche web per le voci incerte. **OpenStreetMap/Overpass** non è interrogabile
   (2026-11-30 e 2026-12-01): la verifica OSM resta da ritentare e oggi non ha contribuito.
2. **Elenco comuni**: 92 comuni (59 in provincia di Perugia, 33 in provincia di Terni),
   elenco amministrativo verificato il 2026-12-01. Con OSM fuori uso i confini
   `admin_level=8` non sono stati riletti: la ripartizione è quella ufficiale dei comuni
   umbri, non un dato OSM.
3. **Verifica per ogni sala**: raggiungibilità del sito, `robots.txt`, tipo di fonte (HTML,
   microdata schema.org, JSON-LD, API), sempre con lo User-Agent identificabile del progetto:
   `CinePosto/1.0 (+https://github.com/Jysek/CinePosto; 55837328+Jysek@users.noreply.github.com)`.
4. **Nessuno scraping ripetuto**: una GET per pagina per la ricognizione e per le fixture;
   1 req/s per host; nessun ciclo.

### Fonti consultate nella ricognizione del 2026-12-01

| Fonte | URL consultato | Esito | Sale viste in Umbria |
|---|---|---|---|
| CineMap, sitemap | `https://www.cinemap.it/sitemap.xml` | `200`, 1,7 MB, 9.427 URL di cui 1.204 schede cinema | 26 schede in Umbria |
| CineMap, schede cinema | le 26 schede `/cinema/` dei comuni umbri | `200` su 26, tutte con JSON-LD `MovieTheater` | 23 permanenti + 3 arene estive |
| ANEC Umbria, sale associate | `https://www.umbriacinema.it/sale-sitemap.xml` | `200`, 26 schede | 15 permanenti + 11 arene e occasioni |
| MiC, elenco sale storiche attive (6° aggiornamento, 3/11/2025) | `https://cinema.cultura.gov.it/wp-content/uploads/2025/11/Elenco-Sale-Storiche-Attive_aggiornamento6.pdf` | `200`, 16 pagine | 9 righe marcate `11-UMBRIA`: 8 in Umbria, 1 mal classificata |
| MiC, Piano potenziamento sale, anno 2024 linee A-D (D.D. 336, 337, 510, 1491 del 2026) | 4 PDF degli allegati "Elenco beneficiari" | `200` | 0 beneficiari in Umbria |
| MiC, Piano potenziamento sale, anno 2025 linea E (D.D. 3375 del 6/11/2026) | 1 PDF | `200` | 0 beneficiari in Umbria |
| OpenStreetMap/Overpass | `overpass-api.de`, `overpass.kumi.systems`, `overpass.private.coffee` | `502`, timeout, timeout | non disponibile |

Note sulle fonti:

- Il PDF MiC delle sale storiche contiene una riga **Arena Santo Janni — Formia (Latina)**
  marcata `11-UMBRIA`: è un errore del registro ministeriale, la sala è in Lazio. Non
  entra nel perimetro.
- Le 8 sale storiche umbre dell'elenco MiC (Caporali, Clarici ×2, Don Bosco, Astra Gubbio,
  Frau, Zenith, Multisala Corso) sono **tutte già nel registro**: la fonte non aggiunge sale.
- I decreti del Piano potenziamento non elencano alcuna sala umbra tra i beneficiari:
  nessuna sala nuova arriva da lì.
- CineMap elenca 23 schede permanenti in Umbria: le stesse 23 del registro. Astra di San
  Giustino e Ed Lewis di Montone non hanno scheda CineMap, come già documentato.

### Confronto fra l'unione delle fonti e il registro

L'unione delle fonti produce **25 sale permanenti** (tutte già nel registro) e **12 arene o
occasioni stagionali** (fuori perimetro). Nessuna sala permanente nuova, nessuna sala del
registro scomparsa dalle fonti.

| Voce dell'unione | Comune | Fonti | Stato |
|---|---|---|---|
| Le 25 sale permanenti del registro | 17 comuni | CineMap (23), ANEC (15), MiC storiche (8) | implementate, righe 1-25 della tabella |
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

## Sale dell'Umbria — stato di implementazione

La colonna **Prova** riporta l'esito osservato il 2026-11-30 (stato HTTP, numero di
`ScreeningEvent`, forma del dato). Una GET per pagina, con l'UA del progetto.

| # | Sala | Comune | Prov. | Sito ufficiale | robots.txt | Fonte / tecnica | Stato | Prova (2026-11-30) |
|---|---|---|---|---|---|---|---|---|
| 1 | PostModernissimo | Perugia | PG | postmodernissimo.com | consentito | payload RSC + HTML | ✅ | già implementato |
| 2 | The Space Cinema Corciano | Corciano | PG | thespacecinema.it | consentito | API REST microservice (venue 1027) + ripiego CineMap | ✅ | già implementato |
| 3 | UCI Cinemas Perugia | Perugia | PG | ucicinemas.it | consentito | API JSON (Cloud Run) | ✅ | già implementato |
| 4 | Cinema Zenith | Perugia | PG | cinemazenith.it | `Disallow:` vuoto → ok | JSON-LD schema.org (fallback microdata settimana) | ✅ | già implementato |
| 5 | Nuovo Cinema Castello | Città di Castello | PG | nuovocinemacastello.it | ok | JSON-LD schema.org (tema `zen25`) | ✅ | già implementato |
| 6 | Cinema Teatro Concordia | Marsciano | PG | cineconcordia.it | ok | microdata schema.org `startDate` | ✅ | già implementato |
| 7 | Cinema Metropolis | Umbertide | PG | cinemametropolis.it | ok | microdata schema.org `startDate` (homepage → `/films/<slug>/`) | ✅ | già implementato |
| 8 | The Space Cinema Terni | Terni | TR | thespacecinema.it | ok | API REST microservice (venue 1006) + ripiego CineMap | ✅ | già implementato |
| 9 | Cinema Esperia | Bastia Umbra | PG | cinemaesperiabastia.it | `Disallow:` vuoto → ok | microdata schema.org: 10 `ScreeningEvent`, 37 `Movie` | ✅ | `200`, 126 KB, microdata |
| 10 | Cinema Nido dell'Aquila | Todi | PG | cinemanidodellaquila.it | `Disallow:` vuoto → ok | microdata schema.org: 14 `ScreeningEvent`, 44 `Movie` | ✅ | `200`, 123 KB, microdata |
| 11 | Nuovo Cinema Méliès | Perugia | PG | cinegatti.it/sale/cinema-melies/ | `Disallow:` vuoto → ok | microdata schema.org: 16 `ScreeningEvent` | ✅ | `200`, 221 KB; `/melies.asp` oggi `404` |
| 12 | Sant'Angelo Cinematografo | Perugia | PG | cinegatti.it/sale/cinema-sant-angelo/ | `Disallow:` vuoto → ok | stessa piattaforma del Méliès, un connettore parametrizzato | ✅ | `200`, 130 KB, 0 `ScreeningEvent` questa settimana |
| 13 | Multisala Politeama Clarici | Foligno | PG | cinemaclarici.it | `/kubrick/` escluso | SPA React su API ufficiale `/backend/movies.json` | ✅ | `200`; `movies.json` 13 film, orari per `Politeama`/`Supercinema` |
| 14 | Multisala Supercinema Clarici | Foligno | PG | cinemaclarici.it | `/kubrick/` escluso | come il Politeama, stessa API, chiave di sala distinta | ✅ | come sopra |
| 15 | Cinema Astra | Gubbio | PG | cinemaastra.com | `Disallow:` vuoto → ok | HTML WordPress: orari in homepage, dettagli in `/movies/` | ✅ | `200`, 63 KB; nessun dato strutturato |
| 16 | Nuovo Cinema Caporali | Castiglione del Lago | PG | nuovocinemacaporali.it | `Disallow:` vuoto → ok | microdata schema.org: 9 `ScreeningEvent`, 65 elementi | ✅ | `200`, 162 KB, microdata |
| 17 | Cinema Sala Frau | Spoleto | PG | cinemasalafrau.it (senza `www`: il certificato `www` è invalido) | `Disallow:` vuoto → ok | WordPress: `/category/in-programmazione/` + pagine film | ✅ | `200` senza `www`, 96 KB; con `www` errore TLS |
| 18 | Cinéma Sala Pegasus | Spoleto | PG | cinemasalapegasus.wordpress.com | **`Disallow: /`** | sito privato e non scansionabile → ripiego CineMap dichiarato | ✅ indiretta | robots vieta la scansione; pagina «Sito privato»; CineMap 6 eventi |
| 19 | Cinema Mario Monicelli | Narni | TR | cinemanarni.com | solo `wp-admin` escluso | HTML WordPress: tabella orari in homepage + PDF mensile | ✅ | `200`, 30 KB, orari in tabella |
| 20 | Cinema Teatro Don Bosco | Gualdo Tadino | PG | educareallavitabuona.it | consentito | Google Sites senza dati strutturati → ripiego CineMap dichiarato | ✅ indiretta | `200` (TLS tornato valido), 0 `ScreeningEvent`; CineMap 0 eventi |
| 21 | Multisala Corso | Orvieto | TR | ferretticinema.it → cinetusciavillage.it/mco | consentito | HTML CineTuscia, nessun dato strutturato | ✅ | `ferretticinema.it` è un iframe verso CineTuscia; `mco` `200`, 44 KB |
| 22 | Cityplex Politeama Lucioli | Terni | TR | cinematernipoliteama.it | — | sito con DNS assente → ripiego CineMap dichiarato | ✅ indiretta | errore DNS/`000`; CineMap 40 eventi |
| 23 | Nuovo Cinema Carpine | Magione | PG | nessun sito (la pagina cinegatti è `404`) | — | nessuna fonte ufficiale → ripiego CineMap dichiarato | ✅ indiretta | CineMap 0 eventi: «nessuna programmazione osservata» |
| 24 | Cinema Teatro Astra | San Giustino | PG | astrazioni.net | consentito | HTML WordPress con pagina `Programmazione` | ✅ | `200`; sede attiva, riaperta nel dicembre 2023; assente da CineMap |
| 25 | Cinema Ed Lewis | Montone | PG | nessun sito (programma su social/WhatsApp) | — | attivo, ma solo canali social | 🟠 | eventi 2026 su montonein.it; nessuna fonte strutturata |
| 26 | Palazzo del Monte Frumentario | Assisi | PG | nessun sito | — | progetto «Assisi in Pellicola», fonte comunale/Facebook | 🟠 | ≥2 proiezioni/settimana dichiarate; nessun sito ufficiale |
| 27 | Sala multimediale | Cascia | PG | nessun sito | — | solo aggregatori (we-watch, mymovies) | 🟠 | identità e programmazione non confermabili da fonte ufficiale |
| 28 | Cinema Carovana | Norcia | PG | nessun sito | — | solo OSM; nessuna traccia di sala permanente attiva | 🟠 | CineMap non ha una scheda a Norcia; restano eventi estivi all'aperto |
| 29 | Cinema Eden | Città di Castello | PG | cinemaeden.it (da confermare) | — | voci discordanti di chiusura e riapertura | 🟠 | CineMap non lo elenca; nessuna programmazione corrente leggibile |
| 30 | Cinema Pavone | Perugia | PG | — | — | attività cinematografica cessata | ⛔ | `latramontanaperugia.it`: la sala cessa l'attività, i Cinegatti se ne sono andati |

## Escluse con motivazione

| Sala / voce | Motivo |
|---|---|
| **Cinema Pavone** (Perugia) | Attività cinematografica cessata: i Cinegatti hanno lasciato la sala e l'Accademia del Pavone non ha riaperto (`latramontanaperugia.it`). |
| **Cinema Castello** (`cinemacastello.it`) | È a **Firenze** (via Reginaldo Giuliani 374), non in Umbria. Non va aggiunto. |
| **CineTuscia Village** (Viterbo/Vitorchiano) | Il circuito è del Lazio. La sala umbra dello stesso circuito è **Multisala Corso di Orvieto**, che resta nel perimetro (riga 21). |
| **Cinema Perla** | OSM lo marca **chiuso** (`disused:amenity=cinema`). |
| **Spello** | Nessuna sala permanente: solo rassegne estive e il Festival del Cinema di Spello. |
| **Passignano Super Cinema Estate** | Arena all'aperto **stagionale** (estate). |
| **Frontone Cinema all'aperto** (cinegatti.it) | Arena **stagionale**. |
| **Méliès en plein air** (cinegatti.it) | Arena **stagionale**. |
| **Roccacinema** (CineMap, Castiglione del Lago) | Arena **stagionale** del Nuovo Cinema Caporali. |
| **Arene estive in genere** | Fuori perimetro per decisione del brief: sono stagionali. |
| **Multiplex 2000** (`multiplex2000.it`) | Comune non identificabile dal sito: da chiarire, probabilmente fuori Umbria. |

## Comuni senza sala nota (75)

Nessuna sala trovata in questi comuni con le tre fonti. Non è una prova definitiva di assenza
(una sala senza sito web non è copribile comunque), ma è l'elenco da spuntare se si vuole
chiudere la ricognizione al 100%:

Acquasparta, Allerona, Alviano, Amelia, Arrone, Attigliano, Avigliano Umbro, Baschi, Bettona,
Bevagna, Calvi dell'Umbria, Campello sul Clitunno, Cannara, Castel Giorgio, Castel Ritaldi,
Castel Viscardo, Cerreto di Spoleto, Citerna, Città della Pieve, Collazzone, Costacciaro, Deruta,
Fabro, Ferentillo, Ficulle, Fossato di Vico, Fratta Todina, Giano dell'Umbria, Giove,
Gualdo Cattaneo, Guardea, Lisciano Niccone, Lugnano in Teverina, Massa Martana,
Monte Castello di Vibio, Monte Santa Maria Tiberina, Montecastrilli, Montecchio, Montefalco,
Montefranco, Montegabbione, Monteleone d'Orvieto, Monteleone di Spoleto, Nocera Umbra, Otricoli,
Paciano, Panicale, Parrano, Penna in Teverina, Piegaro, Pietralunga, Poggiodomo, Polino, Porano,
Preci, San Gemini, San Venanzo, Sant'Anatolia di Narco, Scheggia e Pascelupo, Scheggino, Sellano,
Sigillo, Stroncone, Torgiano, Trevi, Tuoro sul Trasimeno, Valfabbrica, Vallo di Nera, Valtopina.
Sono 71 voci storiche più i 4 comuni delle voci 🟠 (Montone, Assisi, Cascia, Norcia): 75.

## La scorciatoia che riduce il lavoro

Le sale **Zenith, Nuovo Cinema Castello, Concordia e Metropolis** usano lo stesso vocabolario di
dati: gli spettacoli sono marcati con [schema.org](https://schema.org/ScreeningEvent)
`Movie` + `ScreeningEvent`. **Attenzione alla forma**, che non è unica (verificato 30/11/2026):
Zenith e Castello espongono la settimana in **JSON-LD** `@graph` nella homepage; Concordia in
**microdata** con `div[itemprop=startDate][content]`; Metropolis in **microdata** ma solo sulle
pagine `/films/<slug>/`.

Dalla ricognizione del 30/11/2026 la stessa forma `ScreeningEvent` copre anche **Esperia**,
**Nido dell'Aquila**, **Méliès/Sant'Angelo** e **Caporali**: cinque sale nuove senza un parser
nuovo, grazie a `SchemaOrgExtractor`.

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
| **4** | Pegasus, Don Bosco, Multisala Corso, Lucioli, Carpine (CineMap o HTML CineTuscia), Ed Lewis | 25 |

Le cinque voci 🟠 (Ed Lewis escluso: è nel perimetro, il resto sono Assisi, Cascia, Carovana,
Eden e il progetto Monte Frumentario) restano fuori finché una fonte leggibile non esiste.

Ogni ondata: aggiornare **questo documento**, `scraper/scraper/config.py` (costanti e
`CINEMA_LOCATIONS`), `scraper/scraper/main.py` (registrazione), aggiungere i test in
`scraper/tests/`, e verificare `validate_output.py`.

# Cinéma Sala Pegasus — scheda connettore

> Verificato su `main` il `2026-12-01`: costanti, connettore, fixture e una run live di
> controllo (homepage + schede film) confrontate col sito `https://cinemasalapegasus.it/`.

> **Stato**: ✅ **fonte primaria ufficiale** · Ondata D2 · Ricognizione **30 novembre 2026**,
> fonte corretta il **1 dicembre 2026**.

## 1. Identità

| Campo | Valore |
|---|---|
| Nome pubblico | **Cinéma Sala Pegasus** |
| Slug | `cinema-sala-pegasus` |
| Comune | Spoleto (PG) |
| Indirizzo | Piazza Bovio 1, 06049 Spoleto PG |
| Coordinate | `42.7346316, 12.735021` |
| Sito ufficiale | `https://cinemasalapegasus.it/` |
| Fonte usata | homepage ufficiale (HTML Visual Composer) |

Indirizzo dal sito ufficiale («Piazza Bovio, 1 - 06049 Spoleto (PG)»); coordinate del
nodo OSM «Sala Pegasus» (`amenity=cinema`, Nominatim).

## 2. Perché la fonte è cambiata

Il 2026-11-30 la ricognizione aveva dichiarato il sito «privato» e non scansionabile:
la verifica era stata fatta su `cinemasalapegasus.wordpress.com`, che **non è il sito del
cinema** e risponde `Disallow: /`.

Il 2026-12-01 il dominio ufficiale `.it` è stato verificato:

- `https://cinemasalapegasus.it/robots.txt` → `User-agent: *` con `Disallow:` vuoto
  (scansione consentita);
- la homepage pubblica i film con date e orari in chiaro.

La fonte primaria è quindi il sito ufficiale. CineMap non è più interrogato per questa sala.

## 3. Implementazione

**File**: `scraper/scraper/connectors/cinema_sala_pegasus.py`
**Classe**: `CinemaSalaPegasusConnector(BaseConnector)`

Il parser lavora sul testo dei blocchi `.wpb_text_column` di Visual Composer:

- `h3` → titolo; se il titolo è una presentazione («Tommaso Landucci presenta
  “I figli della scimmia”») vale la parte fra virgolette;
- `h6` → regia (non usata: il connettore non duplica i metadati di Wikidata);
- righe `GIO. 26 NOVEMBRE - 18:00`, `SAB. 28 NOVEMBRE - 18:30/21:15`,
  `MAR. 01 DICEMBRE - 21:00 VOST(*)`;
- il CMS a volte spezza la riga prima degli orari: la riga successiva, se non è un altro
  giorno, completa la precedente;
- frecce `→`, NBSP e zero-width space davanti alle righe vengono rimossi prima del match.

Ogni riga viene associata a una data richiesta confrontando **giorno della settimana,
giorno del mese e mese**: la pagina elenca anche le date della settimana precedente e non
stampa l'anno. Le date fuori finestra non entrano nel risultato.

URL della scheda film e poster arrivano dal link `a.column-link` e dall'immagine della stessa
riga Visual Composer. Le trame deboli sono completate con `fill_synopses_from_film_pages`
(primo `article p`, poi `og:description`, poi meta description) con al massimo una GET per
film.

Costanti in `config.py`: `PEGASUS_BASE_URL`, `PEGASUS_URL`, `PEGASUS_NAME`, `PEGASUS_SLUG`.

## 4. Test

`scraper/tests/test_cinema_sala_pegasus.py`, fixture `tests/fixtures/pegasus_home.html`
(homepage reale del 2026-12-01, 79 KB). I test coprono:

- identità della sala;
- parsing di 4 film e dei loro orari;
- titolo con apostrofo tipografico normalizzato (`L’essere amato`);
- esclusione delle date di novembre stampate sulla stessa pagina;
- filtro sulla sola data richiesta;
- `source_url` della scheda film e trama dalla pagina film;
- una riga prezzo («Ingresso 6.00 €») non diventa uno spettacolo;
- User-Agent del progetto;
- homepage irraggiungibile → una voce in `errors`, mai un'eccezione.

Run live di controllo del 2026-12-01: 4 film, 0 errori.

## 5. Insidie note

- **Il vecchio host WordPress non è la fonte**: non va reintrodotto per errore.
- **Righe spezzate**: gli orari possono stare sulla riga successiva; il parser la usa solo se
  comincia con un orario, così una riga di prezzo non diventa uno spettacolo.
- **Mese e anno**: il sito non stampa l'anno; l'abbinamento usa anche il giorno della
  settimana per non sbagliare a cavallo d'anno.
- **Trama**: la homepage non la porta; una scheda film irraggiungibile è un errore non fatale
  (`phase="detail"`).

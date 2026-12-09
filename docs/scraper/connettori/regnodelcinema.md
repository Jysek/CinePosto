# Il Regno del Cinema — piattaforma Creaweb/Webtic

> Verificato su `main` (`66a41c0`) il `2026-12-09`. Censimento: una GET per sala,
> User-Agent del progetto, 1 req/s. Fixture: `tests/fixtures/census/`.

## Sale

| Sala | Slug | URL della pagina | Stato |
|---|---|---|---|
| Cinema Moretto (Brescia) | `cinema-moretto-brescia` | `https://www.ilregnodelcinema.com/moretto/` | coperta |
| Multisala Oz (Brescia) | `multisala-oz-brescia` | `https://www.ilregnodelcinema.com/multisalaoz/` | coperta |
| Sociale (Brescia) | `sociale-brescia` | `https://www.ilregnodelcinema.com/sociale/` | `pending`, stesso schema da verificare |
| Multisala Portanova (Crema) | `multisala-portanova-crema` | `https://www.ilregnodelcinema.com/multisalaportanova/` | `pending`, stesso schema da verificare |
| Cinema Teatro Delfino (Milano) | `cinema-teatro-delfino-milano` | `https://www.ilregnodelcinema.com/eliseo/infocinema.php` | `pending`: il portale non pubblica orari in quella pagina |

Il connettore è `RegnoDelCinemaConnector` (`scraper/scraper/connectors/platform_regnodelcinema.py`),
sottoclasse sottile dell'estrattore condiviso `CreawebConnector` (`creaweb.py`).

## Tecnica

Il tema **Creaweb/Webtic** pubblica l'intera settimana in una sola pagina:

- ogni film è un `div.filmContainer` (`oddFilm`/`evenFilm`);
- il titolo sta in `.datiFilm .titolo`, con il prefisso promozionale `NEW!` (rimosso);
- regia, genere e durata stanno in `.regia`, `.genere`, `.durata`, con l'etichetta
  `<strong>Regia:</strong>` ecc. da togliere; la durata `127'` diventa `127 min`;
- la locandina è `.locandina img[src]` (relativa, risolta contro la pagina);
- gli orari stanno in `ul.orari > li`: `.dayName` («Mercoledì 09/12», senza anno) e
  `span.orario_` («11:00»).

**Una GET per sala copre tutta la finestra**: il filtro per data è nel parser, non
una richiesta per giorno. L'anno si ricava dalla finestra richiesta (la pagina non
lo scrive): si prova ogni anno candidato e si tiene solo la data che cade davvero
nella finestra. Al cambio d'anno (`01/01` con finestra 2027) la riga non viene
inventata.

`parse_schedule` è puro e non solleva: un blocco senza titolo o senza orari validi
viene scartato con un warning; una pagina senza blocchi è una **sala muta** (lista
vuota, nessun errore). Le code di sala (`| FILM IN INGLESE`, `- V.M.14`) restano nel
titolo pubblicato: sono la forma che la sala mostra.

## Fixture e test

| Fixture | Contenuto | Film |
|---|---|---:|
| `census/regnodelcinema_moretto_2026-12-09.html` | settimana 09–15/12 | 23 |
| `census/regnodelcinema_oz_2026-12-09.html` | settimana 09–16/12 | 32 |
| `census/regnodelcinema_delfino_2026-12-09.html` | portale senza orari | 0 |

`tests/test_platform_regnodelcinema.py` copre: Moretto con metadati e orari,
filtro su una data, tre sale con slug distinti (Delfino muta), 403 senza retry,
User-Agent del progetto, cambio d'anno e pagina vuota.

## Limiti e regole

- `robots.txt`: il server risponde `200` con la home (soft 404), nessuna regola
  `Disallow`. La pagina di sala è pubblica e non richiede login.
- Delfino e le due sale non campionate restano `pending` nel registro: il
  connettore è pronto, manca la fixture che ne provi il markup di sala.
- Il tema è un contratto di piattaforma, non un tema per-sito: le classi CSS sono
  accettabili qui perché condivise da due catene e coperte da fixture; un restyling
  rompe i test e va ri-registrato, non aggiustato al buio.
- `robots.txt` e censimento sono del `2026-12-09`; la pagina Delfino è il motivo per
  cui il connettore deve degradare a lista vuota e non a errore.

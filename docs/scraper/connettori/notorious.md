# Notorious Cinemas — piattaforma Creaweb/Webtic

> Verificato su `main` (`66a41c0`) il `2026-12-09`. Censimento: una GET per sala,
> User-Agent del progetto, 1 req/s. Fixture: `tests/fixtures/census/`.

## Sale

| Sala | Slug | URL della pagina | Stato |
|---|---|---|---|
| Notorious Cinemas Cagliari | `notorious-cinemas-cagliari-cagliari` | `https://www.notoriouscinemas.it/cagliari/index.php` | coperta |
| Notorious Cinemas Rovigo | `notorious-cinemas-rovigo-rovigo` | `https://www.notoriouscinemas.it/rovigo/index.php` | coperta |
| Notorius Cinemas Sesto San Giovanni | `notorius-cinemas-sesto-san-giovanni` | `https://www.notoriouscinemas.it/sestosangiovanni/index.php` | `pending`, stesso schema |
| Notorius Cinemas Fiume Veneto | `notorius-cinemas-fiume-veneto` | `https://www.notoriouscinemas.it/fiumeveneto/index.php` | `pending`, stesso schema |
| Notorius Cinemas Gloria (Milano) | `notorius-cinemas-gloria-milano` | `https://www.notoriouscinemas.it/gloria/index.php` | `pending`, stesso schema |

Il connettore è `NotoriousCinemasConnector`
(`scraper/scraper/connectors/platform_notorious.py`), sottoclasse sottile di
`CreawebConnector`. Lo schema di URL è `/<sala>/index.php`, uno per cinema.

## Tecnica

Stesso tema **Creaweb/Webtic** del Regno del Cinema: `div.filmContainer`,
`.datiFilm .titolo`, `.regia`, `.genere`, `.durata`, `.locandina img`, e
`ul.orari > li` con `.dayName` + `span.orario_`. Una GET per cinema copre la
settimana pubblicata; il filtro per data e la risoluzione dell'anno stanno in
`parse_schedule` (`creaweb.py`), non in una richiesta per giorno.

Le due fixture mostrano solo il giorno del censimento (09/12): il tema espone solo
i giorni che la sala ha pubblicato, e il parser non inventa gli altri.

## Fixture e test

| Fixture | Contenuto | Film |
|---|---|---:|
| `census/notorious_cagliari_2026-12-09.html` | 09/12 | 19 |
| `census/notorious_rovigo_2026-12-09.html` | 09/12 | 18 |

`tests/test_platform_notorious.py` copre le due sale con slug distinti, il titolo
«DETECTIVE CONAN - L'ANGELO RIBELLE DELL'AUTOSTRADA» e gli orari diversi (Cagliari
17:05, Rovigo 17:00 del 09/12). Nessuna richiesta live.

## Limiti e regole

- `robots.txt`: `404 Not Found`, nessuna restrizione pubblicata.
- Le tre sale non campionate restano `pending`: lo schema di URL è identico, ma
  senza fixture non si dichiara coperta una sala.
- Il tema è condiviso con il Regno del Cinema: una modifica al markup rompe
  entrambi i connettori e i rispettivi test. La scheda del Regno documenta la
  struttura completa; qui si documenta solo la differenza (URL e sale).

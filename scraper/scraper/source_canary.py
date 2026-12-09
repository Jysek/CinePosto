"""Canarino offline delle fonti: record per sala, marcatori e calcolo del silenzio.

Seconda parte dello sprint «fiducia dati»: una voce per ciascuna delle 30 sale di
`CINEMA_LOCATIONS`, con l'URL della fonte che il connettore legge davvero, un
marcatore strutturale da cercare nella pagina e, dove il repository ha una
fixture, il numero di film che il parser della sala produce su quella fixture.

I conteggi non sono inventati: vengono dallo stesso parser/estruttore usato dai
test dei connettori (`tests/test_source_canary.py` li riesegue offline). Le due
sale senza fixture nel repository (PostModernissimo e UCI) restano a solo
marcatore: decisione 16 del brief, nessuna GET nuova.

Il modulo è autonomo e senza rete: importabile e testabile con fixture e un
filesystem temporaneo. La cadenza attesa non è duplicata a mano, viene letta da
`SOURCE_CADENCE` in `config.py`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import json
import logging
from pathlib import Path
import re

from scraper.config import (
    ASTRA_GUBBIO_NAME,
    ASTRA_GUBBIO_SLUG,
    ASTRA_GUBBIO_URL,
    ASTRA_SAN_GIUSTINO_NAME,
    ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL,
    ASTRA_SAN_GIUSTINO_SLUG,
    CAPORALI_NAME,
    CAPORALI_SLUG,
    CAPORALI_URL,
    CARPINE_NAME,
    CARPINE_SLUG,
    CINEGATTI_CARPINE_URL,
    CINEGATTI_MELIES_URL,
    CINEGATTI_SANTANGELO_URL,
    CINEMA_ZENITH_NAME,
    CINEMA_ZENITH_SLUG,
    CINEMA_ZENITH_URL,
    CINEMAP_CORCIANO_URL,
    CINEMAP_DON_BOSCO_URL,
    CLARICI_MOVIES_URL,
    CLARICI_POLITEAMA_NAME,
    CLARICI_POLITEAMA_SLUG,
    CLARICI_SUPERCINEMA_NAME,
    CLARICI_SUPERCINEMA_SLUG,
    CONCORDIA_NAME,
    CONCORDIA_SLUG,
    CONCORDIA_URL,
    DON_BOSCO_NAME,
    DON_BOSCO_SLUG,
    ED_LEWIS_EVENTI_URL,
    ED_LEWIS_NAME,
    ED_LEWIS_SLUG,
    ESPERIA_NAME,
    ESPERIA_SLUG,
    ESPERIA_URL,
    FRAU_NAME,
    FRAU_PROGRAMMAZIONE_URL,
    FRAU_SLUG,
    HISTORY_DIR,
    LUCIOLI_INDEX_URL,
    LUCIOLI_NAME,
    LUCIOLI_SLUG,
    MELIES_NAME,
    MELIES_SLUG,
    METROPOLIS_NAME,
    METROPOLIS_SLUG,
    METROPOLIS_URL,
    MONICELLI_NAME,
    MONICELLI_SLUG,
    MONICELLI_URL,
    MULTISALA_CORSO_NAME,
    MULTISALA_CORSO_SLUG,
    MULTISALA_CORSO_URL,
    NIDO_NAME,
    NIDO_SLUG,
    NIDO_URL,
    NOTORIOUS_CAGLIARI_NAME,
    NOTORIOUS_CAGLIARI_SLUG,
    NOTORIOUS_CAGLIARI_URL,
    NOTORIOUS_ROVIGO_NAME,
    NOTORIOUS_ROVIGO_SLUG,
    NOTORIOUS_ROVIGO_URL,
    NUOVO_CASTELLO_NAME,
    NUOVO_CASTELLO_SLUG,
    NUOVO_CASTELLO_URL,
    PEGASUS_NAME,
    PEGASUS_SLUG,
    PEGASUS_URL,
    POSTMOD_CINEMA_NAME,
    POSTMOD_CINEMA_SLUG,
    POSTMOD_CINEMA_URL,
    REGNODELCINEMA_MORETTO_NAME,
    REGNODELCINEMA_MORETTO_SLUG,
    REGNODELCINEMA_MORETTO_URL,
    REGNODELCINEMA_OZ_NAME,
    REGNODELCINEMA_OZ_SLUG,
    REGNODELCINEMA_OZ_URL,
    RIDOTTO_NAME,
    RIDOTTO_SLUG,
    RIDOTTO_URL,
    SANTANGELO_NAME,
    SANTANGELO_SLUG,
    SOURCE_CADENCE,
    SOURCE_SILENCE_DAYS,
    THE_SPACE_CINEMA_NAME,
    THE_SPACE_CINEMA_SLUG,
    THE_SPACE_TERNI_ID,
    THE_SPACE_TERNI_NAME,
    THE_SPACE_TERNI_SLUG,
    UCI_CINEMA_NAME,
    UCI_CINEMA_SLUG,
    UCI_PROGRAMMING_URL,
    thespace_films_url,
)

logger = logging.getLogger(__name__)

# Nome degli snapshot storici: `movies_YYYY-MM-DD.json` in `HISTORY_DIR`.
_SNAPSHOT_RE = re.compile(r"^movies_(\d{4}-\d{2}-\d{2})\.json$")


@dataclass(frozen=True)
class SourceCanary:
    """Una fonte sorvegliata: URL, marcatore, cadenza e conteggio atteso offline.

    `fixture` e `expected_films` sono `None` solo per le sale senza fixture nel
    repository (PostModernissimo e UCI): la struttura resta coperta, il numero
    di film non è verificabile offline.
    """

    slug: str
    label: str
    url: str
    marker: str
    cadence: str
    fixture: str | None = None
    expected_films: int | None = None


# L'ordine è quello di `CINEMA_LOCATIONS` in `config.py`: il test lo confronta
# insieme per slug. Gli URL sono le costanti di `config.py`, mai stringhe
# duplicate; il marcatore è il contenitore/ancora strutturale del parser, scelto
# per restare presente anche quando la sala non pubblica spettacoli.
#
# `expected_films` è il numero di `Film` che il parser della sala produce sulla
# fixture indicata, con la finestra usata dal test del connettore. I commenti
# accanto alle voci dicono quale fixture prova il marcatore.
CANARY_SOURCES: tuple[SourceCanary, ...] = (
    SourceCanary(
        slug=POSTMOD_CINEMA_SLUG,
        label=POSTMOD_CINEMA_NAME,
        url=POSTMOD_CINEMA_URL,
        # Marcatore dal connettore (payload RSC di Next.js): niente fixture nel repo.
        marker="self.__next_f.push",
        cadence=SOURCE_CADENCE[POSTMOD_CINEMA_SLUG],
        # Marcatore dal connettore, non verificato offline.
    ),
    SourceCanary(
        slug=THE_SPACE_CINEMA_SLUG,
        label=THE_SPACE_CINEMA_NAME,
        url=CINEMAP_CORCIANO_URL,
        marker="MovieTheater",
        cadence=SOURCE_CADENCE[THE_SPACE_CINEMA_SLUG],
        # L'API ufficiale non ha una fixture: offline si prova il ripiego CineMap,
        # l'unica pagina The Space di Corciano registrata (cinemap_corciano...).
        fixture="cinemap_corciano_2026-11-29.json",
        expected_films=3,
    ),
    SourceCanary(
        slug=THE_SPACE_TERNI_SLUG,
        label=THE_SPACE_TERNI_NAME,
        url=thespace_films_url(THE_SPACE_TERNI_ID),
        marker='"result"',
        cadence=SOURCE_CADENCE[THE_SPACE_TERNI_SLUG],
        # Marcatore e conteggio in thespace_terni_films_2026-09-19.json: la
        # fixture è la risposta dell'API, non la pagina venue HTML.
        fixture="thespace_terni_films_2026-09-19.json",
        expected_films=2,
    ),
    SourceCanary(
        slug=UCI_CINEMA_SLUG,
        label=UCI_CINEMA_NAME,
        url=UCI_PROGRAMMING_URL,
        # Marcatore dal connettore (busta JSON dell'API programming): niente fixture.
        marker='"data"',
        cadence=SOURCE_CADENCE[UCI_CINEMA_SLUG],
        # Marcatore dal connettore, non verificato offline. L'URL resta il template
        # `programming/{date}`: chi farà la GET live sostituirà la data.
    ),
    SourceCanary(
        slug=CINEMA_ZENITH_SLUG,
        label=CINEMA_ZENITH_NAME,
        url=CINEMA_ZENITH_URL,
        marker="application/ld+json",
        cadence=SOURCE_CADENCE[CINEMA_ZENITH_SLUG],
        # Marcatore e conteggio in zenith_week.html (fallback settimanale).
        fixture="zenith_week.html",
        expected_films=4,
    ),
    SourceCanary(
        slug=NUOVO_CASTELLO_SLUG,
        label=NUOVO_CASTELLO_NAME,
        url=NUOVO_CASTELLO_URL,
        marker="application/ld+json",
        cadence=SOURCE_CADENCE[NUOVO_CASTELLO_SLUG],
        # Marcatore e conteggio in castello_home.html.
        fixture="castello_home.html",
        expected_films=5,
    ),
    SourceCanary(
        slug=CONCORDIA_SLUG,
        label=CONCORDIA_NAME,
        url=CONCORDIA_URL,
        marker="application/ld+json",
        cadence=SOURCE_CADENCE[CONCORDIA_SLUG],
        # Marcatore e conteggio in concordia_home.html.
        fixture="concordia_home.html",
        expected_films=2,
    ),
    SourceCanary(
        slug=METROPOLIS_SLUG,
        label=METROPOLIS_NAME,
        url=METROPOLIS_URL,
        # La home del 2026-12-05 non ha piu' `<main id="primary">`: le card film
        # sono `<li itemscope itemtype=".../Movie">` con `itemprop="url"`, che e'
        # anche cio' che il connettore legge per la scoperta in due fasi. Il
        # marcatore sta in entrambe le fixture note (vecchia e live).
        marker="schema.org/Movie",
        cadence=SOURCE_CADENCE[METROPOLIS_SLUG],
        # La home porta le card (marcatore), gli orari stanno nella scheda Serpenti.
        fixture="metropolis_home.html",
        expected_films=1,
    ),
    SourceCanary(
        slug=ESPERIA_SLUG,
        label=ESPERIA_NAME,
        url=ESPERIA_URL,
        marker="application/ld+json",
        cadence=SOURCE_CADENCE[ESPERIA_SLUG],
        # Marcatore e conteggio in esperia_home_2026-12-03.html.
        fixture="esperia_home_2026-12-03.html",
        expected_films=5,
    ),
    SourceCanary(
        slug=NIDO_SLUG,
        label=NIDO_NAME,
        url=NIDO_URL,
        marker="application/ld+json",
        cadence=SOURCE_CADENCE[NIDO_SLUG],
        # Marcatore e conteggio in nido_home.html.
        fixture="nido_home.html",
        expected_films=4,
    ),
    SourceCanary(
        slug=MELIES_SLUG,
        label=MELIES_NAME,
        url=CINEGATTI_MELIES_URL,
        marker='id="prog_table"',
        cadence=SOURCE_CADENCE[MELIES_SLUG],
        # Marcatore e conteggio in cinegatti_melies_2026-12-03.html.
        fixture="cinegatti_melies_2026-12-03.html",
        expected_films=3,
    ),
    SourceCanary(
        slug=SANTANGELO_SLUG,
        label=SANTANGELO_NAME,
        url=CINEGATTI_SANTANGELO_URL,
        marker='id="prog_table"',
        cadence=SOURCE_CADENCE[SANTANGELO_SLUG],
        # Marcatore in cinegatti_santangelo_2026-12-05.html: settimana vuota, 0 film.
        fixture="cinegatti_santangelo_2026-12-05.html",
        expected_films=0,
    ),
    SourceCanary(
        slug=CLARICI_POLITEAMA_SLUG,
        label=CLARICI_POLITEAMA_NAME,
        url=CLARICI_MOVIES_URL,
        marker='"cinemas"',
        cadence=SOURCE_CADENCE[CLARICI_POLITEAMA_SLUG],
        # Marcatore e conteggio in clarici_movies.json (chiave Politeama).
        fixture="clarici_movies.json",
        expected_films=6,
    ),
    SourceCanary(
        slug=CLARICI_SUPERCINEMA_SLUG,
        label=CLARICI_SUPERCINEMA_NAME,
        url=CLARICI_MOVIES_URL,
        marker='"cinemas"',
        cadence=SOURCE_CADENCE[CLARICI_SUPERCINEMA_SLUG],
        # Stessa fixture: 4 film per la chiave Supercinema.
        fixture="clarici_movies.json",
        expected_films=4,
    ),
    SourceCanary(
        slug=ASTRA_GUBBIO_SLUG,
        label=ASTRA_GUBBIO_NAME,
        url=ASTRA_GUBBIO_URL,
        marker="movie-tabs",
        cadence=SOURCE_CADENCE[ASTRA_GUBBIO_SLUG],
        # Marcatore e conteggio in astra_home.html.
        fixture="astra_home.html",
        expected_films=4,
    ),
    SourceCanary(
        slug=CAPORALI_SLUG,
        label=CAPORALI_NAME,
        url=CAPORALI_URL,
        marker="application/ld+json",
        cadence=SOURCE_CADENCE[CAPORALI_SLUG],
        # Marcatore e conteggio in caporali_home.html.
        fixture="caporali_home.html",
        expected_films=4,
    ),
    SourceCanary(
        slug=FRAU_SLUG,
        label=FRAU_NAME,
        url=FRAU_PROGRAMMAZIONE_URL,
        marker="in-programmazione",
        cadence=SOURCE_CADENCE[FRAU_SLUG],
        # Marcatore in sala_frau_programmazione.html; orari in sala_frau_film.html.
        fixture="sala_frau_programmazione.html",
        expected_films=1,
    ),
    SourceCanary(
        slug=PEGASUS_SLUG,
        label=PEGASUS_NAME,
        url=PEGASUS_URL,
        marker="wpb_row",
        cadence=SOURCE_CADENCE[PEGASUS_SLUG],
        # Marcatore e conteggio in pegasus_home.html.
        fixture="pegasus_home.html",
        expected_films=4,
    ),
    SourceCanary(
        slug=MONICELLI_SLUG,
        label=MONICELLI_NAME,
        url=MONICELLI_URL,
        marker="wp-content",
        cadence=SOURCE_CADENCE[MONICELLI_SLUG],
        # Marcatore e conteggio in monicelli_home.html.
        fixture="monicelli_home.html",
        expected_films=3,
    ),
    SourceCanary(
        slug=DON_BOSCO_SLUG,
        label=DON_BOSCO_NAME,
        url=CINEMAP_DON_BOSCO_URL,
        marker="application/ld+json",
        cadence=SOURCE_CADENCE[DON_BOSCO_SLUG],
        # Marcatore in donbosco_cinemap.html: scheda CineMap senza ScreeningEvent.
        fixture="donbosco_cinemap.html",
        expected_films=0,
    ),
    SourceCanary(
        slug=MULTISALA_CORSO_SLUG,
        label=MULTISALA_CORSO_NAME,
        url=MULTISALA_CORSO_URL,
        marker="view-filmday",
        cadence=SOURCE_CADENCE[MULTISALA_CORSO_SLUG],
        # Marcatore in multisala_corso_home.html; orari in multisala_corso_film.html.
        fixture="multisala_corso_home.html",
        expected_films=1,
    ),
    SourceCanary(
        slug=LUCIOLI_SLUG,
        label=LUCIOLI_NAME,
        url=LUCIOLI_INDEX_URL,
        marker="movies-grid",
        cadence=SOURCE_CADENCE[LUCIOLI_SLUG],
        # Marcatore in lucioli_home.html; schede in lucioli_fjord/bellissima.html.
        fixture="lucioli_home.html",
        expected_films=2,
    ),
    SourceCanary(
        slug=CARPINE_SLUG,
        label=CARPINE_NAME,
        url=CINEGATTI_CARPINE_URL,
        marker='id="prog_table"',
        cadence=SOURCE_CADENCE[CARPINE_SLUG],
        # Marcatore in cinegatti_carpine.html: sala senza orari, 0 film.
        fixture="cinegatti_carpine.html",
        expected_films=0,
    ),
    SourceCanary(
        slug=ASTRA_SAN_GIUSTINO_SLUG,
        label=ASTRA_SAN_GIUSTINO_NAME,
        url=ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL,
        marker="view-eventi-astra",
        cadence=SOURCE_CADENCE[ASTRA_SAN_GIUSTINO_SLUG],
        # Marcatore nell'archivio 2025; il connettore resta sulla pagina corrente.
        fixture="astra_san_giustino_eventi_2026-12-05.html",
        expected_films=3,
    ),
    SourceCanary(
        slug=ED_LEWIS_SLUG,
        label=ED_LEWIS_NAME,
        url=ED_LEWIS_EVENTI_URL,
        marker="explore-info",
        cadence=SOURCE_CADENCE[ED_LEWIS_SLUG],
        # Marcatore e conteggio in ed_lewis_eventi_2026-12-05.html (pagina 1).
        fixture="ed_lewis_eventi_2026-12-05.html",
        expected_films=2,
    ),
    SourceCanary(
        slug=RIDOTTO_SLUG,
        label=RIDOTTO_NAME,
        url=RIDOTTO_URL,
        marker="application/ld+json",
        cadence=SOURCE_CADENCE[RIDOTTO_SLUG],
        # Marcatore e conteggio in ridotto_assisi_programmazione.html.
        fixture="ridotto_assisi_programmazione.html",
        expected_films=3,
    ),
    SourceCanary(
        slug=REGNODELCINEMA_MORETTO_SLUG,
        label=REGNODELCINEMA_MORETTO_NAME,
        url=REGNODELCINEMA_MORETTO_URL,
        marker="filmContainer",
        cadence=SOURCE_CADENCE[REGNODELCINEMA_MORETTO_SLUG],
        # Marcatore e conteggio in census/regnodelcinema_moretto_2026-12-09.html.
        fixture="census/regnodelcinema_moretto_2026-12-09.html",
        expected_films=23,
    ),
    SourceCanary(
        slug=REGNODELCINEMA_OZ_SLUG,
        label=REGNODELCINEMA_OZ_NAME,
        url=REGNODELCINEMA_OZ_URL,
        marker="filmContainer",
        cadence=SOURCE_CADENCE[REGNODELCINEMA_OZ_SLUG],
        # Marcatore e conteggio in census/regnodelcinema_oz_2026-12-09.html.
        fixture="census/regnodelcinema_oz_2026-12-09.html",
        expected_films=32,
    ),
    SourceCanary(
        slug=NOTORIOUS_CAGLIARI_SLUG,
        label=NOTORIOUS_CAGLIARI_NAME,
        url=NOTORIOUS_CAGLIARI_URL,
        marker="filmContainer",
        cadence=SOURCE_CADENCE[NOTORIOUS_CAGLIARI_SLUG],
        # Marcatore e conteggio in census/notorious_cagliari_2026-12-09.html.
        fixture="census/notorious_cagliari_2026-12-09.html",
        expected_films=19,
    ),
    SourceCanary(
        slug=NOTORIOUS_ROVIGO_SLUG,
        label=NOTORIOUS_ROVIGO_NAME,
        url=NOTORIOUS_ROVIGO_URL,
        marker="filmContainer",
        cadence=SOURCE_CADENCE[NOTORIOUS_ROVIGO_SLUG],
        # Marcatore e conteggio in census/notorious_rovigo_2026-12-09.html.
        fixture="census/notorious_rovigo_2026-12-09.html",
        expected_films=18,
    ),
)


def _snapshot_date(path: Path) -> date | None:
    """Data dello snapshot dal nome del file, oppure None se non riconosciuto."""
    match = _SNAPSHOT_RE.match(path.name)
    if match is None:
        return None
    try:
        return date.fromisoformat(match.group(1))
    except ValueError:
        return None


def _showing_dates(payload: object, slug: str) -> set[date]:
    """Date con uno spettacolo della sala; ValueError se lo snapshot è malformato."""
    if not isinstance(payload, dict):
        raise ValueError("radice non è un oggetto")
    films = payload.get("films")
    if not isinstance(films, list):
        raise ValueError("campo `films` assente o non lista")
    dates: set[date] = set()
    for film in films:
        if not isinstance(film, dict):
            raise ValueError("film non è un oggetto")
        present_in = film.get("present_in")
        if not isinstance(present_in, list):
            raise ValueError("campo `present_in` assente o non lista")
        for showing in present_in:
            if not isinstance(showing, dict):
                raise ValueError("showing non è un oggetto")
            if showing.get("cinema_slug") != slug:
                continue
            raw_date = showing.get("date")
            if not isinstance(raw_date, str):
                raise ValueError("data dello showing non è una stringa")
            dates.add(date.fromisoformat(raw_date))
    return dates


def silence_days(slug: str, today: date, history_dir: Path = HISTORY_DIR) -> int | None:
    """Giorni dall'ultimo spettacolo della sala, o None se non è valutabile.

    Legge gli snapshot `movies_*.json` e usa la data più recente con uno showing
    della sala. Restituisce `0` se c'è uno spettacolo oggi (o in una data futura
    già pubblicata). Se la history copre meno di `SOURCE_SILENCE_DAYS` giorni
    restituisce `None`: il silenzio non è giudicabile. Con history sufficiente ma
    nessuno showing trovato restituisce l'ampiezza della finestra osservata, come
    limite inferiore del silenzio. Gli snapshot malformati vengono saltati con un
    warning, senza sollevare.
    """
    history_dir = Path(history_dir)
    snapshot_dates: list[date] = []
    showing_dates: set[date] = set()

    for path in sorted(history_dir.glob("movies_*.json")):
        snapshot_date = _snapshot_date(path)
        if snapshot_date is None:
            logger.warning("Snapshot ignorato, nome non riconosciuto: %s", path)
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            showing_dates.update(_showing_dates(payload, slug))
        except (OSError, UnicodeDecodeError, ValueError, TypeError) as exc:
            logger.warning("Snapshot ignorato, non leggibile: %s (%s)", path, exc)
            continue
        snapshot_dates.append(snapshot_date)

    if not snapshot_dates:
        return None

    coverage_days = (today - min(snapshot_dates)).days
    if coverage_days < SOURCE_SILENCE_DAYS:
        return None

    if not showing_dates:
        return coverage_days

    return max(0, (today - max(showing_dates)).days)

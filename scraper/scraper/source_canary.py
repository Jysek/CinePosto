"""Canarino offline delle fonti: record per sala e calcolo del silenzio.

Parte 1 dello sprint «fiducia dati»: descrive le quattro fonti toccate dai passi
precedenti (Astra San Giustino, Ed Lewis, Méliès, Sant'Angelo) con un marcatore
strutturale da cercare nell'HTML, e misura da quanti giorni una sala non pubblica
spettacoli leggendo gli snapshot locali `output/history/movies_*.json`.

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
    ASTRA_SAN_GIUSTINO_NAME,
    ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL,
    ASTRA_SAN_GIUSTINO_SLUG,
    CINEGATTI_MELIES_URL,
    CINEGATTI_SANTANGELO_URL,
    ED_LEWIS_EVENTI_URL,
    ED_LEWIS_NAME,
    ED_LEWIS_SLUG,
    HISTORY_DIR,
    MELIES_NAME,
    MELIES_SLUG,
    SANTANGELO_NAME,
    SANTANGELO_SLUG,
    SOURCE_CADENCE,
    SOURCE_SILENCE_DAYS,
)

logger = logging.getLogger(__name__)

# Nome degli snapshot storici: `movies_YYYY-MM-DD.json` in `HISTORY_DIR`.
_SNAPSHOT_RE = re.compile(r"^movies_(\d{4}-\d{2}-\d{2})\.json$")


@dataclass(frozen=True)
class SourceCanary:
    """Una fonte sorvegliata: URL, marcatore strutturale e cadenza attesa."""

    slug: str
    label: str
    url: str
    marker: str
    cadence: str


# Le quattro fonti toccate dai passi 7-8 e dal D+7 di Méliès. Gli URL arrivano
# dalle costanti di `config.py`; il marcatore è un frammento letterale presente
# anche quando la sala non pubblica spettacoli (per CineGatti è il contenitore
# del palinsesto, che resta vuoto con `prog_no_shows`).
CANARY_SOURCES: tuple[SourceCanary, ...] = (
    SourceCanary(
        slug=ASTRA_SAN_GIUSTINO_SLUG,
        label=ASTRA_SAN_GIUSTINO_NAME,
        url=ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL,
        marker="view-eventi-astra",
        cadence=SOURCE_CADENCE[ASTRA_SAN_GIUSTINO_SLUG],
    ),
    SourceCanary(
        slug=ED_LEWIS_SLUG,
        label=ED_LEWIS_NAME,
        url=ED_LEWIS_EVENTI_URL,
        marker="explore-info",
        cadence=SOURCE_CADENCE[ED_LEWIS_SLUG],
    ),
    SourceCanary(
        slug=MELIES_SLUG,
        label=MELIES_NAME,
        url=CINEGATTI_MELIES_URL,
        marker='id="prog_table"',
        cadence=SOURCE_CADENCE[MELIES_SLUG],
    ),
    SourceCanary(
        slug=SANTANGELO_SLUG,
        label=SANTANGELO_NAME,
        url=CINEGATTI_SANTANGELO_URL,
        marker='id="prog_table"',
        cadence=SOURCE_CADENCE[SANTANGELO_SLUG],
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

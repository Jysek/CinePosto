"""Connettore Cinema Teatro Astra (San Giustino): eventi datati della view Drupal.

`astrazioni.net` è un Drupal 7 (tema `sunrise`): la pagina `/programmazione/` espone la
view `view-eventi-astra`, ma non è una tabella di orari. Il markup reale raggruppa gli
eventi per data con un'intestazione `h3` (`gg/mm/aaaa`); sotto ogni intestazione stanno
uno o più blocchi `.views-field-nothing`, con il titolo in `h4 > a` e l'orario nel
`span[property="dc:date"]` (attributo `content` ISO 8601, testo `HH:MM` come ripiego).
Il sito non espone né microdata né JSON-LD `ScreeningEvent`, quindi serve un parser
dedicato all'HTML: si usano le classi strutturali di Views (`view-eventi-astra`,
`views-field-nothing`, `dc:date`), non quelle del tema, che cambiano con i restyling.

Fixture `astra_san_giustino_eventi_2026-12-05.html` (registrata il 2026-12-05): è la
pagina `/programmazione/archivio` con gli eventi del 2025, usata solo per esercitare il
parser sul markup reale. Il 2026-12-05 la `/programmazione/` corrente era vuota in 2
pagine su 3: una view senza gruppi `h3` restituisce `[]` («nessuna programmazione
osservata»). Un contenitore assente o blocchi evento senza titolo/data diventano invece
errori di parsing, così una rottura del markup non passa silenziosa.
"""

from __future__ import annotations

from datetime import date
import logging
import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
import requests

from scraper.config import (
    ASTRA_SAN_GIUSTINO_BASE_URL,
    ASTRA_SAN_GIUSTINO_NAME,
    ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL,
    ASTRA_SAN_GIUSTINO_SLUG,
    PROJECT_USER_AGENT,
    get_week_dates,
)
from scraper.connectors.base import BaseConnector
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult, Showing
from scraper.normalizer import normalize_title

logger = logging.getLogger(__name__)

# Contenitore della view (classe di Views, presente anche a view vuota): serve a
# distinguere «nessun evento pubblicato» da «pagina cambiata».
_VIEW_SELECTOR = ".view-eventi-astra"
# Intestazione che apre il gruppo di eventi di una data (`gg/mm/aaaa`).
_DATE_HEADING = "h3"
# Blocco di un singolo evento dentro il gruppo datato.
_EVENT_CLASS = "views-field-nothing"
# Titolo del blocco: nel markup reale è il link dentro `h4`; restano i ripieghi sulle
# altre intestazioni e sul campo titolo di Views.
_TITLE_SELECTORS = ("h4 a", "h1 a, h2 a, h3 a, h5 a, h6 a", ".views-field-title a")

_NUMERIC_DATE_RE = re.compile(r"\b(?P<day>\d{1,2})/(?P<month>\d{1,2})(?:/(?P<year>\d{2,4}))?\b")
_TIME_RE = re.compile(r"\b(?P<hour>[01]?\d|2[0-3])[:.](?P<minute>[0-5]\d)\b")
# Orario dentro il valore ISO di `dc:date` (es. `2025-12-16T21:00:00+00:00`).
_ISO_TIME_RE = re.compile(r"T(?P<hour>[01]\d|2[0-3]):(?P<minute>[0-5]\d)")


class CinemaAstraSanGiustinoConnector(BaseConnector):
    """Connettore con parser dedicato sulla view degli eventi di `astrazioni.net`."""

    @property
    def cinema_name(self) -> str:
        """Nome pubblico del cinema (da config)."""
        return ASTRA_SAN_GIUSTINO_NAME

    @property
    def cinema_slug(self) -> str:
        """Slug stabile del cinema (da config)."""
        return ASTRA_SAN_GIUSTINO_SLUG

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Legge la pagina `Programmazione` e converte i gruppi datati in film con orari.

        Gli errori di rete/parsing non sollevano: finiscono in `ScrapeResult.errors`
        (fase `scrape` o `parse`) così una fonte rotta non blocca la run complessiva.
        """
        target_dates = dates or get_week_dates()
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            page_html = retry_request(
                "get", ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL, session, label="ASTRA-SAN-GIUSTINO"
            ).text
        except Exception as exc:
            logger.error("Astra San Giustino scrape failed: %s", exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "scrape", url=ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL))
            return ScrapeResult(errors=errors)

        try:
            films = parse_astra_programmazione(
                page_html,
                target_dates,
                cinema_name=self.cinema_name,
                cinema_slug=self.cinema_slug,
            )
        except Exception as exc:
            logger.error("Astra San Giustino parse failed: %s", exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "parse", url=ASTRA_SAN_GIUSTINO_PROGRAMMAZIONE_URL))
            return ScrapeResult(errors=errors)

        return ScrapeResult(films=films, errors=errors)

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """Nessun metadato extra: la view porta solo titolo, data e orario."""
        return None


def parse_astra_programmazione(
    page_html: str,
    dates: list[str],
    *,
    cinema_name: str = ASTRA_SAN_GIUSTINO_NAME,
    cinema_slug: str = ASTRA_SAN_GIUSTINO_SLUG,
) -> list[Film]:
    """Converte i gruppi datati della view `view-eventi-astra` in `Film` con i loro orari.

    Regole, per non inventare dati:
    - la data del gruppo è l'`h3` nel formato `gg/mm[/aaaa]`; un evento fuori finestra
      non produce mai uno showing;
    - il titolo è il link dentro `h4` (con ripiego sulle altre intestazioni): senza
      titolo il blocco si scarta;
    - gli orari sono quelli del `dc:date` (attributo ISO o testo `HH:MM`); orario
      assente = `times` vuoto, non un orario inventato.

    Una view presente con blocchi evento ma nessuno leggibile solleva `ValueError`: è un
    cambio di markup, non una settimana vuota. Una view senza blocchi restituisce `[]`.
    """
    soup = BeautifulSoup(page_html, "lxml")
    container = soup.select_one(_VIEW_SELECTOR)
    if container is None:
        raise ValueError(f"contenitore della view assente: {_VIEW_SELECTOR}")

    wanted = set(dates)
    grouped: dict[str, dict] = {}
    event_blocks = 0
    readable_blocks = 0
    current_heading = None

    # I blocchi evento sono annidati in un `<div>` fratello dell'`h3` della data: si
    # percorre la view in ordine di documento e si ricorda l'ultima intestazione vista.
    for node in container.find_all([_DATE_HEADING, "div"]):
        if node.name == _DATE_HEADING:
            current_heading = node
            continue
        if _EVENT_CLASS not in (node.get("class") or []):
            continue
        event_blocks += 1
        title = _block_title(node)
        candidates = _date_candidates(current_heading.get_text(" ", strip=True)) if current_heading is not None else []
        if not title or not candidates:
            continue
        readable_blocks += 1
        iso_date = _match_window_date(candidates, wanted)
        if iso_date is None:
            continue
        key = normalize_title(title)
        if not key:
            continue
        slot = grouped.setdefault(key, {"title": title, "showings": {}})["showings"].setdefault(
            iso_date, {"times": set(), "url": None}
        )
        slot["times"].update(_block_times(node))
        slot["url"] = slot["url"] or _block_url(node)

    if event_blocks and readable_blocks == 0:
        raise ValueError(f"{event_blocks} blocchi evento senza titolo o data riconoscibili")

    return [_film_from_group(key, entry, cinema_name, cinema_slug) for key, entry in sorted(grouped.items())]


def _film_from_group(key: str, entry: dict, cinema_name: str, cinema_slug: str) -> Film:
    """Costruisce il `Film` da un gruppo di showings già aggregati per data."""
    showings = [
        Showing(
            cinema=cinema_name,
            cinema_slug=cinema_slug,
            date=iso_date,
            times=sorted(slot["times"]),
            source_url=slot["url"],
        )
        for iso_date, slot in sorted(entry["showings"].items())
    ]
    return Film(title=entry["title"], title_normalized=key, present_in=showings)


def _block_title(block) -> str | None:
    """Titolo dell'evento: intestazione linkata del blocco (markup reale: `h4 > a`)."""
    for selector in _TITLE_SELECTORS:
        for element in block.select(selector):
            text = _clean_text(element.get_text(" ", strip=True))
            if text:
                return text
    return None


def _block_times(block) -> list[str]:
    """Orari `HH:MM` del blocco: prima `dc:date` (ISO o testo), poi il testo del blocco."""
    times: set[str] = set()
    for element in block.select('[property="dc:date"]'):
        content = element.get("content") or ""
        match = _ISO_TIME_RE.search(content) or _TIME_RE.search(element.get_text(" ", strip=True))
        if match:
            times.add(f"{int(match.group('hour')):02d}:{match.group('minute')}")
    if not times:
        text = block.get_text(" ", strip=True)
        times = {f"{int(m.group('hour')):02d}:{m.group('minute')}" for m in _TIME_RE.finditer(text)}
    return sorted(times)


def _block_url(block) -> str | None:
    """URL assoluto del link dell'evento: prima `h4`, poi il primo link interno al blocco."""
    anchors = []
    header = block.select_one("h4 a[href]")
    if header is not None:
        anchors.append(header)
    anchors.extend(block.find_all("a", href=True))
    for anchor in anchors:
        absolute = urljoin(ASTRA_SAN_GIUSTINO_BASE_URL + "/", anchor["href"].strip())
        if urlparse(absolute).netloc == urlparse(ASTRA_SAN_GIUSTINO_BASE_URL).netloc:
            return absolute
    return None


def _date_candidates(text: str) -> list[tuple[int, int, int | None]]:
    """Coppie giorno/mese (con anno opzionale) trovate nel testo dell'intestazione."""
    candidates = []
    for match in _NUMERIC_DATE_RE.finditer(text):
        candidate = (int(match.group("day")), int(match.group("month")), _parse_year(match.group("year")))
        if _is_calendar_date(*candidate):
            candidates.append(candidate)
    return candidates


def _parse_year(raw: str | None) -> int | None:
    """Anno della data: `2026` → 2026, `26` → 2026, assente → None."""
    if not raw:
        return None
    value = int(raw)
    return value + 2000 if value < 100 else value


def _is_calendar_date(day: int, month: int, year: int | None) -> bool:
    """True se giorno/mese/anno formano una data reale (scarta 31/02, 00/13...)."""
    try:
        date(year or 2000, month, day)
    except ValueError:
        return False
    return True


def _match_window_date(candidates: list[tuple[int, int, int | None]], wanted: set[str]) -> str | None:
    """Prima data candidata che cade in una delle date richieste (ISO), altrimenti None.

    Il confronto è su giorno/mese (e anno, quando presente): così una data senza anno
    trova il giorno corrispondente della finestra corrente senza aritmetica sugli anni.
    """
    for iso_date in sorted(wanted):
        current = date.fromisoformat(iso_date)
        for day, month, year in candidates:
            if (day, month) != (current.day, current.month):
                continue
            if year is not None and year != current.year:
                continue
            return iso_date
    return None


def _clean_text(text: str) -> str:
    """Spazi compattati e testo vuoto ridotto a stringa vuota."""
    return re.sub(r"\s+", " ", text).strip()

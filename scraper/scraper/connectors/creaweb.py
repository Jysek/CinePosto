"""Piattaforma Creaweb/Webtic: un solo estrattore per le catene che la usano.

Il tema Creaweb (lo stesso dei portali `ilregnodelcinema.com` e
`notoriouscinemas.it`) pubblica l'intera settimana del cinema in una sola
pagina: ogni film è un `div.filmContainer` con titolo, regia, genere, durata e
locandina, e gli orari stanno in `ul.orari > li`, una riga per giorno
(`.dayName` «Mercoledì 09/12») con gli `span.orario_`. Da qui la regola della
GET unica: una richiesta per sala copre tutta la finestra richiesta, senza una
chiamata per data.

`parse_schedule` è puro (nessun I/O, nessuna eccezione per markup inatteso) e
`CreawebConnector` è il connettore condiviso: le sale si distinguono solo per
nome, slug e URL della pagina.
"""

from __future__ import annotations

from datetime import date
import logging
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from bs4.element import Tag
import requests

from scraper.config import PROJECT_USER_AGENT, get_week_dates
from scraper.connectors.base import BaseConnector
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import Film, ScrapeResult, Showing
from scraper.normalizer import normalize_duration, normalize_genres, normalize_title

logger = logging.getLogger(__name__)

# «Mercoledì 09/12»: la pagina pubblica solo giorno e mese, l'anno si ricava
# dalla finestra richiesta (vedi `_resolve_date`).
_DAY_MONTH_RE = re.compile(r"(\d{1,2})\s*/\s*(\d{1,2})")

# Orario pubblicato in forma 24h; un valore fuori intervallo non è un orario.
_TIME_RE = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")

# Prefisso promozionale dell'etichetta «NEW!»: non fa parte del titolo. Le altre
# code («| FILM IN INGLESE», «- V.M.14») restano: sono la forma pubblicata.
_NEW_PREFIX_RE = re.compile(r"^\s*NEW!\s*", re.IGNORECASE)


def parse_schedule(
    html_text: str,
    *,
    cinema_name: str,
    cinema_slug: str,
    page_url: str,
    today: str,
    dates: list[str] | None = None,
) -> list[Film]:
    """Estrae i film di una pagina Creaweb per la finestra di date richiesta.

    Non fa I/O e non solleva per markup inatteso: un blocco che non si riesce a
    leggere viene saltato con un warning, una pagina senza blocchi restituisce
    `[]` (sala muta, non errore).

    Args:
        html_text: HTML della pagina del cinema, già scaricato.
        cinema_name: nome pubblico da assegnare agli Showing.
        cinema_slug: slug stabile da assegnare agli Showing.
        page_url: URL della pagina, base per locandine e `source_url`.
        today: data odierna ISO (YYYY-MM-DD).
        dates: date da coprire; None = usa `get_week_dates(today)`.
    """
    window = dates if dates is not None else get_week_dates(date.fromisoformat(today))
    wanted = set(window)
    # Il tema non scrive l'anno nell'orario: si tenta con gli anni della finestra
    # più quello di `today`, coprendo il cambio d'anno (01/01 con finestra 2027).
    years = sorted({int(iso_date[:4]) for iso_date in window} | {date.fromisoformat(today).year})

    soup = BeautifulSoup(html_text or "", "lxml")
    films: list[Film] = []
    for card in soup.select("div.filmContainer"):
        try:
            film = _parse_film(
                card,
                cinema_name=cinema_name,
                cinema_slug=cinema_slug,
                page_url=page_url,
                years=years,
                wanted=wanted,
            )
        except Exception as exc:
            logger.warning("Creaweb: blocco film scartato per markup inatteso: %s", exc)
            continue
        if film is not None:
            films.append(film)
    return films


def _parse_film(
    card: Tag,
    *,
    cinema_name: str,
    cinema_slug: str,
    page_url: str,
    years: list[int],
    wanted: set[str],
) -> Film | None:
    """Un `div.filmContainer` → Film, o None se manca titolo o orari validi."""
    title_element = card.select_one(".datiFilm .titolo")
    if title_element is None:
        return None
    title = _NEW_PREFIX_RE.sub("", title_element.get_text(" ", strip=True)).strip()
    if not title:
        return None

    showings = _parse_showings(
        card,
        cinema_name=cinema_name,
        cinema_slug=cinema_slug,
        page_url=page_url,
        years=years,
        wanted=wanted,
    )
    if not showings:
        return None

    poster = _poster_url(card, page_url)
    return Film(
        title=title,
        title_normalized=normalize_title(title),
        present_in=showings,
        poster=poster,
        description=None,
        genres=normalize_genres(_labeled_text(card.select_one(".genere"), "Genere")),
        duration=normalize_duration(_labeled_text(card.select_one(".durata"), "Durata")),
        director=_labeled_text(card.select_one(".regia"), "Regia"),
        source_poster=poster,
    )


def _parse_showings(
    card: Tag,
    *,
    cinema_name: str,
    cinema_slug: str,
    page_url: str,
    years: list[int],
    wanted: set[str],
) -> list[Showing]:
    """Una riga `ul.orari > li` valida → uno Showing; le righe fuori finestra si scartano."""
    showings: list[Showing] = []
    for row in card.select("ul.orari > li"):
        day_name = row.select_one(".dayName")
        if day_name is None:
            continue
        match = _DAY_MONTH_RE.search(day_name.get_text(" ", strip=True))
        if match is None:
            continue
        iso_date = _resolve_date(int(match.group(1)), int(match.group(2)), years, wanted)
        if iso_date is None:
            continue
        times = _parse_times(row)
        if not times:
            continue
        showings.append(
            Showing(
                cinema=cinema_name,
                cinema_slug=cinema_slug,
                date=iso_date,
                times=times,
                source_url=page_url,
            )
        )
    return showings


def _resolve_date(day: int, month: int, years: list[int], wanted: set[str]) -> str | None:
    """L'anno che mette (giorno, mese) dentro la finestra richiesta, o None.

    Il tema pubblica solo «Mercoledì 09/12»: si prova ogni anno candidato e si
    tiene quello per cui la data esiste davvero e cade in `wanted`. Nessun
    candidato = riga scartata: meglio nessuno spettacolo che uno con l'anno
    sbagliato, soprattutto a cavallo del 31/12.
    """
    for year in years:
        try:
            candidate = date(year, month, day)
        except ValueError:
            continue
        if candidate.isoformat() in wanted:
            return candidate.isoformat()
    return None


def _parse_times(row: Tag) -> list[str]:
    """Tutti gli `span.orario_` validi della riga, in ordine e senza duplicati."""
    times: list[str] = []
    for time_element in row.select("span.orario_"):
        match = _TIME_RE.match(time_element.get_text(strip=True))
        if match is None:
            continue
        value = f"{int(match.group(1)):02d}:{match.group(2)}"
        if value not in times:
            times.append(value)
    return times


def _labeled_text(element: Tag | None, label: str) -> str | None:
    """Testo del campo senza l'etichetta forte («Regia: Tony Gilroy» → «Tony Gilroy»)."""
    if element is None:
        return None
    text = re.sub(rf"^\s*{label}\s*:\s*", "", element.get_text(" ", strip=True), flags=re.IGNORECASE)
    return text or None


def _poster_url(card: Tag, page_url: str) -> str | None:
    """Locandina assoluta risolta contro la pagina del cinema; None se assente."""
    image = card.select_one(".locandina img[src]")
    source = image.get("src") if image is not None else None
    if not source:
        return None
    return urljoin(page_url, str(source).strip())


class CreawebConnector(BaseConnector):
    """Connettore condiviso delle sale sul tema Creaweb/Webtic.

    Una sola GET alla pagina del cinema: il tema espone l'intera settimana
    pubblicata, quindi il filtro per data avviene in `parse_schedule` e non con
    una richiesta per giorno. Gli errori di rete/HTTP non sollevano: il singolo
    cinema resta muto ma la run prosegue (contratto di `BaseConnector`).
    """

    def __init__(self, name: str, slug: str, url: str, label: str) -> None:
        """Args:
        name: nome pubblico del cinema, va negli Showing.
        slug: slug stabile del registro, chiave in CINEMA_LOCATIONS e nel DB.
        url: pagina del cinema con il palinsesto settimanale.
        label: prefisso dei log che identifica la piattaforma.
        """
        self._name = name
        self._slug = slug
        self._url = url
        self._label = label

    @property
    def cinema_name(self) -> str:
        """Nome pubblico di questa istanza."""
        return self._name

    @property
    def cinema_slug(self) -> str:
        """Slug stabile di questa istanza."""
        return self._slug

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """GET unica della pagina cinema, poi parsing puro per la finestra richiesta."""
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept": "text/html"})
        try:
            response = retry_request("get", self._url, session, label=self._label)
            films = parse_schedule(
                response.text,
                cinema_name=self.cinema_name,
                cinema_slug=self.cinema_slug,
                page_url=self._url,
                today=today,
                dates=dates,
            )
        except Exception as exc:
            logger.error("%s: scrape fallito per %s: %s", self._label, self._url, exc)
            return ScrapeResult(errors=[make_error(self.cinema_name, exc, "scrape", url=self._url)])
        return ScrapeResult(films=films)

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """Il tema non espone una scheda film utile: nessun dettaglio da arricchire."""
        return None

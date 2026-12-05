"""Connettore Sala Cinema Ed Lewis (Montone): eventi del Comune filtrati per sala.

La sala non ha un sito proprio e non è su CineMap: la fonte pubblica più stabile è
l'elenco eventi del Comune di Montone (`comune.montone.pg.it/eventi`). La pagina è un
Laravel con isola Vue: gli eventi non sono HTML server-side ma il JSON passato al
componente `<explore-info :contents="[...]">`. Il parser legge quell'attributo (già
de-escaped da BeautifulSoup), tiene solo gli eventi che parlano di «Ed Lewis» o di
«cinema» nel titolo, nell'abstract o nel permalink, e ne ricava titolo e data.

**Fonte fragile, dichiarata**: è un elenco di eventi comunali, non una programmazione
cinematografica. La pagina incorpora solo i primi eventi del menu (`total="207"` al
2026-12-05) e il resto vive dietro `load-url` (`/menu/2619123/carica?page=N`, JSON
`{"data": [...]}`): il connettore legge fino a `ED_LEWIS_MAX_PAGES` pagine e
`ED_LEWIS_MAX_EVENTS` eventi, deduplicati per `id`. Se una pagina successiva fallisce
rete, status o JSON, resta la prima pagina con un warning e nessun errore in
`ScrapeResult`; senza `load-url` legge solo la prima pagina.

`infoable.start_date` è un timestamp UTC (`Z`) e viene convertito in Europe/Rome; una
settimana senza eventi della sala produce `[]` senza eccezioni («nessuna programmazione
osservata»). Una pagina senza l'elemento `explore-info` è invece un errore di parsing.
"""

from __future__ import annotations

from datetime import datetime
import html
import json
import logging
import re
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup
import requests

from scraper.config import (
    ED_LEWIS_EVENTI_URL,
    ED_LEWIS_MAX_EVENTS,
    ED_LEWIS_MAX_PAGES,
    ED_LEWIS_NAME,
    ED_LEWIS_SLUG,
    PROJECT_USER_AGENT,
    get_week_dates,
)
from scraper.connectors.base import BaseConnector
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult, Showing
from scraper.normalizer import normalize_title

logger = logging.getLogger(__name__)

_ROME = ZoneInfo("Europe/Rome")
# Componente Vue che porta gli eventi: il nome viene dal markup del sito comunale.
_EVENT_NODE = "explore-info"
_EVENT_ATTRIBUTE = ":contents"
# Un evento è della sala se parla di «Ed Lewis» o, più genericamente, di cinema.
_CINEMA_KEYWORDS = ("ed lewis", "cinema")


class CinemaEdLewisConnector(BaseConnector):
    """Connettore sull'elenco eventi del Comune, filtrato per la sala Ed Lewis."""

    @property
    def cinema_name(self) -> str:
        """Nome pubblico della sala (da config)."""
        return ED_LEWIS_NAME

    @property
    def cinema_slug(self) -> str:
        """Slug stabile della sala (da config)."""
        return ED_LEWIS_SLUG

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Legge gli eventi comunali e tiene solo quelli della sala nella finestra.

        Gli errori di rete/parsing non sollevano: finiscono in `ScrapeResult.errors`
        (fase `scrape` o `parse`) così una fonte rotta non blocca la run complessiva.
        """
        target_dates = dates or get_week_dates()
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            page_html = retry_request("get", ED_LEWIS_EVENTI_URL, session, label="ED-LEWIS").text
        except Exception as exc:
            logger.error("Ed Lewis scrape failed: %s", exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "scrape", url=ED_LEWIS_EVENTI_URL))
            return ScrapeResult(errors=errors)

        try:
            events = collect_ed_lewis_events(page_html, session)
            films = parse_ed_lewis_events(
                page_html,
                target_dates,
                cinema_name=self.cinema_name,
                cinema_slug=self.cinema_slug,
                events=events,
            )
        except Exception as exc:
            logger.error("Ed Lewis parse failed: %s", exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "parse", url=ED_LEWIS_EVENTI_URL))
            return ScrapeResult(errors=errors)

        return ScrapeResult(films=films, errors=errors)

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """Nessun metadato extra: l'evento comunale non è una scheda film."""
        return None


def parse_ed_lewis_events(
    page_html: str,
    dates: list[str],
    *,
    cinema_name: str = ED_LEWIS_NAME,
    cinema_slug: str = ED_LEWIS_SLUG,
    events: list | None = None,
) -> list[Film]:
    """Tiene gli eventi «Ed Lewis»/cinema con inizio nelle date richieste.

    `events`, se passato, è la lista già raccolta da più pagine (i test possono
    fonderla senza costruire HTML finto); altrimenti si legge da `page_html`.
    Gli eventi sono deduplicati per `id` (o chiave di ripiego) prima del filtro.
    Ogni evento diventa un `Film` con uno `Showing` per data locale; due eventi con lo
    stesso titolo nello stesso giorno uniscono gli orari. Senza `start_date` valida,
    senza data in finestra o senza parole chiave, l'evento si scarta: niente date o
    orari inventati. Una lista eventi vuota restituisce `[]`.
    """
    raw_events = events if events is not None else _events_payload(page_html)
    wanted = set(dates)
    grouped: dict[str, dict] = {}

    for event in _dedupe_events(raw_events):
        if not isinstance(event, dict) or not _mentions_cinema(event):
            continue
        title = _clean_text(event.get("title"))
        start = _local_start(event)
        if not title or start is None:
            continue
        iso_date = start.date().isoformat()
        if iso_date not in wanted:
            continue
        key = normalize_title(title)
        if not key:
            continue
        slot = grouped.setdefault(key, {"title": title, "showings": {}})["showings"].setdefault(
            iso_date, {"times": set(), "url": None}
        )
        if _has_time(event, start):
            slot["times"].add(start.strftime("%H:%M"))
        slot["url"] = slot["url"] or _event_url(event)

    return [_film_from_group(key, entry, cinema_name, cinema_slug) for key, entry in sorted(grouped.items())]


def _events_payload(page_html: str) -> list:
    """Lista eventi dal prop `:contents` del componente, o `ValueError` se manca."""
    soup = BeautifulSoup(page_html, "lxml")
    node = soup.find(_EVENT_NODE)
    if node is None:
        raise ValueError(f"elemento {_EVENT_NODE} assente: struttura dell'elenco eventi cambiata")
    raw = node.get(_EVENT_ATTRIBUTE)
    if not raw:
        raise ValueError(f"attributo {_EVENT_ATTRIBUTE} assente su {_EVENT_NODE}")
    payload = json.loads(raw)
    if not isinstance(payload, list):
        raise ValueError(f"{_EVENT_ATTRIBUTE} non è una lista di eventi")
    return payload


def collect_ed_lewis_events(page_html: str, session: requests.Session) -> list:
    """Eventi della prima pagina più le successive dietro `load-url`, deduplicati.

    Senza `load-url` restituisce solo gli eventi incorporati nella pagina 1. Con
    `load-url` chiede `?page=N` per N da 2 a `ED_LEWIS_MAX_PAGES`, si ferma quando
    una pagina torna meno eventi della prima (ultima pagina) o quando supera
    `ED_LEWIS_MAX_EVENTS`. Una pagina successiva rotta (rete, status, JSON non
    valido) produce un warning e interrompe la paginazione: la pagina 1 resta.
    """
    events = _events_payload(page_html)
    load_url = _load_url(page_html)
    if not load_url:
        return _dedupe_events(events)

    page_size = len(events)
    collected = list(events)
    page = 2
    while page <= ED_LEWIS_MAX_PAGES and len(collected) < ED_LEWIS_MAX_EVENTS:
        url = _page_url(load_url, page)
        page_events = _fetch_page_events(url, session)
        if page_events is None:
            break
        collected.extend(page_events)
        if not page_events or len(page_events) < page_size:
            break
        page += 1

    return _dedupe_events(collected)[:ED_LEWIS_MAX_EVENTS]


def _fetch_page_events(url: str, session: requests.Session) -> list | None:
    """Eventi di una pagina successiva; None (con warning) se la pagina è rotta."""
    try:
        response = retry_request("get", url, session, label="ED-LEWIS")
        payload = response.json()
    except Exception as exc:
        logger.warning("Ed Lewis: pagina successiva ignorata (%s): %s", url, exc)
        return None
    page_events = _payload_events(payload)
    if page_events is None:
        logger.warning("Ed Lewis: pagina successiva ignorata (%s): JSON senza lista eventi", url)
    return page_events


def _payload_events(payload: object) -> list | None:
    """Lista eventi da `{"data": [...]}` o da una lista JSON nuda; None se invalida."""
    data = payload.get("data") if isinstance(payload, dict) else payload
    return data if isinstance(data, list) else None


def _load_url(page_html: str) -> str | None:
    """URL del caricamento paginato dichiarato dal componente, se presente."""
    node = BeautifulSoup(page_html, "lxml").find(_EVENT_NODE)
    value = node.get("load-url") if node is not None else None
    return value if isinstance(value, str) and value.strip() else None


def _page_url(load_url: str, page: int) -> str:
    """Aggiunge `page=N` all'URL di caricamento, rispettando una query esistente."""
    separator = "&" if "?" in load_url else "?"
    return f"{load_url}{separator}page={page}"


def _dedupe_events(events: list) -> list:
    """Prima occorrenza di ogni evento, deduplicata per `id` o chiave di ripiego."""
    merged: list = []
    seen: set = set()
    for event in events:
        key = _event_key(event)
        if key is None:
            merged.append(event)
            continue
        if key in seen:
            continue
        seen.add(key)
        merged.append(event)
    return merged


def _event_key(event: object):
    """Chiave stabile: `id` se c'è, altrimenti permalink/URL + titolo + data."""
    if not isinstance(event, dict):
        return None
    event_id = event.get("id")
    if event_id is not None and str(event_id).strip():
        return ("id", str(event_id))
    permalink = _clean_text(event.get("permalink")) or _clean_text(event.get("share_url")) or ""
    title = _clean_text(event.get("title")) or ""
    if not permalink and not title:
        return None
    infoable = event.get("infoable")
    raw_start = infoable.get("start_date") if isinstance(infoable, dict) else None
    start = raw_start.strip() if isinstance(raw_start, str) else ""
    return ("fallback", permalink, title, start)


def _mentions_cinema(event: dict) -> bool:
    """True se titolo, abstract o permalink parlano della sala o di cinema."""
    parts = [event.get("title"), event.get("abstract"), event.get("permalink"), event.get("share_url")]
    text = " ".join(part for part in parts if isinstance(part, str)).lower().replace("-", " ")
    return any(keyword in text for keyword in _CINEMA_KEYWORDS)


def _local_start(event: dict) -> datetime | None:
    """Inizio dell'evento in Europe/Rome; None se `start_date` manca o è malformata.

    Il sito comunale salva i timestamp in UTC (`Z`): senza la conversione un film
    delle 21:00 finirebbe alle 20:00 e potrebbe cambiare giorno a tarda sera.
    """
    infoable = event.get("infoable")
    raw = infoable.get("start_date") if isinstance(infoable, dict) else None
    if not isinstance(raw, str) or not raw.strip():
        return None
    try:
        start = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if start.tzinfo is None:
        return start.replace(tzinfo=_ROME)
    return start.astimezone(_ROME)


def _has_time(event: dict, start: datetime) -> bool:
    """False per gli eventi «tutto il giorno» o con inizio a mezzanotte (data senza orario)."""
    infoable = event.get("infoable")
    if isinstance(infoable, dict) and str(infoable.get("all_day", "0")) == "1":
        return False
    return start.strftime("%H:%M") != "00:00"


def _event_url(event: dict) -> str | None:
    """URL pubblico dell'evento, se il sito lo espone."""
    for field in ("share_url", "permalink"):
        value = event.get(field)
        if isinstance(value, str) and value.startswith(("http://", "https://")):
            return value
    return None


def _clean_text(value: object) -> str | None:
    """Testo de-escaped e con spazi compattati; None se vuoto."""
    if not isinstance(value, str):
        return None
    text = re.sub(r"\s+", " ", html.unescape(value)).strip()
    return text or None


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

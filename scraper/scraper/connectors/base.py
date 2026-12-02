"""Abstract base class for all cinema connectors."""

from __future__ import annotations

import abc
from dataclasses import replace
import logging
import re
from urllib.parse import urljoin, urlparse

import requests

from scraper.connectors.schema_org import extract_synopsis_from_html
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult
from scraper.normalizer import is_truncated_description, pick_fuller_description

logger = logging.getLogger(__name__)

# Sotto questa soglia un testo non è una trama ma un one-liner da homepage o una
# meta description tagliata: le sinossi vere delle sale stanno fra 200 e 880 char.
MIN_SYNOPSIS_CHARS = 150

# One-liner di Wikidata già cachati («film del 2026 diretto da…»): non sono trame.
_ONE_LINER_RE = re.compile(r"^(?:film del \d{4}\b|film diretto da\b)", re.IGNORECASE)


def is_weak_synopsis(text: str | None) -> bool:
    """True se il testo non è una trama utilizzabile.

    Debole = vuoto, più corto di `MIN_SYNOPSIS_CHARS`, troncato con i puntini di
    sospensione (meta description dei CMS) oppure one-liner che inizia con
    «film del <anno>» / «film diretto da».
    """
    if not text or not text.strip():
        return True
    stripped = text.strip()
    if len(stripped) < MIN_SYNOPSIS_CHARS:
        return True
    if is_truncated_description(stripped):
        return True
    return _ONE_LINER_RE.match(stripped) is not None


def safe_url(href: str | None, base_url: str) -> str | None:
    """URL http(s) assoluto, o None se non è un link utilizzabile.

    Condivisa dai connettori HTML che leggono link dal markup della fonte: il
    valore arriva da un confine non fidato, quindi si accettano solo schemi
    http(s) con un host. Il filtro sull'host del cinema resta a `_host_matches`.
    """
    if not href or not href.strip():
        return None
    absolute = urljoin(base_url, href.strip())
    parsed = urlparse(absolute)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None
    return absolute


def fill_synopses_from_film_pages(
    session: requests.Session,
    films: list[Film],
    *,
    cinema_name: str,
    label: str,
    base_url: str,
    errors: list[CinemaError] | None = None,
) -> None:
    """Sostituisce le trame deboli con il primo `article p` della pagina film.

    Una sola richiesta per film che ne ha bisogno (la lista arriva già filtrata
    per data). Gli errori di rete/parsing non sono fatali: warning nei log e,
    se il connettore passa `errors`, una voce in `ScrapeResult.errors`. La lista
    `films` viene aggiornata in place con `Film` nuovi (`replace`).

    `base_url` è il sito del cinema: gli URL di pagina film con un host diverso
    vengono scartati prima della GET. Il `source_url` arriva dal markup della
    fonte, quindi è un confine non fidato: senza questo filtro un `@id` ostile
    farebbe partire una richiesta verso host arbitrari (SSRF).
    """
    for index, film in enumerate(films):
        if not is_weak_synopsis(film.description):
            continue
        url = _film_page_url(film, base_url)
        if url is None:
            continue
        try:
            page_html = retry_request("get", url, session, label=label).text
            candidate = extract_synopsis_from_html(page_html)
        except Exception as exc:
            logger.warning("%s: trama non recuperata da %s: %s", label, url, exc)
            if errors is not None:
                errors.append(make_error(cinema_name, exc, "detail", url=url))
            continue
        if candidate and pick_fuller_description(candidate, film.description) == candidate:
            films[index] = replace(film, description=candidate)


def _film_page_url(film: Film, base_url: str) -> str | None:
    """URL della pagina film da leggere: il primo showing, se è dello stesso sito."""
    if not film.present_in:
        return None
    url = film.present_in[0].source_url
    if not url or not url.startswith(("http://", "https://")):
        return None
    if not _host_matches(url, base_url):
        logger.warning("Trama scartata: host non del cinema per %s", url)
        return None
    return url


def _host_matches(url: str, base_url: str) -> bool:
    """True se `url` appartiene al sito del cinema (`base_url`), www incluso.

    Il confronto è sul nome host completo (o suo sottodominio), mai per
    sottostringa: `cinemazenith.it.evil.example` non è il sito del cinema.
    """
    expected = _without_www(urlparse(base_url).hostname or "")
    host = _without_www(urlparse(url).hostname or "")
    if not expected or not host:
        return False
    return host == expected or host.endswith("." + expected)


def _without_www(host: str) -> str:
    """Nome host senza il prefisso `www.`, per confrontare la forma breve e quella lunga."""
    return host[4:] if host.startswith("www.") else host


class BaseConnector(abc.ABC):
    """Interfaccia comune dei connettori: un connettore per cinema (pattern Strategy).

    Contratto: `scrape()` NON deve sollevare per errori di rete/parsing —
    li raccoglie in `ScrapeResult.errors` così una fonte rotta non blocca
    le altre. Aggiungere un cinema = implementare questa classe in un nuovo
    file e registrarla in main.py.
    """

    @property
    @abc.abstractmethod
    def cinema_name(self) -> str:
        """Nome del cinema mostrato all'utente (es. "PostModernissimo")."""
        ...

    @property
    @abc.abstractmethod
    def cinema_slug(self) -> str:
        """Identificatore stabile del cinema, chiave in CINEMA_LOCATIONS e nel DB."""
        ...

    @abc.abstractmethod
    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Raccoglie la programmazione per le date richieste (default: prossimi 8 giorni).

        Args:
            today: data odierna ISO (YYYY-MM-DD), calcolata in Europe/Rome.
            dates: date da coprire; None = usa get_week_dates().
        """
        ...

    @abc.abstractmethod
    def fetch_film_detail(self, film_url: str) -> dict | None:
        """Recupera i metadati extra dalla pagina di dettaglio del film; None se non disponibili."""
        ...

"""UCI Cinemas connector: undocumented Cloud Run programming API."""

from __future__ import annotations

from collections.abc import Iterator
import html
import json
import logging
import re

from bs4 import BeautifulSoup
import requests

from scraper.config import (
    DEFAULT_USER_AGENT,
    UCI_BASE_URL,
    UCI_CINEMA_NAME,
    UCI_CINEMA_SLUG,
    UCI_PROGRAMMING_URL_TEMPLATE,
    UCI_THEATRE_API_SLUG,
)
from scraper.connectors.base import BaseConnector
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult, Showing
from scraper.normalizer import normalize_duration, normalize_genres, normalize_title, strip_c_a_suffix

logger = logging.getLogger(__name__)

# Tag che nelle descrizioni HTML dell'API aprono un nuovo paragrafo.
_BLOCK_BREAK_RE = re.compile(r"</p\s*>|<br\s*/?>|</div\s*>", re.IGNORECASE)
# Etichetta promozionale che l'API antepone ad alcune trame.
_ALT_CONTENT_PREFIX_RE = re.compile(r"^\s*CONTENUTO\s+ALTERNATIVO\s*[:\-]?\s*", re.IGNORECASE)
# Coda fissa sugli ingressi in sala: non fa parte della trama.
_MINUTES_WARNING_RE = re.compile(
    r"\s*Si\s+ricorda\s+che\s+il\s+film\s+inizi\w*\s+(?:circa\s+)?\d+\s+minut[oi].*$",
    re.IGNORECASE | re.DOTALL,
)

# schema.org: la pagina film porta un nodo `Movie` con durata ISO e regia.
_MOVIE_TYPE = "Movie"


def _strip_html(text: str) -> str:
    """Rimuove i tag HTML dalle descrizioni (l'API UCI le fornisce come HTML)."""
    return re.sub(r"<[^>]+>", "", html.unescape(text)).strip()


def _clean_description(raw: str) -> str | None:
    """Pulisce la descrizione HTML dell'API UCI.

    I blocchi HTML diventano paragrafi separati da `\\n\\n`, si toglie
    l'etichetta «CONTENUTO ALTERNATIVO» e la coda fissa sui minuti di
    ingresso, poi si collassano gli spazi dentro ogni paragrafo. Testo vuoto
    o di sola punteggiatura → None.
    """
    if not raw:
        return None
    text = _BLOCK_BREAK_RE.sub("\n\n", raw)
    text = _strip_html(text)
    text = _ALT_CONTENT_PREFIX_RE.sub("", text, count=1)
    text = _MINUTES_WARNING_RE.sub("", text)
    paragraphs = [re.sub(r"\s+", " ", paragraph).strip() for paragraph in text.split("\n\n")]
    cleaned = "\n\n".join(paragraph for paragraph in paragraphs if paragraph)
    return cleaned or None


def _iter_ld_nodes(payload: object) -> Iterator[dict]:
    """Cammina un payload JSON-LD gestendo liste e `@graph`."""
    nodes = [payload]
    while nodes:
        node = nodes.pop()
        if isinstance(node, dict):
            graph = node.get("@graph")
            if isinstance(graph, list):
                nodes.extend(graph)
            yield node
        elif isinstance(node, list):
            nodes.extend(node)


def _node_is_movie(node: dict) -> bool:
    """True se il nodo è un `Movie` (schema.org accetta anche l'URL completo)."""
    raw = node.get("@type")
    values = raw if isinstance(raw, list) else [raw]
    return any(
        isinstance(value, str) and value.rsplit("/", 1)[-1].rsplit(":", 1)[-1] == _MOVIE_TYPE for value in values
    )


def _director_name(value: object) -> str | None:
    """Nome del regista da stringa, oggetto con `name` o lista di oggetti."""
    if isinstance(value, list):
        names = [name for name in (_director_name(item) for item in value) if name]
        return ", ".join(names) or None
    if isinstance(value, dict):
        return _director_name(value.get("name"))
    if isinstance(value, str):
        return value.strip() or None
    return None


def _extract_detail_metadata(html_text: str) -> dict:
    """Estrae durata e regia dal JSON-LD `Movie` della pagina film UCI.

    L'API programming non porta né durata né regia: la pagina film le espone
    in un nodo `Movie` (`duration` ISO `PT*`, `director` stringa o oggetto con
    `name`). Poster e trama non servono qui. Ritorna `{}` se il markup manca o
    è illeggibile: è un arricchimento, mai un errore fatale.
    """
    for script in BeautifulSoup(html_text, "lxml").select('script[type="application/ld+json"]'):
        raw = script.string or script.get_text()
        if not raw or not raw.strip():
            continue
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            continue
        for node in _iter_ld_nodes(payload):
            if _node_is_movie(node):
                return {
                    "duration": normalize_duration(node.get("duration")),
                    "director": _director_name(node.get("director")),
                }
    return {}


class UCIConnector(BaseConnector):
    """Connettore di un cinema UCI — la stessa API Cloud Run per ogni teatro.

    Il teatro è parametrizzato per istanza: lo slug dell'API sceglie il palinsesto
    (`/api/theatres/{theatre}/programming/{date}`), nome e slug identificano la sala
    nel risultato. L'endpoint programming è stato ricavato dal traffico XHR del sito:
    può cambiare senza preavviso a ogni redeploy di UCI (rischio R-01 del risk
    assessment). Niente fallback browser: il sito è dietro protezioni anti-bot
    aggressive, l'API è l'unica via praticabile.
    """

    def __init__(
        self,
        theatre_slug: str = UCI_THEATRE_API_SLUG,
        name: str = UCI_CINEMA_NAME,
        slug: str = UCI_CINEMA_SLUG,
    ) -> None:
        """Args:
        theatre_slug: slug del teatro nell'API Cloud Run (default: Perugia).
        name: nome pubblico della sala, riportato sugli showings.
        slug: slug stabile della sala, chiave in CINEMA_LOCATIONS e nel DB.

        `_detail_cache` è per istanza: due teatri possono condividere lo slug di un
        film senza riusare la pagina film dell'altro.
        """
        self._theatre_slug = theatre_slug
        self._name = name
        self._slug = slug
        self._detail_cache: dict[str, dict] = {}

    @property
    def cinema_name(self) -> str:
        """Nome pubblico di questa istanza."""
        return self._name

    @property
    def cinema_slug(self) -> str:
        """Slug stabile di questa istanza."""
        return self._slug

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Interroga l'API programming per ogni data richiesta."""
        target_dates = dates or [today]
        return self._scrape_via_programming(today, target_dates)

    def _scrape_via_programming(self, today: str, dates: list[str]) -> ScrapeResult:
        """Una chiamata API per data; dedup dei film per titolo tra le date.

        L'API ritorna l'intero catalogo del cinema: il flag `not_today` marca i
        film senza proiezioni nella data richiesta e va filtrato. L'errore su
        una singola data non ferma le altre.
        """
        films: list[Film] = []
        seen_titles: dict[str, Film] = {}
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": DEFAULT_USER_AGENT, "Accept": "application/json"})

        for target_date in dates:
            url = UCI_PROGRAMMING_URL_TEMPLATE.format(theatre=self._theatre_slug, date=target_date)
            try:
                resp = retry_request("get", url, session, label="UCI")
                data = resp.json()
                api_movies = data.get("data", [])
                logger.info("UCI programming API returned %d movies for %s", len(api_movies), target_date)

                for movie_data in api_movies:
                    try:
                        # UCI returns all films in the catalogue; not_today flags those without today's screenings
                        if movie_data.get("not_today") is True:
                            continue
                        film = self._parse_programming_movie(movie_data, target_date)
                        if film:
                            key = film.title_normalized
                            if key in seen_titles:
                                seen_titles[key].present_in.extend(film.present_in)
                            else:
                                seen_titles[key] = film
                                films.append(film)
                    except Exception as exc:
                        logger.warning("UCI parse programming movie error: %s", exc)
                        errors.append(make_error(self.cinema_name, exc, "parse_programming_movie"))

            except Exception as exc:
                logger.error("UCI programming API scrape failed for %s: %s", target_date, exc, exc_info=True)
                errors.append(make_error(self.cinema_name, exc, "scrape", url=url))

        return ScrapeResult(films=films, errors=errors)

    def _parse_programming_movie(self, data: dict, today: str) -> Film | None:
        """Costruisce un Film dal JSON dell'API; None se senza titolo o senza showings.

        L'API non fornisce regista né durata: si leggono dalla pagina film, una
        richiesta per slug. Il titolo arriva con il suffisso di sala «C.A.», che
        non fa parte del titolo mostrato. Poster accettato solo se URL assoluto.
        """
        raw_title = data.get("title") or ""
        if not raw_title:
            return None
        title = strip_c_a_suffix(raw_title)

        slug = data.get("slug") or ""
        detail_url = f"{UCI_BASE_URL}/film/{slug}/" if slug else UCI_BASE_URL

        poster = data.get("poster") or data.get("top_image") or ""
        if poster and not poster.startswith("http"):
            poster = ""

        genres = normalize_genres(data.get("genres"))

        description = _clean_description(data.get("description") or "")

        showings = self._build_showings_from_screens(data.get("screens", []), today, detail_url, raw_title)

        if not showings:
            return None

        film = Film(
            title=title,
            title_normalized=normalize_title(title),
            present_in=showings,
            poster=poster or None,
            description=description,
            genres=genres,
            duration=None,
            director=None,
            source_poster=poster or None,
        )
        self._complete_from_detail(film, slug, detail_url)
        return film

    def _complete_from_detail(self, film: Film, slug: str, detail_url: str) -> None:
        """Completa durata e regia dalla pagina film, solo sui campi vuoti.

        La pagina film è la stessa per tutte le date: la cache per slug evita di
        riscaricarla. Un errore qui è non fatale — si logga e la run prosegue.
        """
        if (film.duration and film.director) or not slug:
            return
        if slug not in self._detail_cache:
            self._detail_cache[slug] = self._fetch_detail_metadata(detail_url)
        metadata = self._detail_cache[slug]
        if not film.duration:
            film.duration = metadata.get("duration")
        if not film.director:
            film.director = metadata.get("director")

    def _fetch_detail_metadata(self, detail_url: str) -> dict:
        """Scarica la pagina film e ne estrae durata/regia; `{}` se non disponibili."""
        try:
            session = requests.Session()
            session.headers.update({"User-Agent": DEFAULT_USER_AGENT, "Accept": "text/html"})
            resp = retry_request("get", detail_url, session, label="UCI")
            return _extract_detail_metadata(resp.text)
        except Exception as exc:
            logger.warning("UCI: metadati non disponibili da %s: %s", detail_url, exc)
            return {}

    def _build_showings_from_screens(self, screens: list, today: str, detail_url: str, raw_title: str) -> list[Showing]:
        """Appiattisce la struttura annidata `screens` dell'API in Showing.

        Struttura sorgente: lista di gruppi → {formato: [varianti]} → variante
        con lingua, sala e `performances` (una per orario). Si tengono solo le
        performance del giorno richiesto; il formato (es. "3D") finisce in
        session_attributes quando non coincide col nome della sala.

        `display_title` conserva il titolo grezzo dell'API (con «C.A.»): è la
        forma che la sala mostra, mentre `Film.title` resta senza suffisso.
        """
        showings: list[Showing] = []

        for screen_group in screens:
            if not isinstance(screen_group, dict):
                continue

            for fmt, variants in screen_group.items():
                if not isinstance(variants, list):
                    continue

                for variant in variants:
                    if not isinstance(variant, dict):
                        continue

                    lang_obj = variant.get("language") or {}
                    language = lang_obj.get("name") if isinstance(lang_obj, dict) else None

                    screen_obj = variant.get("screen") or {}
                    screen_name = screen_obj.get("name") if isinstance(screen_obj, dict) else fmt

                    performances = variant.get("performances") or []
                    times = []
                    for perf in performances:
                        if not isinstance(perf, dict):
                            continue
                        perf_day = perf.get("day", "")
                        if perf_day and perf_day != today:
                            continue
                        start = perf.get("actual_start_at") or ""
                        if start:
                            times.append(start)

                    times.sort()

                    showings.append(
                        Showing(
                            cinema=self.cinema_name,
                            cinema_slug=self.cinema_slug,
                            date=today,
                            times=times,
                            screen=screen_name,
                            source_url=detail_url,
                            language=language,
                            session_attributes=[fmt] if fmt and fmt != screen_name else [],
                            display_title=raw_title,
                        )
                    )

        return showings

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """Non implementato per UCI: l'API programming contiene già la descrizione."""
        return None

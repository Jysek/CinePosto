"""Connettore famiglia CineGatti: Méliès e Sant'Angelo da un solo adattatore.

Le due sale condividono la piattaforma `cinegatti.it` e hanno una pagina per sala
(`/sale/cinema-melies/`, `/sale/cinema-sant-angelo/`): stesso tema, stesso markup
microdata `ScreeningEvent` + `Movie`. Non serve un parser dedicato, quindi il
connettore è parametrizzato su nome, slug e URL e delega a
`SchemaOrgExtractor` (vedi `schema_org.py`).

Gli URL `.asp` che CineMap indicava per queste sale rispondono `404`
(verificato il 2026-11-30): la fonte buona è solo la pagina `/sale/<slug>/`.

`scrape()` non solleva per errori di rete/parsing: finiscono in
`ScrapeResult.errors` così una fonte rotta non blocca le altre sale.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
import logging
import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup
import requests

from scraper.config import CINEGATTI_BASE_URL, PROJECT_USER_AGENT, get_week_dates
from scraper.connectors.base import BaseConnector, fill_synopses_from_film_pages, safe_url
from scraper.connectors.schema_org import extract_screening_events, filter_films_to_dates
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult, Showing
from scraper.normalizer import normalize_title

logger = logging.getLogger(__name__)

# Etichetta comune nei log: le due sale si distinguono dal nome, non dal label.
_LABEL = "CINEGATTI"

# Il tema taglia i titoli lunghi con un'ellissi finale o con "???".
_TRUNCATED_TITLE_RE = re.compile(r"(?:\.\.\.|…|\?\?\?)\s*$")

# Prosa della scheda film: «Lunedì 07 [& giorno 08] proiezioni/spettacolo ore 16.00 - …».
# Il pattern è volutamente stretto: un giorno (o due) seguito dalla parola chiave e da
# orari numerici. «il film non è in programmazione» e «Vedi scheda per elenco spettacoli»
# non combaciano e restano fuori. Il giorno può non avere spazio dopo «ore» («ore15.00»).
_DAY_NAME = r"luned[iì]|marted[iì]|mercoled[iì]|gioved[iì]|venerd[iì]|sabato|domenica"
_DAY_BLOCK_RE = re.compile(
    r"\b(?:" + _DAY_NAME + r")\s+(?P<num1>\d{1,2})"
    r"(?:\s*&\s*(?:" + _DAY_NAME + r")\s+(?P<num2>\d{1,2}))?"
    r"\s+(?:proiezion[ei]|spettacol[oi])\s*ore\s*"
    r"(?P<times>\d{1,2}[.,]\d{2}(?:\s*-\s*\d{1,2}[.,]\d{2})*)",
    re.IGNORECASE,
)
_TIME_TOKEN_RE = re.compile(r"(\d{1,2})[.,](\d{2})")

# Le schede film (non i `Movie` annidati negli eventi della settimana).
_SCHEDULE_CARD_SELECTOR = ".sala_filmcont[itemscope]"

# Selettore e separatore della pagina film: `h1.film-title` è già il titolo
# renderizzato, mentre `og:title`/`<title>` appendono il nome del sito.
_FILM_TITLE_SELECTOR = "h1.film-title"
_SITE_TITLE_SEPARATOR = " - "


class CineGattiConnector(BaseConnector):
    """Adattatore parametrizzato: una istanza per ogni sala della piattaforma.

    Args:
        name: nome pubblico della sala (es. "Nuovo Cinema Méliès").
        slug: slug stabile della sala, chiave in `CINEMA_LOCATIONS`.
        url: pagina `/sale/<slug>/` della sala.
    """

    def __init__(self, name: str, slug: str, url: str) -> None:
        self._name = name
        self._slug = slug
        self._url = url

    @property
    def cinema_name(self) -> str:
        """Nome pubblico della sala passato all'istanza."""
        return self._name

    @property
    def cinema_slug(self) -> str:
        """Slug della sala passato all'istanza."""
        return self._slug

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Estrae la programmazione della sala dalla sua pagina `/sale/<slug>/`.

        Gli errori di rete/parsing non sollevano: finiscono in `ScrapeResult.errors`.
        """
        target_dates = dates or get_week_dates()
        errors: list[CinemaError] = []
        session = requests.Session()
        session.headers.update({"User-Agent": PROJECT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            page_html = retry_request("get", self._url, session, label=_LABEL).text
            films = self._extract(page_html)
        except Exception as exc:
            logger.error("%s scrape failed: %s", self._name, exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "scrape", url=self._url))
            return ScrapeResult(errors=errors)

        # La prosa (D+7 incluso) va letta PRIMA del filtro: il giorno annunciato solo
        # nel testo non ha una `ScreeningEvent` e altrimenti verrebbe scartato.
        films = self._apply_prose_showings(page_html, films, target_dates)
        films = filter_films_to_dates(films, target_dates)
        # Il tema taglia i titoli lunghi: la pagina film linkata ha la forma piena.
        self._resolve_truncated_titles(session, films, base_url=CINEGATTI_BASE_URL, label=_LABEL)
        # La pagina sala porta solo una nota o niente: la trama vera sta nella pagina film.
        fill_synopses_from_film_pages(
            session,
            films,
            cinema_name=self.cinema_name,
            label=_LABEL,
            base_url=CINEGATTI_BASE_URL,
            errors=errors,
        )
        return ScrapeResult(films=films, errors=errors)

    def _extract(self, page_html: str) -> list[Film]:
        """Delega all'estrattore condiviso, passando il contesto della sala."""
        return extract_screening_events(
            page_html,
            self._url,
            cinema=self.cinema_name,
            cinema_slug=self.cinema_slug,
        )

    def _apply_prose_showings(self, page_html: str, films: list[Film], target_dates: list[str]) -> list[Film]:
        """Aggiunge ai film gli orari annunciati in prosa nella scheda (D+7 compreso).

        Chiamata PRIMA di `filter_films_to_dates`: un giorno presente solo nel testo
        non ha una `ScreeningEvent` e verrebbe scartato dal filtro. La prosa è
        opzionale: senza di essa (Sant'Angelo, schede «Vedi scheda…») la lista
        resta identica. Nessun orario viene inventato.
        """
        schedules = _extract_prose_schedules(page_html, target_dates, _LABEL)
        if not schedules:
            return films

        updates: dict[int, dict[str, list[str]]] = {}
        for card_name, day_times in schedules:
            indices = [index for index, film in enumerate(films) if _titles_match(card_name, film.title)]
            if len(indices) != 1:
                logger.warning(
                    "%s: prosa con nome non abbinabile a un solo film (%r, %d film)",
                    _LABEL,
                    card_name,
                    len(indices),
                )
                continue
            target = updates.setdefault(indices[0], {})
            for day, times in day_times.items():
                if day in target and target[day] != times:
                    logger.warning("%s: prose in conflitto per %r il %s, blocco scartato", _LABEL, card_name, day)
                    continue
                target[day] = times

        if not updates:
            return films
        return [
            _merge_showing_days(film, updates[index], self._name, self._slug) if index in updates else film
            for index, film in enumerate(films)
        ]

    def _resolve_truncated_titles(
        self, session: requests.Session, films: list[Film], *, base_url: str, label: str
    ) -> None:
        """Sostituisce i titoli troncati con la forma piena della pagina film.

        Una sola richiesta per ogni film troncato (la lista arriva già filtrata
        per data). Un errore di rete/parsing non è fatale: warning nei log e il
        titolo della sala resta com'è. I film con titolo completo non generano
        richieste.
        """
        seen_urls: set[str] = set()
        for index, film in enumerate(films):
            if not _is_truncated_title(film.title):
                continue
            url = _film_page_url(film, base_url)
            if url is None or url in seen_urls:
                continue
            seen_urls.add(url)
            try:
                page_html = retry_request("get", url, session, label=label).text
                full_title = _extract_title_from_film_page(page_html)
            except Exception as exc:
                logger.warning("%s: titolo pieno non recuperato da %s: %s", label, url, exc)
                continue
            if not full_title or _is_truncated_title(full_title):
                continue
            films[index] = replace(film, title=full_title, title_normalized=normalize_title(full_title))

    def fetch_film_detail(self, film_url: str) -> dict | None:
        """Metadati extra non necessari: la pagina sala porta già quelli del `Movie`."""
        return None


def _is_truncated_title(title: str) -> bool:
    """True se il tema ha tagliato il titolo con un'ellissi finale o `???`."""
    return bool(title) and _TRUNCATED_TITLE_RE.search(title) is not None


def _extract_prose_schedules(
    page_html: str, target_dates: list[str], label: str
) -> list[tuple[str, dict[str, list[str]]]]:
    """Lista di `(nome scheda, {data: [orari]})` ricavata dalle prose delle schede film.

    Il nome è `meta[itemprop=name]` della stessa scheda (niente per posizione). Un
    blocco con orario malformato o giorno fuori finestra viene scartato con log.
    """
    if not page_html or not page_html.strip():
        return []
    try:
        soup = BeautifulSoup(page_html, "lxml")
    except Exception as exc:  # un HTML ostile non deve far fallire il connettore
        logger.warning("%s: HTML non parsabile per la prosa: %s", label, exc)
        return []

    schedules: list[tuple[str, dict[str, list[str]]]] = []
    for card in soup.select(_SCHEDULE_CARD_SELECTOR):
        name = _card_name(card)
        if not name:
            continue
        day_times: dict[str, list[str]] = {}
        for span in card.find_all("span"):
            text = span.get_text(" ", strip=True)
            if not text:
                continue
            for match in _DAY_BLOCK_RE.finditer(text):
                _merge_block(day_times, match, target_dates, label, name)
        if day_times:
            schedules.append((name, day_times))
    return schedules


def _card_name(card) -> str:
    """Nome del film dalla stessa scheda: `meta[itemprop=name]`."""
    meta = card.find("meta", attrs={"itemprop": "name"})
    content = meta.get("content") if meta is not None else None
    return content.strip() if isinstance(content, str) and content.strip() else ""


def _merge_block(
    day_times: dict[str, list[str]], match: re.Match, target_dates: list[str], label: str, card_name: str
) -> None:
    """Risolve i giorni del blocco e ne aggiunge gli orari; un blocco rotto si scarta."""
    times = _parse_times(match.group("times"))
    if times is None:
        logger.warning("%s: orario malformato in prosa per %r: %r", label, card_name, match.group(0))
        return
    for number in (match.group("num1"), match.group("num2")):
        if number is None:
            continue
        resolved = _resolve_day(number, target_dates)
        if resolved is None:
            logger.debug("%s: giorno %s fuori finestra nella prosa di %r", label, number, card_name)
            continue
        existing = day_times.get(resolved)
        if existing is not None and existing != times:
            logger.warning("%s: due blocchi in conflitto per %r il %s, blocco scartato", label, card_name, resolved)
            continue
        day_times[resolved] = times


def _parse_times(raw: str) -> list[str] | None:
    """`18.30 - 21.30` → `["18:30", "21:30"]`; None se un orario non è valido."""
    times: list[str] = []
    for token in re.split(r"\s*-\s*", raw.strip()):
        match = _TIME_TOKEN_RE.fullmatch(token.strip())
        if match is None:
            return None
        hour, minute = int(match.group(1)), int(match.group(2))
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            return None
        times.append(f"{hour:02d}:{minute:02d}")
    return times or None


def _resolve_day(number: str, target_dates: list[str]) -> str | None:
    """Data della finestra con quel giorno del mese; None se assente o ambigua."""
    try:
        day = int(number)
    except ValueError:
        return None
    matches = [value for value in target_dates if _day_of_month(value) == day]
    return matches[0] if len(matches) == 1 else None


def _day_of_month(value: str) -> int | None:
    try:
        return date.fromisoformat(value).day
    except (TypeError, ValueError):
        return None


def _titles_match(card_name: str, film_title: str) -> bool:
    """True se il nome della scheda indica quel film, tollerando il titolo troncato."""
    card_key = normalize_title(card_name)
    film_key = normalize_title(film_title)
    if not card_key or not film_key:
        return False
    if card_key == film_key:
        return True
    # Il listato microdata taglia i titoli lunghi: la scheda ha la forma piena.
    return _is_truncated_title(film_title) and card_key.startswith(film_key)


def _merge_showing_days(film: Film, day_times: dict[str, list[str]], cinema: str, cinema_slug: str) -> Film:
    """Nuovo Film con gli orari della prosa uniti a quelli già estratti, senza duplicati."""
    source_url = film.present_in[0].source_url if film.present_in else None
    showings = {showing.date: showing for showing in film.present_in}
    for day, times in day_times.items():
        if day in showings:
            current = showings[day]
            showings[day] = replace(current, times=sorted(set(current.times) | set(times)))
        else:
            showings[day] = Showing(
                cinema=cinema,
                cinema_slug=cinema_slug,
                date=day,
                times=sorted(set(times)),
                source_url=source_url,
            )
    merged = [replace(showing, times=list(showing.times)) for showing in showings.values()]
    merged.sort(key=lambda showing: showing.date)
    return replace(film, present_in=merged)


def _film_page_url(film: Film, base_url: str) -> str | None:
    """URL della pagina film del primo spettacolo, se appartiene al sito del cinema."""
    if not film.present_in:
        return None
    url = safe_url(film.present_in[0].source_url, base_url)
    if url is None or not _same_site(url, base_url):
        return None
    return url


def _same_site(url: str, base_url: str) -> bool:
    """Confronto sul nome host completo, `www.` incluso (mai per sottostringa)."""
    host = _without_www(urlparse(url).hostname or "")
    expected = _without_www(urlparse(base_url).hostname or "")
    if not host or not expected:
        return False
    return host == expected or host.endswith("." + expected)


def _without_www(host: str) -> str:
    return host[4:] if host.startswith("www.") else host


def _extract_title_from_film_page(html_text: str) -> str | None:
    """Titolo pieno dalla pagina film: `h1.film-title`, poi `og:title`, poi `<title>`.

    `og:title` e `<title>` appendono il nome del sito (`... - Cinegatti Cinema
    Perugia`): il suffisso si toglie confrontandolo con `og:site_name`. HTML
    vuoto o senza titolo → None, mai eccezioni.
    """
    if not html_text or not html_text.strip():
        return None
    try:
        soup = BeautifulSoup(html_text, "lxml")
    except Exception as exc:  # un HTML ostile non deve far fallire il connettore
        logger.debug("HTML non parsabile per il titolo: %s", exc)
        return None

    heading = soup.select_one(_FILM_TITLE_SELECTOR)
    if heading is not None:
        text = heading.get_text(" ", strip=True)
        if text:
            return text

    site_name = _meta_content(soup, property="og:site_name")
    title_tag = soup.find("title")
    for candidate in (
        _meta_content(soup, property="og:title"),
        title_tag.get_text(" ", strip=True) if title_tag is not None else None,
    ):
        cleaned = _strip_site_suffix(candidate, site_name)
        if cleaned:
            return cleaned
    return None


def _meta_content(soup: BeautifulSoup, **attrs: str) -> str | None:
    meta = soup.find("meta", attrs=attrs)
    content = meta.get("content") if meta is not None else None
    return content.strip() if isinstance(content, str) and content.strip() else None


def _strip_site_suffix(title: str | None, site_name: str | None) -> str | None:
    if not title:
        return None
    text = title.strip()
    suffix = f"{_SITE_TITLE_SEPARATOR}{site_name}" if site_name else ""
    if suffix and text.endswith(suffix):
        text = text[: -len(suffix)].strip()
    return text or None

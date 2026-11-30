"""PostModernissimo connector: parses RSC (Next.js) payload for film schedules."""

from __future__ import annotations

import html
import json
import logging
import re
from typing import cast
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup
import requests

from scraper.config import (
    DEFAULT_USER_AGENT,
    POSTMOD_CINEMA_NAME,
    POSTMOD_CINEMA_SLUG,
    POSTMOD_CINEMA_URL,
)
from scraper.connectors.base import BaseConnector
from scraper.errors import make_error
from scraper.http import retry_request
from scraper.models import CinemaError, Film, ScrapeResult, Showing
from scraper.normalizer import normalize_title, pick_fuller_description

logger = logging.getLogger(__name__)

# Valore del campo `content` del payload RSC: stringa JSON con escape (\n, \u00e0…).
_CONTENT_VALUE_RE = re.compile(r'"content":"((?:[^"\\]|\\.)*)"')

# Finestra di ricerca di `content` dal match del film: oltre questa distanza il
# campo appartiene a un altro record.
_CONTENT_WINDOW = 3000

# Soglia minima perché un `content` RSC sia una trama e non un prezzo, una riga di
# servizio o un'etichetta: sotto questa lunghezza la pagina dettaglio è più affidabile.
_MIN_SYNOPSIS_CHARS = 40

# Un `content` che è solo un importo ("$23", "€ 12,50") non è una sinossi.
_PRICE_ONLY_RE = re.compile(r"^\s*[$€£]?\s*\d+(?:[.,]\d{1,2})?\s*(?:€|\$|£)?\s*$")

# Chunk del payload RSC di Next.js: `self.__next_f.push([1,"..."])`.
_RSC_PUSH_RE = re.compile(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', re.DOTALL)

# Inizio di una voce film nel payload unescapato (stesso ancoraggio di _parse_rsc_payload).
_MOVIE_START_RE = re.compile(r'\{"id":(\d+),"title":"([^"]*)","slug":"([^"]+)","permalink":"([^"]+)"')

# Qualsiasi coppia "permalink":"..." nel payload unescapato (per risolvere le route morte).
_PERMALINK_VALUE_RE = re.compile(r'"permalink":"([^"]+)"')

# Tetto di scansione di un singolo record film: una sinossi lunga spinge l'oggetto
# `movie` annidato ben oltre i 3000 caratteri, ma oltre questo limite un payload
# malformato non deve far scandire tutto il documento.
_RECORD_SCAN_LIMIT = 20000

# Rete di sicurezza della risoluzione del permalink: la vecchia finestra piatta, usata
# solo quando il confine del record non ha dato nulla (una `}` dentro una sinossi lo
# chiude in anticipo). Non è una scelta arbitraria: è la copertura che c'era prima.
_FALLBACK_WINDOW = 3000

# Route del sito: `/films/` è la pagina del film, `/extra/` è una route morta (404) che il
# payload porta ancora per le proiezioni fuori cartellone.
_FILMS_ROUTE = "/films/"
_EXTRA_ROUTE = "/extra/"


def _is_synopsis_candidate(text: str) -> bool:
    """True se `text` può essere una trama e non un prezzo o una riga troppo corta.

    Il payload RSC mette in `"content"` anche importi (`"$23"`) e testi di servizio:
    scartarli qui fa ricadere `fetch_film_detail` sulla pagina del film, che è la
    fonte della trama vera.
    """
    if not text:
        return False
    candidate = text.strip()
    if len(candidate) < _MIN_SYNOPSIS_CHARS:
        return False
    if not any(char.isalpha() for char in candidate):
        return False
    return not _PRICE_ONLY_RE.match(candidate)


def _decode_html_entities(text: str) -> str:
    """Decodifica i titoli estratti dal payload RSC: prima gli escape Unicode JSON (\\u0026 -> &), poi le entità HTML (&amp; -> &). L'ordine conta."""
    text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), text)
    return html.unescape(text)


def _normalize(label: str | None) -> str | None:
    """Return the direct image URL if *label* is a Next.js image proxy link, else passthrough."""
    if not label:
        return None
    if "/_next/image" in label:
        parsed = urlparse(label)
        real_url = parse_qs(parsed.query).get("url", [None])[0]
        if real_url:
            return real_url
    return label


class PostModernissimoConnector(BaseConnector):
    """Connettore PostModernissimo — sito Next.js, dati nel payload RSC della homepage.

    Strategia a 3 livelli:
    1. parsing del payload RSC inline (fonte primaria: titoli, dettagli, orari);
    2. card HTML della homepage per i poster + fallback se il RSC è vuoto;
    3. riconciliazione con la pagina di dettaglio, che è la fonte canonica
       quando la cache edge della homepage è stantia.
    """

    @property
    def cinema_name(self) -> str:
        """Nome pubblico del cinema (da config)."""
        return POSTMOD_CINEMA_NAME

    @property
    def cinema_slug(self) -> str:
        """Slug stabile del cinema (da config)."""
        return POSTMOD_CINEMA_SLUG

    def scrape(self, today: str, dates: list[str] | None = None) -> ScrapeResult:
        """Estrae i film in programmazione nelle date richieste dalla homepage.

        Filtra gli "event stub" (concerti, rassegne con ospiti) e gli show
        marcati `noprog`; raggruppa gli orari per data; completa la descrizione
        dalla pagina di dettaglio se la homepage non la fornisce.
        """
        films: list[Film] = []
        errors: list[CinemaError] = []
        self._homepage_session = requests.Session()
        self._homepage_session.headers.update({"User-Agent": DEFAULT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})

        try:
            resp = retry_request("get", POSTMOD_CINEMA_URL, self._homepage_session, label="POSTMOD")
            page_html = resp.text

            target_dates = set(dates) if dates else {today}
            target_date_ints = {d.replace("-", "") for d in target_dates}

            rsc_movies = self._parse_rsc_payload(page_html)
            html_cards = self._parse_film_cards(BeautifulSoup(page_html, "lxml"))

            if not rsc_movies and html_cards:
                logger.warning("POSTMOD RSC parsing returned 0 movies, falling back to HTML cards")
                return self._fallback_from_html(html_cards, today)

            poster_map = {c["slug"]: c.get("poster_url") for c in html_cards}

            for movie in rsc_movies:
                slug = movie["slug"]

                if self._is_event_stub(movie):
                    continue

                permalink = movie.get("permalink", "")
                shows = movie.get("shows", [])

                week_shows = [
                    s
                    for s in shows
                    if s.get("date", "") in target_date_ints and s.get("orario") and s.get("opzioni") != "noprog"
                ]

                if not week_shows:
                    continue

                date_groups: dict[str, list[str]] = {}
                for s in week_shows:
                    d = s["date"]
                    iso_date = f"{d[:4]}-{d[4:6]}-{d[6:8]}"
                    if iso_date not in date_groups:
                        date_groups[iso_date] = []
                    time_val = s["orario"]
                    if time_val not in date_groups[iso_date]:
                        date_groups[iso_date].append(time_val)

                showings = []
                for iso_date in sorted(date_groups.keys()):
                    times = sorted(date_groups[iso_date])
                    showings.append(
                        Showing(
                            cinema=self.cinema_name,
                            cinema_slug=self.cinema_slug,
                            date=iso_date,
                            times=times,
                            source_url=permalink,
                        )
                    )

                if not showings:
                    continue

                details = movie.get("details", {})
                genres_raw = details.get("genere", "")
                genres = [g.strip() for g in re.split(r"[,/]", genres_raw) if g.strip()]
                poster_url = _normalize(poster_map.get(slug)) or self._extract_poster_url(details)
                description = movie.get("content", "")
                if not description and permalink:
                    detail = self.fetch_film_detail(permalink, errors)
                    if detail:
                        description = detail.get("description", "")

                director_raw = details.get("regia") or None
                if director_raw:
                    director_raw = director_raw.strip().strip("()").strip() or None

                film = Film(
                    title=_decode_html_entities(movie["title"]),
                    title_normalized=normalize_title(_decode_html_entities(movie["title"])),
                    present_in=showings,
                    description=description or None,
                    director=director_raw,
                    duration=details.get("durata") or None,
                    genres=genres,
                    source_poster=poster_url,
                )
                films.append(film)

        except Exception as exc:
            logger.error("POSTMOD scrape failed: %s", exc, exc_info=True)
            errors.append(make_error(self.cinema_name, exc, "scrape", url=POSTMOD_CINEMA_URL))

        for film in films:
            self._reconcile_with_detail(film)

        return ScrapeResult(films=films, errors=errors)

    def _parse_rsc_payload(self, page_html: str) -> list[dict]:
        """Estrae i film dal payload React Server Components inline nella pagina.

        Le pagine Next.js RSC incapsulano i dati in script `self.__next_f.push([1,"..."])`
        come stringa JSON-escaped: non è JSON valido nel suo insieme, quindi si
        individuano i film via regex e si estraggono `shows` e `details` con un
        brace-matching locale. Lo stesso permalink può comparire più volte nello
        stream: gli show vengono accumulati senza duplicati.
        """
        pattern = r'self\.__next_f\.push\(\[1,"(.*?)"\]\)'
        matches = re.findall(pattern, page_html, re.DOTALL)
        if not matches:
            return []

        biggest = max(matches, key=len)
        unescaped = biggest.replace('\\"', '"').replace("\\\\", "\\")

        movie_re = re.compile(r'\{"id":(\d+),"title":"([^"]+)","slug":"([^"]+)","permalink":"([^"]+)"')

        candidates_by_slug: dict[str, dict] = {}

        for m in movie_re.finditer(unescaped):
            mid, title, slug, permalink = m.groups()
            if "/eventi/" in permalink:
                continue
            if _EXTRA_ROUTE in permalink:
                # Prima della chiave di deduplica: così la voce `/extra/` e quella
                # `/films/` dello stesso film si fondono in un solo candidato.
                permalink = self._resolve_film_permalink(unescaped, m.start(), slug)

            shows = self._extract_shows(unescaped, m.start())
            details = self._extract_details(unescaped, m.start())

            # Chiave lo slug, non il permalink: due voci dello stesso film devono fondersi
            # anche quando una delle due non ha una pagina film da cui prendere il link.
            existing = candidates_by_slug.get(slug)
            if existing is None:
                candidates_by_slug[slug] = {
                    "id": mid,
                    "title": title,
                    "slug": slug,
                    "permalink": permalink,
                    "content": self._extract_content(unescaped, m.start()),
                    "details": details,
                    "shows": list(shows),
                    "_stream_pos": m.start(),
                }
                continue

            # Accumulate shows from all occurrences of this film
            existing_shows = existing.setdefault("shows", [])
            existing_keys = {(s.get("date"), s.get("orario")) for s in existing_shows}
            for s in shows:
                key = (s.get("date"), s.get("orario"))
                if key not in existing_keys:
                    existing_shows.append(s)
                    existing_keys.add(key)
            if details and not existing.get("details"):
                existing["details"] = details
            # La voce /extra/ con risoluzione fallita non deve scartare il permalink
            # buono del record successivo dello stesso slug: si completa solo se manca.
            existing["permalink"] = existing.get("permalink") or permalink
            existing["content"] = (
                pick_fuller_description(existing.get("content"), self._extract_content(unescaped, m.start())) or ""
            )
            if m.start() > existing.get("_stream_pos", 0):
                existing["_stream_pos"] = m.start()

        return [{k: v for k, v in m.items() if k != "_stream_pos"} for m in candidates_by_slug.values() if m["shows"]]

    def _record_end(self, text: str, start: int) -> int:
        """Indice subito dopo la `}` che chiude l'oggetto aperto a *start*.

        Stesso brace-matching naive di `_extract_details`/`_extract_shows`: il payload
        è un JSON solo parzialmente unescaped, quindi una graffa dentro una stringa
        può falsare il conteggio. Il tetto `_RECORD_SCAN_LIMIT` tiene comunque la
        scansione dentro i confini ragionevoli di un record e, se il conteggio non
        torna a zero, si restituisce quel tetto.
        """
        limit = min(len(text), start + _RECORD_SCAN_LIMIT)
        depth = 0
        i = start
        while i < limit:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    return i + 1
            i += 1

        return limit

    def _resolve_film_permalink(self, text: str, start: int, slug: str) -> str | None:
        """Permalink della pagina film per una voce nata sotto la route morta `/extra/`.

        Il payload annida la pagina `/films/` dentro lo stesso record, dopo la voce
        `/extra/`: la ricerca si ferma alla fine di quell'oggetto (`_record_end`) e non
        a una distanza fissa, perché una sinossi lunga spinge l'oggetto `movie`
        annidato ben oltre i 3000 caratteri, mentre il record successivo resta escluso.
        Resta però la vecchia finestra piatta come rete di sicurezza: una `}` dentro
        una sinossi chiude il conteggio in anticipo, e quel caso non deve perdere il
        link che la versione a finestra fissa trovava.
        `None` se la pagina film non c'è: gli orari restano, il link no.
        """
        end = self._record_end(text, start)
        found = self._first_films_permalink(text, start, end, slug)
        if found or end >= min(len(text), start + _FALLBACK_WINDOW):
            return found
        return self._first_films_permalink(text, start, min(len(text), start + _FALLBACK_WINDOW), slug)

    @staticmethod
    def _first_films_permalink(text: str, start: int, end: int, slug: str) -> str | None:
        """Primo `permalink` in `[start, end)` che è la pagina `/films/` di *slug*."""
        for m in _PERMALINK_VALUE_RE.finditer(text, start, end):
            permalink = m.group(1)
            if _FILMS_ROUTE in permalink and permalink.rstrip("/").split("/")[-1] == slug:
                return permalink
        return None

    _EVENT_HINTS = (
        "presentano",
        "ospiti",
        "rassegna",
        "ospite",
        "dal vivo",
        "live",
        "in concerto",
        "concerto",
    )

    def _is_event_stub(self, movie: dict) -> bool:
        """True se la voce è un evento (concerto, rassegna, ospiti) e non un film.

        Il PostMod mescola film ed eventi nello stesso listing: si scarta per
        path `/eventi/` o per parole-spia nel titolo (_EVENT_HINTS).
        """
        title = (movie.get("title") or "").lower()
        permalink = (movie.get("permalink") or "").lower()
        if "/eventi/" in permalink:
            return True
        return any(h in title for h in self._EVENT_HINTS)

    def _extract_rsc_synopsis(self, page_html: str, film_url: str) -> str:
        """Sinossi intera dal payload RSC di una pagina, per il film indicato.

        La pagina di dettaglio porta anch'essa il payload `self.__next_f.push`: la
        sinossi può stare lì (dato strutturato) invece che nel primo paragrafo
        dell'HTML. Si accetta solo la voce col `slug` richiesto, per non prendere
        la sinossi di un film correlato; `""` se non c'è.
        """
        matches = _RSC_PUSH_RE.findall(page_html)
        if not matches:
            return ""
        unescaped = max(matches, key=len).replace('\\"', '"').replace("\\\\", "\\")
        target_slug = film_url.rstrip("/").split("/")[-1]
        for m in _MOVIE_START_RE.finditer(unescaped):
            if m.group(3) == target_slug:
                return self._extract_content(unescaped, m.start())
        return ""

    def _extract_content(self, text: str, start: int) -> str:
        """Estrae la prima sinossi valida nel campo `content` vicino al match.

        Il payload RSC porta la sinossi in `"content":"..."`: non è una chiave
        su cui fa match il regex dei film, quindi si cerca in una finestra e si
        scarta il valore se una nuova voce film (`{"id":`) è iniziata nel
        frattempo. Il primo `content` può non essere una trama (un prezzo
        `"$23"`, una riga di servizio): si scorre la finestra fino al primo
        candidato valido e, se non ce n'è, si torna `""` così il chiamante
        ricade sulla pagina di dettaglio. È una stringa JSON: `json.loads` ne
        scioglie gli escape (`\\n`, `\\u00e0`).
        """
        next_movie = text.find('{"id":', start + 1)
        for m in _CONTENT_VALUE_RE.finditer(text, start, start + _CONTENT_WINDOW):
            if 0 <= next_movie < m.start():
                # Da qui in poi i `content` appartengono al film successivo.
                break
            try:
                value = json.loads(f'"{m.group(1)}"')
            except json.JSONDecodeError:
                value = m.group(1)
            if _is_synopsis_candidate(value):
                return value
        return ""

    def _extract_details(self, text: str, start: int) -> dict:
        """Estrae l'oggetto `details` (genere, regia, durata) vicino al match del film.

        Brace-matching manuale con finestra limitata (3000 char dal match, 5000
        di lunghezza): oltre quella distanza il `details` appartiene a un altro film.
        """
        details_idx = text.find('"details":{', start)
        if details_idx < 0 or details_idx - start > 3000:
            return {}

        details_start = text.find("{", details_idx)
        depth = 0
        i = details_start
        while i < len(text) and i < details_start + 5000:
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    break
            i += 1

        try:
            return json.loads(text[details_start : i + 1])
        except json.JSONDecodeError:
            return {}

    def _extract_shows(self, text: str, start: int) -> list[dict]:
        """Estrae l'array `shows` (date YYYYMMDD + orari) vicino al match del film.

        Stessa tecnica di _extract_details, con finestre più ampie perché
        l'array degli show può essere lungo (una voce per proiezione).

        La ricerca si ferma al record successivo: una voce `/extra/` (Matinèe,
        rassegna) non ha un proprio array `shows`, e senza questa guardia prende
        quello del film che la segue, attribuendogli uno spettacolo che non è suo
        (audit 2026-11-30: la Matinèe di *Look Back* assorbiva il 21:30 di
        *Starlet*). Stesso confine usato da `_extract_content`.
        """
        shows_idx = text.find('"shows":[', start)
        if shows_idx < 0 or shows_idx - start > 5000:
            return []

        next_movie = text.find('{"id":', start + 1)
        if 0 <= next_movie < shows_idx:
            return []

        arr_start = text.find("[", shows_idx)
        depth = 0
        i = arr_start
        while i < len(text) and i < arr_start + 20000:
            if text[i] == "[":
                depth += 1
            elif text[i] == "]":
                depth -= 1
                if depth == 0:
                    break
            i += 1

        try:
            return json.loads(text[arr_start : i + 1])
        except json.JSONDecodeError:
            return []

    def fetch_film_detail(self, film_url: str, errors: list[CinemaError] | None = None) -> dict | None:
        """Recupera la sinossi dalla pagina di dettaglio.

        Ordine dal più completo al più debole: primo paragrafo dell'articolo
        (testo intero), poi la meta description (che il CMS tronca a ~100
        caratteri a metà parola: ultima spiaggia, meglio di niente).
        """
        if not film_url or not film_url.startswith("http"):
            return None
        try:
            session = requests.Session()
            session.headers.update({"User-Agent": DEFAULT_USER_AGENT, "Accept-Language": "it-IT,it;q=0.9"})
            resp = retry_request("get", film_url, session, label="POSTMOD")
            # 1. Sinossi intera dal payload RSC della pagina di dettaglio.
            synopsis = self._extract_rsc_synopsis(resp.text, film_url)
            if synopsis:
                return {"description": synopsis}
            soup = BeautifulSoup(resp.text, "lxml")
            # 2. Primo paragrafo significativo: è la sinossi intera.
            p = soup.select_one("article p, .film-content p, .description p")
            if p:
                text = p.get_text(strip=True)
                if text:
                    return {"description": text}
            # 3. Meta description: il CMS l'ha già troncata, si usa solo se non c'è altro.
            meta = soup.find("meta", attrs={"name": "description"})
            if meta and meta.get("content"):
                # I stub bs4 ammettono anche le liste: a runtime è una stringa.
                return {"description": cast(str, meta["content"]).strip()}
        except Exception as exc:
            logger.warning("POSTMOD failed to fetch detail %s: %s", film_url, exc)
            if errors is not None:
                errors.append(make_error(self.cinema_name, exc, "detail", url=film_url))
        return None

    def _fetch_detail_shows(self, permalink: str) -> list[dict]:
        """Parsa gli show dal payload RSC della pagina di dettaglio di un singolo film.

        Restituisce la lista di show (formato `{"date": "YYYYMMDD", "orario": "HH:MM", ...}`)
        come sono nella home != dettaglio quando il sito ha cache diverse tra le due pagine.
        Restituisce [] se la pagina non è raggiungibile o non contiene show parsabili.
        """
        if not permalink or not permalink.startswith("http"):
            return []
        if "/eventi/" in permalink:
            return []  # dettaglio evento, non rilevante per film
        try:
            resp = retry_request("get", permalink, self._homepage_session, label="POSTMOD")
            movies_detail = self._parse_rsc_payload(resp.text)
            for m in movies_detail:
                permalink_in_detail = m.get("permalink", "")
                slug_in_detail = m.get("slug", "")
                target_slug = permalink.rstrip("/").split("/")[-1]
                if permalink_in_detail == permalink or slug_in_detail == target_slug:
                    return [s for s in m.get("shows", []) if s.get("orario")]
        except Exception as exc:
            logger.warning("POSTMOD detail-shows fetch failed %s: %s", permalink, exc)
        return []

    def _reconcile_with_detail(self, film: Film) -> None:
        """Sostituisce gli orari della homepage con quelli della pagina di dettaglio, se differiscono.

        La pagina di dettaglio è la fonte canonica: la homepage passa da una
        edge-cache che può restare indietro di ore. Se il dettaglio è
        irraggiungibile o vuoto si tengono i dati homepage (fallback silenzioso).
        """
        if not film.present_in:
            return
        permalink = film.present_in[0].source_url
        if not permalink:
            return
        shows_detail = self._fetch_detail_shows(permalink)
        if not shows_detail:
            return  # dettaglio non disponibile: tieni homepage

        try:
            target_date_ints = {s.date.replace("-", "") for s in film.present_in}
        except Exception:
            return

        date_groups: dict[str, list[str]] = {}
        for s in shows_detail:
            d = s.get("date", "")
            if d not in target_date_ints:
                continue
            if s.get("opzioni") == "noprog":
                continue
            iso_date = f"{d[:4]}-{d[4:6]}-{d[6:8]}"
            orario = s.get("orario", "")
            if not orario:
                continue
            if iso_date not in date_groups:
                date_groups[iso_date] = []
            if orario not in date_groups[iso_date]:
                date_groups[iso_date].append(orario)

        if not date_groups:
            return  # dettaglio non ha show nella finestra: tieni homepage

        # Calcola la firma (set di (date, ora)) degli show in homepage vs dettaglio
        homepage_sig = {(s.date, tuple(s.times)) for s in film.present_in}
        detail_sig = {(iso, tuple(sorted(times))) for iso, times in date_groups.items()}

        if homepage_sig == detail_sig:
            return  # concordano, no-op

        logger.info(
            "POSTMOD reconciliation: %s homepage!=detail, using detail (%d show)",
            film.title,
            sum(len(v) for v in date_groups.values()),
        )

        new_showings = []
        for iso_date in sorted(date_groups.keys()):
            new_showings.append(
                Showing(
                    cinema=self.cinema_name,
                    cinema_slug=self.cinema_slug,
                    date=iso_date,
                    times=sorted(date_groups[iso_date]),
                    source_url=permalink,
                )
            )
        film.present_in = new_showings

    def _extract_poster_url(self, details: dict) -> str | None:
        """Poster di ripiego dal campo `youtube_cover` dei details RSC."""
        yt_cover = details.get("youtube_cover")
        if isinstance(yt_cover, dict):
            url = yt_cover.get("url")
            if url:
                return url
        return None

    def _parse_film_cards(self, soup: BeautifulSoup) -> list[dict]:
        """Parsa le card HTML della homepage: slug, poster, titolo, regista.

        Fonte secondaria: serve per i poster (assenti nel RSC) e come base
        per il fallback quando il parsing RSC non produce nulla.
        """
        cards: list[dict] = []
        seen_slugs: set[str] = set()
        for li in soup.select("ul.movie-container > li.movie-item"):
            try:
                link = li.select_one("a[href*='/films/']")
                if not link:
                    continue
                detail_url = link.get("href", "")
                # I stub bs4 ammettono anche le liste: a runtime l'href è una stringa.
                slug = cast(str, detail_url).rstrip("/").split("/")[-1]

                if slug in seen_slugs:
                    continue
                seen_slugs.add(slug)

                poster_url = None
                img = li.select_one("img")
                if img and img.get("src"):
                    # I stub bs4 ammettono anche le liste: a runtime src è una stringa.
                    poster_url = _normalize(cast(str, img["src"]))

                title_el = li.select_one("h2")
                title = title_el.get_text(strip=True) if title_el else slug

                director_el = li.select_one("p")
                director = director_el.get_text(strip=True) if director_el else None

                cards.append(
                    {
                        "slug": slug,
                        "poster_url": poster_url,
                        "title": title,
                        "director": director,
                        "detail_url": detail_url,
                    }
                )
            except Exception as exc:
                logger.warning("POSTMOD parse card error: %s", exc)
        return cards

    def _fallback_from_html(self, html_cards: list[dict], today: str) -> ScrapeResult:
        """Degrado controllato quando il RSC è vuoto: film dalle card HTML, senza orari.

        Meglio un listing senza programmazione che un cinema assente: il delta
        tracking a valle conserva comunque gli orari della run precedente.
        """
        films: list[Film] = []
        for card in html_cards:
            slug = card["slug"]
            title = card.get("title", slug)
            poster = card.get("poster_url")
            director = card.get("director")

            film = Film(
                title=_decode_html_entities(title),
                title_normalized=normalize_title(_decode_html_entities(title)),
                present_in=[],
                description=None,
                director=director,
                duration=None,
                genres=[],
                source_poster=poster,
            )
            films.append(film)

        return ScrapeResult(films=films, errors=[])

"""SEO delle pagine pubbliche: meta, JSON-LD, sitemap e robots.txt.

Il web di CinePosto e' un export Expo client-rendered: senza questi dati Google
vede un `<div id="root">` vuoto e un link condiviso non ha titolo ne' immagine.
Questo service produce il blocco `<head>` che il `spa_fallback` di FastAPI
inietta nell'index.html a ogni richiesta; il corpo della SPA non si tocca.

Il service orchestra i repository (mai SQL) e legge da `Settings` la base
pubblica (canonical, og:url, immagine di ripiego) e l'URL dell'analisi, che
resta spenta finche' la variabile e' vuota.
"""

from dataclasses import dataclass, replace
from datetime import date
from html import escape, unescape
import json
import re
from urllib.parse import quote
from xml.sax.saxutils import escape as xml_escape

from sqlalchemy.orm import Session

from app.config import get_settings
from app.repositories import cinema_repo, film_repo
from app.services import dataset_service

_SITE_NAME = "CinePosto"
_SITE_DESCRIPTION = (
    "La programmazione dei cinema dell'Umbria: film di oggi, orari, sale in mappa, aggiornata ogni giorno."
)
_THEME_COLOR = "#141414"
# Immagine social di ripiego, committata in `deploy/web/og.png` e copiata
# nell'export: se manca non e' un errore, il meta punta a un 404 gestito dal catch-all.
_OG_IMAGE_NAME = "og.png"
# Proxy delle locandine: og:image e JSON-LD puntano al nostro dominio, non al CDN
# della sala o a TMDB (product.md §5: l'IP di chi legge non deve finire altrove).
_POSTER_PROXY_PATH = "/api/v1/img/poster"
# Le description oltre ~160 caratteri vengono troncate nei risultati di ricerca.
_DESCRIPTION_MAX_CHARS = 160

# Registrazione del service worker: inline e difensiva. `'serviceWorker' in navigator`
# lascia la pagina innocua sui browser che non lo supportano, `load` evita di
# contendere banda al primo render. Il file e' servito dalla rotta `/sw.js`.
_SERVICE_WORKER_SCRIPT = (
    "<script>(function () {"
    "if (!('serviceWorker' in navigator)) { return; }"
    "window.addEventListener('load', function () {"
    "navigator.serviceWorker.register('/sw.js');"
    "});"
    "})();</script>"
)


@dataclass(frozen=True)
class SeoPage:
    """Dati SEO di una pagina, gia' pronti per il render del blocco `<head>`.

    `image_url` e' assoluta perche' og:image non ammette URL relativi.
    `indexable=False` scrive `noindex,follow`: la pagina non va indicizzata ma i
    link che contiene restano seguiti (caso: film o cinema inesistente).
    """

    title: str
    description: str
    canonical_path: str
    image_url: str
    json_ld: dict | None = None
    indexable: bool = True


def _base_url() -> str:
    """Base pubblica corrente: una sola fonte (Settings) per canonical e immagini."""
    return get_settings().public_base_url


def _default_image(base_url: str) -> str:
    """Immagine social di ripiego: l'anteprima del sito, non un poster mancante."""
    return f"{base_url}/{_OG_IMAGE_NAME}"


def _poster_proxy_url(base_url: str, poster_url: str) -> str:
    """Locandina servita dal nostro dominio tramite `GET /api/v1/img/poster`.

    L'URL di origine resta nella query (`u=`), quindi il crawler che scarica
    l'immagine parla col nostro backend, che ha allowlist e cache. Se l'URL non
    fosse codificato, `?` e `&` del poster spezzerebbero la query del proxy.
    """
    return f"{base_url}{_POSTER_PROXY_PATH}?u={quote(poster_url, safe='')}"


def _is_https_url(value: str | None) -> bool:
    """Solo un poster https puo' diventare og:image: il resto e' contenuto misto."""
    return bool(value) and value.startswith("https://")


def _plain_text(value: str | None) -> str:
    """Riduce una sinossi HTML a testo semplice con gli spazi collassati.

    Duplicato minimo di `film_repo._plain_text` (li' e' privato e usato per il
    confronto delle trame): la description di un meta non puo' contenere tag.
    """
    if not value:
        return ""
    spaced = re.sub(r"</(?:p|div|li)>|<br\s*/?>", " ", value, flags=re.IGNORECASE)
    stripped = re.sub(r"<[^>]+>", "", spaced)
    return re.sub(r"\s+", " ", unescape(stripped)).strip()


def _trim(text: str, limit: int = _DESCRIPTION_MAX_CHARS) -> str:
    """Accorcia una descrizione alla lunghezza leggibile nei risultati di ricerca."""
    collapsed = " ".join(text.split())
    if len(collapsed) <= limit:
        return collapsed
    return f"{collapsed[: limit - 1].rstrip()}..."


def home_page(db: Session) -> SeoPage:
    """Home del sito: il catalogo intero, senza una data o un film specifico.

    `db` fa parte della firma uniforme delle tre pagine (film e cinema ne hanno
    bisogno): oggi la home non legge il DB e non lo aprirebbe nemmeno.
    """
    base = _base_url()
    return SeoPage(
        title=f"{_SITE_NAME} - La programmazione dei cinema in Umbria",
        description=_SITE_DESCRIPTION,
        canonical_path="/",
        image_url=_default_image(base),
        json_ld={
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": _SITE_NAME,
            "url": f"{base}/",
            "description": _SITE_DESCRIPTION,
            "inLanguage": "it-IT",
        },
    )


def film_page(db: Session, film_id: int) -> SeoPage | None:
    """Scheda film, o None se il film non esiste o e' archiviato.

    `film_repo.get_by_id` e' la lettura pubblica: un film archiviato non ha una
    pagina da indicizzare, esattamente come per l'API.
    """
    film = film_repo.get_by_id(db, film_id)
    if film is None:
        return None

    base = _base_url()
    year_label = f" ({film.year})" if film.year is not None else ""
    description = _trim(_plain_text(film.synopsis) or f"{film.title}{year_label}: orari e cinema in Umbria.")

    json_ld: dict = {
        "@context": "https://schema.org",
        "@type": "Movie",
        "name": film.title,
        "url": f"{base}/film/{film.id}",
        "description": description,
    }
    if film.year is not None:
        # schema.org accetta anche il solo anno: non si inventa un mese mancante.
        json_ld["datePublished"] = str(film.year)
    if film.director:
        json_ld["director"] = {"@type": "Person", "name": film.director}
    if film.genres:
        json_ld["genre"] = film.genres
    # Un poster http o assente non puo' finire in og:image: ripiego sul sito.
    # Con un poster https l'URL pubblico e' quello del proxy, cosi' anche i
    # crawler non chiamano direttamente il CDN esterno.
    if _is_https_url(film.poster_url):
        image_url = _poster_proxy_url(base, film.poster_url)
        json_ld["image"] = image_url
    else:
        image_url = _default_image(base)

    return SeoPage(
        title=f"{film.title}{year_label} - orari e cinema in Umbria | {_SITE_NAME}",
        description=description,
        canonical_path=f"/film/{film.id}",
        image_url=image_url,
        json_ld=json_ld,
    )


def cinema_page(db: Session, slug: str) -> SeoPage | None:
    """Scheda cinema, o None se lo slug non esiste."""
    cinema = cinema_repo.get_by_slug(db, slug)
    if cinema is None:
        return None

    base = _base_url()
    description = _trim(
        f"{cinema.name}, {cinema.address}, {cinema.city}: orari, film in programmazione e mappa della sala."
    )
    json_ld: dict = {
        "@context": "https://schema.org",
        "@type": "MovieTheater",
        "name": cinema.name,
        "url": f"{base}/cinema/{cinema.slug}",
        "address": {
            "@type": "PostalAddress",
            "streetAddress": cinema.address,
            "addressLocality": cinema.city,
            "addressRegion": cinema.region,
            "addressCountry": "IT",
        },
        "geo": {
            "@type": "GeoCoordinates",
            "latitude": cinema.lat,
            "longitude": cinema.lon,
        },
    }
    if cinema.website:
        json_ld["sameAs"] = cinema.website

    return SeoPage(
        title=f"{cinema.name} ({cinema.city}) - orari e film | {_SITE_NAME}",
        description=description,
        canonical_path=f"/cinema/{cinema.slug}",
        image_url=_default_image(base),
        json_ld=json_ld,
    )


def _dataset_version(db: Session) -> str:
    """Versione del contenuto: l'istante della run importata, "no-run" se assente.

    E' la chiave con cui la cache in memoria del `spa_fallback` capisce che un
    seed nuovo ha cambiato i dati e il blocco `<head>` va rigenerato.
    """
    latest = dataset_service.latest_run_at(db)
    return latest.isoformat() if latest is not None else "no-run"


def _page_for_path(db: Session, path: str) -> SeoPage | None:
    """Pagina per i path pubblici conosciuti: None = URL senza contenuto.

    `/film/<id>` e `/cinema/<slug>` sono i deep link dell'app. Tutto il resto e'
    la home (la SPA gestisce le proprie rotte); un id non numerico o un film
    inesistente produce la home con noindex, non un errore.
    """
    film_prefix = "/film/"
    if path.startswith(film_prefix):
        raw_id = path[len(film_prefix) :].strip("/")
        if not raw_id.isdigit():
            return None
        return film_page(db, int(raw_id))

    cinema_prefix = "/cinema/"
    if path.startswith(cinema_prefix):
        slug = path[len(cinema_prefix) :].strip("/")
        if not slug:
            return None
        return cinema_page(db, slug)

    return home_page(db)


def _json_ld_tag(payload: dict) -> str:
    """Serialize JSON-LD senza permettere la chiusura anticipata del tag script.

    `</` diventa `<\\/`: JSON valido (lo slash e' opzionale) e la stringa non
    puo' interrompere l'elemento, anche se un titolo contiene `</script>`.
    """
    serialized = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/ld+json">{serialized}</script>'


def render_head(page: SeoPage, base_url: str, analytics_src: str) -> str:
    """Renderizza il blocco `<head>` da iniettare nell'export.

    Tutti i valori passano da `escape`: titoli e descrizioni vengono dal DB e un
    apostrofo o un `<` non devono rompere l'attributo. L'analisi compare solo se
    `analytics_src` e' valorizzata, come unico `<script async>`.
    """
    canonical = f"{base_url}{page.canonical_path}"
    robots = "index,follow" if page.indexable else "noindex,follow"

    lines = [
        f"<title>{escape(page.title)}</title>",
        f'<meta name="description" content="{escape(page.description)}">',
        f'<link rel="canonical" href="{escape(canonical)}">',
        f'<meta name="robots" content="{robots}">',
        f'<meta property="og:title" content="{escape(page.title)}">',
        f'<meta property="og:description" content="{escape(page.description)}">',
        f'<meta property="og:image" content="{escape(page.image_url)}">',
        f'<meta property="og:url" content="{escape(canonical)}">',
        f'<meta property="og:site_name" content="{_SITE_NAME}">',
        '<meta property="og:type" content="website">',
        '<meta property="og:locale" content="it_IT">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{escape(page.title)}">',
        f'<meta name="twitter:description" content="{escape(page.description)}">',
        f'<meta name="twitter:image" content="{escape(page.image_url)}">',
    ]
    # L'immagine social di ripiego e' sempre 1200x630: dichiararne le dimensioni
    # aiuta l'anteprima. Un poster di film puo' avere proporzioni diverse, quindi
    # non si dichiara una misura che potrebbe essere falsa.
    if page.image_url == _default_image(base_url):
        lines.extend(
            [
                '<meta property="og:image:width" content="1200">',
                '<meta property="og:image:height" content="630">',
            ]
        )
    if page.json_ld is not None:
        lines.append(_json_ld_tag(page.json_ld))

    # Tag fissi del sito: manifest, tema e comportamento da app installata su iOS.
    lines.extend(
        [
            '<link rel="manifest" href="/manifest.json">',
            f'<meta name="theme-color" content="{_THEME_COLOR}">',
            '<meta name="apple-mobile-web-app-capable" content="yes">',
            '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">',
            f'<meta name="apple-mobile-web-app-title" content="{_SITE_NAME}">',
            _SERVICE_WORKER_SCRIPT,
        ]
    )
    if analytics_src:
        lines.append(f'<script async src="{escape(analytics_src)}"></script>')

    return "\n".join(lines)


def head_for_path(db: Session, path: str, base_url: str, analytics_src: str) -> tuple[str, str]:
    """Blocco `<head>` della pagina `path` piu' la versione per la cache.

    La versione cambia quando cambia la run importata: un seed nuovo invalida da
    solo il blocco in memoria. Film o cinema inesistenti tornano la home con
    `noindex,follow`: la SPA mostra comunque il proprio stato, ma l'URL vuoto
    non entra nell'indice.
    """
    page = _page_for_path(db, path)
    if page is None:
        page = replace(home_page(db), indexable=False)
    return render_head(page, base_url, analytics_src), _dataset_version(db)


_TITLE_ELEMENT = re.compile(r"<title\b[^>]*>.*?</title\s*>", re.IGNORECASE | re.DOTALL)

# Il sito pubblica solo in italiano (docs/product.md §2): l'export di Expo
# dichiara `lang="en"` e l'HTML servito deve riallineare il tag al contenuto.
_HTML_LANG = "it"
_HTML_OPEN_TAG = re.compile(r"<html\b[^>]*>", re.IGNORECASE)
_HTML_TAG_START = re.compile(r"<html\b", re.IGNORECASE)
# L'attributo `lang` da solo, non `data-lang` o `xml:lang`: il lookbehind
# esclude i caratteri che lo renderebbero parte di un altro nome.
_HTML_LANG_ATTRIBUTE = re.compile(
    r"""(?<![\w:-])lang\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)""",
    re.IGNORECASE,
)


def _normalize_html_lang(html: str) -> str:
    """Porta il tag `<html>` a `lang="it"`, idempotente e solo su quel tag.

    Si sostituisce il solo attributo `lang` del primo `<html>` (o lo si aggiunge
    se manca): il resto del documento non si tocca. Se il tag `<html>` non c'e',
    l'HTML resta com'e': non si inventa una struttura che l'export non ha.
    """
    match = _HTML_OPEN_TAG.search(html)
    if match is None:
        return html
    tag = match.group(0)
    if _HTML_LANG_ATTRIBUTE.search(tag):
        normalized_tag = _HTML_LANG_ATTRIBUTE.sub(f'lang="{_HTML_LANG}"', tag, count=1)
    else:
        normalized_tag = _HTML_TAG_START.sub(f'<html lang="{_HTML_LANG}"', tag, count=1)
    return f"{html[: match.start()]}{normalized_tag}{html[match.end() :]}"


def inject_head(html: str, head: str) -> str:
    """Inserisce `head` subito prima di `</head>`; senza marker torna l'HTML dato.

    Il marker si cerca case-insensitive ma la posizione e' quella originale: un
    export che scrive `</HEAD>` resta valido. Se manca, meglio servire la SPA
    senza meta che rompere il documento.

    Il tag `<html>` esce con `lang="it"`: l'export di Expo dichiara `en` mentre
    il contenuto e' italiano. La normalizzazione e' idempotente. Un documento
    senza marker `</head>` resta com'e': non si inietta e non si inventa nulla.

    L'export di Expo porta gia' un `<title>CinePosto</title>`: lo si toglie prima
    di iniettare. Due `<title>` non sono equivalenti — i crawler leggono il primo,
    cioe' quello generico, e la pagina film finirebbe indicizzata col titolo sbagliato.
    """
    index = html.lower().find("</head>")
    if index == -1:
        return html
    before_head = _normalize_html_lang(html[:index])
    before_head = _TITLE_ELEMENT.sub("", before_head, count=1)
    return f"{before_head}{head}{html[index:]}"


def _lastmod_date(db: Session) -> str | None:
    """Data W3C dell'ultima run: e' l'ultima volta che il contenuto e' cambiato."""
    latest = dataset_service.latest_run_at(db)
    return latest.date().isoformat() if latest is not None else None


def sitemap_xml(db: Session, base_url: str) -> str:
    """Sitemap delle pagine pubbliche: home, sale coperte, film di oggi.

    Solo i film con uno spettacolo oggi, non tutto lo storico: la sitemap deve
    dire ai motori cosa c'e' adesso e restare piccola. Gli URL passano da un
    `set` per costruzione (una sala puo' comparire una volta sola, ma la
    garanzia non deve dipendere dall'ordinamento dei repository).
    """
    today = date.today()
    paths = ["/"]
    paths.extend(f"/cinema/{cinema.slug}" for cinema in cinema_repo.list_all(db))
    paths.extend(f"/film/{film.id}" for film in film_repo.list_in_programming(db, today, today))

    lastmod = _lastmod_date(db)
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    seen: set[str] = set()
    for path in paths:
        loc = f"{base_url}{path}"
        if loc in seen:
            continue
        seen.add(loc)
        lines.append("<url>")
        lines.append(f"<loc>{xml_escape(loc)}</loc>")
        if lastmod is not None:
            lines.append(f"<lastmod>{lastmod}</lastmod>")
        lines.append("</url>")
    lines.append("</urlset>")
    return "\n".join(lines)


def robots_txt(base_url: str) -> str:
    """robots.txt generato dal codice: le API non si indicizzano, la sitemap si annuncia."""
    return "\n".join(
        [
            "User-agent: *",
            "Allow: /",
            "Disallow: /api/",
            "",
            f"Sitemap: {base_url}/sitemap.xml",
            "",
        ]
    )

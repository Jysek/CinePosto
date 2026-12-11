"""Test del servizio SEO: titolo e JSON-LD per home, film e cinema.

Il contratto del ciclo `v1-web-distribuzione` (passo 1) chiede un test per tipo
di pagina che verifichi il titolo e il campo principale del JSON-LD. Qui si
coprono anche i due comportamenti che tengono su l'iniezione: il marcatore
`</head>` e l'impossibilita' di chiudere il tag script dal JSON-LD.
"""

from dataclasses import replace
import json
from urllib.parse import quote, urlsplit

import pytest

from app.config import get_settings
from app.models import Film
from app.services import seo_service

BASE_URL = "https://test.example"


@pytest.fixture
def base_url_env(monkeypatch):
    """Fissa la base pubblica, cosi' canonical e og:image non dipendono dal default."""
    monkeypatch.setenv("PUBLIC_BASE_URL", BASE_URL)
    get_settings.cache_clear()
    yield BASE_URL
    get_settings.cache_clear()


def test_home_page_has_site_title_and_website_json_ld(session, base_url_env):
    page = seo_service.home_page(session)

    assert "CinePosto" in page.title
    assert page.canonical_path == "/"
    assert page.image_url == f"{BASE_URL}/og.png"
    assert page.indexable is True
    assert page.json_ld is not None
    assert page.json_ld["@type"] == "WebSite"
    assert page.json_ld["name"] == "CinePosto"
    assert page.json_ld["url"] == f"{BASE_URL}/"


def test_home_page_copy_names_italy_and_not_umbria(session, base_url_env):
    """Il copy pubblico parla di cinema in Italia, non del solo perimetro Umbria."""
    page = seo_service.home_page(session)

    assert page.title == "CinePosto - La programmazione dei cinema in Italia"
    assert page.description == (
        "La programmazione dei cinema in Italia: film di oggi, orari, sale in mappa, aggiornata ogni giorno."
    )
    assert page.json_ld["description"] == page.description
    assert "Umbria" not in page.title
    assert "Umbria" not in page.description
    assert "Umbria" not in json.dumps(page.json_ld, ensure_ascii=False)


def test_head_declares_the_social_size_only_for_the_site_preview(session, sample_film, base_url_env):
    home_head = seo_service.render_head(seo_service.home_page(session), BASE_URL, "")

    assert 'property="og:image:width" content="1200"' in home_head
    assert 'property="og:image:height" content="630"' in home_head

    # Il poster di un film puo' avere altre proporzioni: non si dichiara 1200x630.
    film_head = seo_service.render_head(seo_service.film_page(session, sample_film.id), BASE_URL, "")

    assert 'property="og:image:width"' not in film_head


def test_film_page_has_film_title_and_movie_json_ld(session, sample_film, base_url_env):
    page = seo_service.film_page(session, sample_film.id)

    assert page is not None
    assert sample_film.title in page.title
    assert page.canonical_path == f"/film/{sample_film.id}"
    assert page.description == "Trama del film di test."
    # Il poster e' https: immagine social e JSON-LD passano dal proxy nostro,
    # senza ripiegare su og.png e senza puntare al CDN di origine.
    poster_proxy = f"{BASE_URL}/api/v1/img/poster?u={quote(sample_film.poster_url, safe='')}"
    assert page.image_url == poster_proxy
    assert page.json_ld is not None
    assert page.json_ld["@type"] == "Movie"
    assert page.json_ld["name"] == sample_film.title
    assert page.json_ld["url"] == f"{BASE_URL}/film/{sample_film.id}"
    assert page.json_ld["image"] == poster_proxy


def test_film_page_copy_names_italy_and_not_umbria(session, sample_film, base_url_env):
    """La scheda film dichiara orari e cinema in Italia, non in Umbria."""
    page = seo_service.film_page(session, sample_film.id)

    assert page is not None
    assert page.title == "Test Film (2026) - orari e cinema in Italia | CinePosto"
    assert "Umbria" not in page.title
    assert "Umbria" not in page.description
    assert "Umbria" not in json.dumps(page.json_ld, ensure_ascii=False)


def test_film_page_description_fallback_names_italy_without_a_synopsis(session, sample_film, base_url_env):
    """Senza sinossi la description di ripiego resta nazionale."""
    sample_film.synopsis = None
    session.commit()

    page = seo_service.film_page(session, sample_film.id)

    assert page is not None
    assert page.description == "Test Film (2026): orari e cinema in Italia."
    assert "Umbria" not in page.description

    # La fixture e' per-test: il ripristino non serve ai test successivi, ma rende
    # esplicito che la modifica resta dentro questo test.
    sample_film.synopsis = "Trama del film di test."
    session.commit()


def test_film_poster_is_served_from_our_host_not_from_tmdb(session, sample_film, base_url_env):
    """Un poster TMDB in DB diventa un og:image sul nostro dominio, non su image.tmdb.org."""
    tmdb_url = "https://image.tmdb.org/t/p/w500/poster.jpg"
    sample_film.poster_url = tmdb_url
    session.commit()

    page = seo_service.film_page(session, sample_film.id)

    assert page is not None
    parsed = urlsplit(page.image_url)
    assert parsed.netloc == "test.example"
    assert parsed.path == "/api/v1/img/poster"
    # L'origine resta solo nella query, codificata: il crawler chiama noi.
    assert parsed.query == f"u={quote(tmdb_url, safe='')}"


def test_film_page_falls_back_to_site_image_without_a_https_poster(session, sample_film, base_url_env):
    sample_film.poster_url = "http://example.com/poster.jpg"
    session.commit()

    page = seo_service.film_page(session, sample_film.id)

    assert page is not None
    assert page.image_url == f"{BASE_URL}/og.png"
    assert "image" not in (page.json_ld or {})


def test_cinema_page_has_cinema_name_and_movie_theater_json_ld(session, sample_cinema, base_url_env):
    page = seo_service.cinema_page(session, sample_cinema.slug)

    assert page is not None
    assert sample_cinema.name in page.title
    assert page.canonical_path == f"/cinema/{sample_cinema.slug}"
    assert page.json_ld is not None
    assert page.json_ld["@type"] == "MovieTheater"
    assert page.json_ld["name"] == sample_cinema.name
    assert page.json_ld["address"]["addressLocality"] == "Perugia"
    assert page.json_ld["geo"]["latitude"] == sample_cinema.lat


def test_unknown_film_and_cinema_have_no_page(session, base_url_env):
    assert seo_service.film_page(session, 999_999) is None
    assert seo_service.cinema_page(session, "cinema-che-non-esiste") is None


def test_head_for_unknown_film_is_home_with_noindex(session, base_url_env):
    head, version = seo_service.head_for_path(session, "/film/999999", BASE_URL, "")

    assert 'content="noindex,follow"' in head
    assert "<title>CinePosto - La programmazione dei cinema in Italia</title>" in head
    # Senza dataset_meta la versione e' stabile: la cache non si invalida per caso.
    assert version == "no-run"


def test_inject_head_replaces_the_export_title_and_keeps_the_body():
    html = "<html><head><title>vecchio</title></head><body>corpo</body></html>"

    injected = seo_service.inject_head(html, '<title>nuovo</title><meta name="x" content="y">')

    # Un solo <title>: quello iniettato. Quello dell'export (generico) sparisce,
    # altrimenti i crawler leggerebbero il primo e ignorerebbero il meta della pagina.
    # Il tag <html> senza `lang` riceve quello italiano.
    assert injected == (
        '<html lang="it"><head><title>nuovo</title><meta name="x" content="y"></head><body>corpo</body></html>'
    )
    assert injected.count("<title") == 1


def test_inject_head_leaves_html_without_marker_untouched():
    html = "<html><body>senza head</body></html>"

    assert seo_service.inject_head(html, "<meta>") == html


def test_json_ld_cannot_close_the_script_tag(session, base_url_env):
    """Un titolo che contiene `</script>` resta testo, non spezza il documento."""
    hostile = Film(
        title="</script><script>alert('x')</script>",
        title_normalized="film ostile",
        year=2026,
    )
    session.add(hostile)
    session.commit()

    head, _version = seo_service.head_for_path(session, f"/film/{hostile.id}", BASE_URL, "")

    assert "</script><script>alert" not in head
    assert "<\\/script><script>alert" in head
    # Il title HTML e' escapato a parte: niente tag eseguibile nel documento.
    assert "<title>&lt;/script&gt;" in head


def test_indexable_false_changes_only_the_robots_meta(session, base_url_env):
    page = replace(seo_service.home_page(session), indexable=False)

    head = seo_service.render_head(page, BASE_URL, "")

    assert 'content="noindex,follow"' in head

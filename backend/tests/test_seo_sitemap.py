"""Test di robots.txt e sitemap.xml: contenuto dal DB, niente duplicati.

La sitemap dichiara solo ciò che c'è oggi: home, sale coperte e film con almeno
uno spettacolo nella giornata. Un film di ieri, un film archiviato o uno
spettacolo archiviato non devono comparire.
"""

from datetime import date, datetime, timedelta

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import sessionmaker

from app.config import get_settings
from app.database import get_db
from app.main import create_app
from app.models import Cinema, Film, Showing
from app.repositories import dataset_meta_repo
from app.services import seo_service

BASE_URL = "https://test.example"

INDEX_HTML = '<!doctype html><html><head><title>CinePosto</title></head><body><div id="root"></div></body></html>'


@pytest.fixture
def web_dist(tmp_path, monkeypatch):
    """WEB_DIST minima: le rotte robots/sitemap vivono anche senza export, ma l'app
    di produzione le costruisce solo quando la cartella esiste."""
    root = tmp_path / "web"
    root.mkdir()
    (root / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    monkeypatch.setenv("WEB_DIST", str(root))
    monkeypatch.setenv("PUBLIC_BASE_URL", BASE_URL)
    monkeypatch.setenv("ANALYTICS_SRC", "")
    return root


@pytest.fixture
def seo_client(engine, web_dist):
    get_settings.cache_clear()
    seo_app = create_app()
    TestSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    def _override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    seo_app.dependency_overrides[get_db] = _override_get_db
    yield TestClient(seo_app)
    seo_app.dependency_overrides.clear()
    get_settings.cache_clear()


def _add_film(session, title: str, year: int) -> Film:
    film = Film(title=title, title_normalized=title.lower(), year=year)
    session.add(film)
    session.commit()
    session.refresh(film)
    return film


def _add_showing(session, film: Film, cinema: Cinema, day: date, *, removed: bool = False) -> None:
    session.add(
        Showing(
            film_id=film.id,
            cinema_slug=cinema.slug,
            date=day,
            times='["18:00"]',
            removed_at=datetime(2026, 12, 1) if removed else None,
        )
    )
    session.commit()


def _add_cinema(session, slug: str, name: str) -> Cinema:
    cinema = Cinema(
        slug=slug,
        name=name,
        city="Perugia",
        address="Via Test 2",
        region="Umbria",
        lat=43.12,
        lon=12.38,
    )
    session.add(cinema)
    session.commit()
    session.refresh(cinema)
    return cinema


def test_robots_txt_allows_the_site_and_points_to_the_sitemap(seo_client):
    response = seo_client.get("/robots.txt")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.headers["cache-control"] == "public, max-age=3600"
    assert "User-agent: *" in response.text
    assert "Allow: /" in response.text
    assert "Disallow: /api/" in response.text
    assert f"Sitemap: {BASE_URL}/sitemap.xml" in response.text


def test_sitemap_lists_one_url_per_cinema_and_only_films_of_today(seo_client, session, sample_cinema):
    today = date.today()
    second_cinema = _add_cinema(session, "secondo-cinema", "Secondo Cinema")

    today_film = _add_film(session, "Film di oggi", 2026)
    # Due sale per lo stesso film: una URL sola, non una per spettacolo.
    _add_showing(session, today_film, sample_cinema, today)
    _add_showing(session, today_film, second_cinema, today)

    past_film = _add_film(session, "Film di ieri", 2025)
    _add_showing(session, past_film, sample_cinema, today - timedelta(days=1))

    archived_film = _add_film(session, "Film archiviato", 2024)
    _add_showing(session, archived_film, sample_cinema, today)
    archived_film.removed_at = datetime(2026, 12, 1)
    session.commit()

    archived_showing_film = _add_film(session, "Spettacolo archiviato", 2023)
    _add_showing(session, archived_showing_film, sample_cinema, today, removed=True)

    response = seo_client.get("/sitemap.xml")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/xml")
    assert response.headers["cache-control"] == "public, max-age=600"
    text = response.text
    assert text.count(f"<loc>{BASE_URL}/cinema/{sample_cinema.slug}</loc>") == 1
    assert text.count(f"<loc>{BASE_URL}/cinema/{second_cinema.slug}</loc>") == 1
    assert text.count(f"<loc>{BASE_URL}/film/{today_film.id}</loc>") == 1
    assert f"/film/{past_film.id}" not in text
    assert f"/film/{archived_film.id}" not in text
    assert f"/film/{archived_showing_film.id}" not in text
    # La home c'e' una volta sola e la sitemap e' XML vero.
    assert text.count(f"<loc>{BASE_URL}/</loc>") == 1
    assert text.startswith('<?xml version="1.0" encoding="UTF-8"?>')


def test_sitemap_uses_the_run_date_as_lastmod(seo_client, session, sample_cinema):
    dataset_meta_repo.upsert_generated_at(session, datetime(2026, 12, 10, 9, 0))
    session.commit()
    _add_showing(session, _add_film(session, "Film di oggi", 2026), sample_cinema, date.today())

    response = seo_client.get("/sitemap.xml")

    assert response.status_code == 200
    assert "<lastmod>2026-12-10</lastmod>" in response.text
    # Ogni URL ha il suo lastmod: non un blocco unico alla fine.
    assert response.text.count("<lastmod>") == response.text.count("<loc>")


def test_sitemap_escapes_the_urls(session):
    """Una base con `&` non produce XML non valido."""
    xml = seo_service.sitemap_xml(session, f"{BASE_URL}/x?a=1&b=2")

    assert "&amp;b=2" in xml
    assert "?a=1&b=2" not in xml

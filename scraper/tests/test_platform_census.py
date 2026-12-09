"""Test dello strumento di censimento: campione, indizi e aggregazione, senza rete."""

from __future__ import annotations

import json

import pytest
import requests
import responses

from scraper.config import PROJECT_USER_AGENT
from scraper.tools import platform_census as census


def _cinema(slug: str, domain: str, status: str = "pending") -> dict:
    return {
        "slug": slug,
        "name": slug,
        "region": "Lombardia",
        "status": status,
        "website": f"https://www.{domain}/",
    }


def test_build_sample_takes_one_cinema_for_every_shared_domain_first():
    cinemas = [
        _cinema("a1", "piattaforma-a.it"),
        _cinema("a2", "piattaforma-a.it"),
        _cinema("a3", "piattaforma-a.it"),
        _cinema("b1", "piattaforma-b.it"),
        _cinema("b2", "piattaforma-b.it"),
        _cinema("single", "sito-singolo.it"),
    ]

    sample = census.build_sample(cinemas, sample_size=4)

    domains = [entry["slug"] for entry in sample]
    assert domains[:2] == ["a1", "b1"]


def test_build_sample_is_deterministic():
    cinemas = [_cinema(f"slug-{index:02d}", f"dominio-{index}.it") for index in range(20)]

    first = [entry["slug"] for entry in census.build_sample(cinemas, sample_size=10)]
    second = [entry["slug"] for entry in census.build_sample(list(reversed(cinemas)), sample_size=10)]

    assert first == second


def test_build_sample_never_exceeds_the_cap_per_domain():
    cinemas = [_cinema(f"slug-{index}", "grande.it") for index in range(10)]

    sample = census.build_sample(cinemas, sample_size=50)

    assert len(sample) == census.MAX_PER_DOMAIN


def test_build_sample_skips_social_and_excluded_cinemas():
    cinemas = [
        _cinema("social", "facebook.com"),
        _cinema("esclusa", "cinema-escluso.it", status="excluded"),
        _cinema("valida", "cinema-valido.it", status="covered"),
    ]

    sample = census.build_sample(cinemas, sample_size=50)

    assert [entry["slug"] for entry in sample] == ["valida"]


def test_classify_html_detects_screening_event_in_jsonld():
    html = """
    <html><head><title>Programmazione</title>
    <script type="application/ld+json">{"@graph":[{"@type":"ScreeningEvent","startDate":"2026-12-09T20:30:00+01:00"},
    {"@type":"Movie","name":"Film"}]}</script></head><body></body></html>
    """

    signals = census.classify_html(html)

    assert signals["screening_event"] is True
    assert signals["movie_schema"] is True
    assert signals["json_ld"] is True
    assert signals["title"] == "Programmazione"


def test_classify_html_detects_microdata_and_ticketing_iframe():
    html = """
    <html><body itemscope itemtype="https://schema.org/Movie">
    <div itemprop="name">Film</div>
    <iframe src="https://widget.webtic.it/booking"></iframe></body></html>
    """

    signals = census.classify_html(html)

    assert signals["microdata"] is True
    assert signals["movie_schema"] is True
    assert signals["screening_event"] is False
    assert signals["ticketing"] == ["webtic.it"]
    assert signals["iframe_hosts"] == ["widget.webtic.it"]


def test_classify_html_detects_creaweb_schedule_without_schema_org():
    html = """
    <html><body>
    <div class="filmContainer"><ul class="orari"><li>
    <div class="dayName">Mercoledi 09/12</div><span class="orario_">20:30</span>
    </li></ul></div></body></html>
    """

    signals = census.classify_html(html)

    assert signals["html_schedule"] is True
    assert signals["screening_event"] is False
    assert signals["movie_schema"] is False


def test_classify_html_detects_giometti_schedule_card():
    signals = census.classify_html('<div class="scheda-programmazione-cinema">Film</div>')

    assert signals["html_schedule"] is True


def test_platform_is_candidate_only_with_structure_and_five_cinemas():
    cinemas = [_cinema(f"uno-{index}", "strutturata.it") for index in range(5)]
    cinemas += [_cinema(f"due-{index}", "muta.it") for index in range(5)]
    cinemas += [_cinema("tre", "piccola.it")]
    cinemas += [_cinema("quattro", "facebook.com")]
    samples = [
        {"slug": entry["slug"], "domain": census.normalize_domain(entry["website"]), "status": 200, "signals": {}}
        for entry in cinemas
    ]
    samples[0]["signals"] = {"screening_event": True}

    platforms = {item["domain"]: item for item in census.aggregate_platforms(cinemas, samples)}

    assert platforms["strutturata.it"]["status"] == "candidata"
    assert platforms["muta.it"]["status"] == "pending"
    assert platforms["piccola.it"]["status"] == "sotto-soglia"
    assert platforms["facebook.com"]["status"] == "aggregatore/social"


def test_aggregate_platforms_records_blocked_and_errors():
    cinemas = [_cinema(f"blocked-{index}", "bloccata.it") for index in range(5)]
    samples = [
        {
            "slug": entry["slug"],
            "domain": "bloccata.it",
            "status": 403,
            "error": None,
            "signals": {},
        }
        for entry in cinemas
    ]

    platform = census.aggregate_platforms(cinemas, samples)[0]

    assert platform["blocked"] == 5
    assert platform["http_ok"] == 0
    assert platform["status"] == "pending"


def test_platform_is_candidate_with_html_schedule_even_without_schema_org():
    cinemas = [_cinema(f"html-{index}", "html.it") for index in range(5)]
    samples = [
        {"slug": entry["slug"], "domain": "html.it", "status": 200, "signals": {"html_schedule": True}}
        for entry in cinemas
    ]

    platform = census.aggregate_platforms(cinemas, samples)[0]

    assert platform["status"] == "candidata"


def test_build_report_counts_only_real_requests():
    cinemas = [_cinema("uno", "cinema.it")]
    samples = [
        {"slug": "uno", "domain": "cinema.it", "status": 200, "signals": {}, "error": None},
        {"slug": "due", "domain": "cinema.it", "status": None, "signals": {}, "error": "Timeout"},
    ]

    report = census.build_report(cinemas, samples, "2026-12-09")

    assert report["meta"]["requests"] == 1
    assert report["meta"]["sample_size"] == 2
    assert report["meta"]["access_date"] == "2026-12-09"


def test_load_registry_rejects_a_file_without_cinemas(tmp_path):
    broken = tmp_path / "registry.json"
    broken.write_text(json.dumps({"meta": {}}), encoding="utf-8")

    with pytest.raises(ValueError):
        census.load_registry(broken)


class FakeClock:
    """Orologio finto: `sleep` avanza il tempo simulato e registra quanto ha dormito."""

    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


@pytest.fixture
def fake_clock(monkeypatch) -> FakeClock:
    """Sostituisce l'orologio del censimento: i test non aspettano il pacing vero."""
    clock = FakeClock()
    monkeypatch.setattr(census, "time", clock)
    return clock


def _sample(slug: str, domain: str) -> dict:
    """Sala con il minimo che `fetch_sample` legge: slug, nome, regione, sito."""
    return {"slug": slug, "name": slug, "region": "Umbria", "website": f"https://www.{domain}/"}


@responses.activate
def test_fetch_sample_records_200_403_and_network_error_without_retrying(tmp_path, fake_clock):
    verde = _sample("verde", "verde.it")
    bloccata = _sample("bloccata", "bloccata.it")
    spenta = _sample("spenta", "spenta.it")
    html = '<script type="application/ld+json">{"@type":"ScreeningEvent"}</script>'
    responses.add(responses.GET, verde["website"], body=html, status=200)
    responses.add(responses.GET, bloccata["website"], status=403)
    responses.add(responses.GET, spenta["website"], body=requests.ConnectionError("host irraggiungibile"))

    results = census.fetch_sample([verde, bloccata, spenta], tmp_path, session=requests.Session())

    assert [result["status"] for result in results] == [200, 403, None]
    assert results[2]["error"].startswith("ConnectionError: ")
    # L'elenco esatto degli URL prova che il 403 non viene ritentato: un retry
    # comparirebbe come quarta chiamata.
    requested = [call.request.url for call in responses.calls]
    assert requested == [verde["website"], bloccata["website"], spenta["website"]]
    assert all(call.request.headers["User-Agent"] == PROJECT_USER_AGENT for call in responses.calls)
    assert [path.name for path in tmp_path.iterdir()] == ["verde.html"]
    assert results[0]["fixture"] == "verde.html"
    assert results[0]["signals"]["screening_event"] is True
    assert results[1]["error"] is None
    assert results[2]["fixture"] is None


@responses.activate
def test_fetch_sample_waits_the_request_interval_between_samples(tmp_path, fake_clock):
    samples = [_sample(f"cinema-{index}", f"cinema-{index}.it") for index in range(3)]
    for entry in samples:
        responses.add(responses.GET, entry["website"], body="<html></html>", status=200)

    census.fetch_sample(samples, tmp_path, session=requests.Session())

    assert fake_clock.sleeps == pytest.approx([census.REQUEST_INTERVAL_SECONDS] * 2)


def test_load_saved_samples_uses_html_without_network(tmp_path):
    html_dir = tmp_path / "html"
    html_dir.mkdir()
    (html_dir / "uno.html").write_text("<html><body>ScreeningEvent</body></html>", encoding="utf-8")
    cinemas = [_cinema("uno", "cinema.it"), _cinema("due", "cinema.it")]

    samples = census.load_saved_samples(cinemas, html_dir)

    assert [sample["slug"] for sample in samples] == ["uno"]
    assert samples[0]["signals"]["screening_event"] is True


def test_reload_report_samples_updates_signals_and_keeps_http_errors(tmp_path):
    html_dir = tmp_path / "html"
    html_dir.mkdir()
    (html_dir / "uno.html").write_text(
        '<div class="filmContainer"><span class="orario_">20:30</span></div>',
        encoding="utf-8",
    )
    report = tmp_path / "report.json"
    report.write_text(
        json.dumps(
            {
                "samples": [
                    {"slug": "uno", "status": 200, "signals": {}},
                    {"slug": "due", "status": 404, "signals": {}},
                ]
            }
        ),
        encoding="utf-8",
    )

    samples = census.reload_report_samples(report, html_dir)

    assert [sample["slug"] for sample in samples] == ["uno", "due"]
    assert samples[0]["signals"]["html_schedule"] is True
    assert samples[1]["status"] == 404


def test_normalize_domain_strips_www_and_port():
    assert census.normalize_domain("https://www.Cinema.IT:443/programmazione") == "cinema.it"
    assert census.normalize_domain("") == ""

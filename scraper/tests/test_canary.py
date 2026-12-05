"""Comportamento del canarino live delle fonti.

Nessuna rete: `retry_request` e' sostituito con un fake e la history vive in
`tmp_path`. I test coprono i quattro esiti (sano, struttura rotta, mute, non
valutabile), l'exit code per cadenza e il raggruppamento degli URL condivisi.
"""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
from types import SimpleNamespace

import requests

from scraper import canary
from scraper.config import CLARICI_MOVIES_URL, UCI_PROGRAMMING_URL
from scraper.source_canary import CANARY_SOURCES

TODAY = date(2026, 12, 20)
SNAPSHOT_DATE = "2026-11-01"
BY_SLUG = {source.slug: source for source in CANARY_SOURCES}
ALL_SLUGS = [source.slug for source in CANARY_SOURCES]


def _healthy_body() -> str:
    """Corpo che contiene il marcatore di ogni fonte: struttura sana per tutte."""
    return "\n".join(source.marker for source in CANARY_SOURCES)


def _write_snapshot(history_dir: Path, slugs_with_showings: list[str]) -> None:
    """Uno snapshot abbastanza vecchio da coprire la soglia, con gli spettacoli di oggi."""
    films = [
        {
            "title": f"Film {slug}",
            "present_in": [
                {
                    "cinema": "Sala",
                    "cinema_slug": slug,
                    "date": TODAY.isoformat(),
                    "times": ["21:00"],
                }
            ],
        }
        for slug in slugs_with_showings
    ]
    payload = {
        "generated_at": f"{SNAPSHOT_DATE}T09:00:00+01:00",
        "city": "Perugia",
        "films": films,
        "errors": [],
    }
    (history_dir / f"movies_{SNAPSHOT_DATE}.json").write_text(json.dumps(payload), encoding="utf-8")


def _install_fake_http(
    monkeypatch,
    *,
    broken_slugs: set[str] | None = None,
    failure_status: dict[str, int] | None = None,
) -> list[str]:
    """Sostituisce `retry_request` e registra gli URL richiesti."""
    broken_urls = {canary.resolve_url(BY_SLUG[slug], TODAY) for slug in (broken_slugs or set())}
    failures = {canary.resolve_url(BY_SLUG[slug], TODAY): status for slug, status in (failure_status or {}).items()}
    body = _healthy_body()
    calls: list[str] = []

    def fake_retry(method, url, session, label="", **kwargs):
        calls.append(url)
        if url in failures:
            response = requests.Response()
            response.status_code = failures[url]
            raise requests.HTTPError(f"HTTP {failures[url]}", response=response)
        if url in broken_urls:
            return SimpleNamespace(
                text="<html><body>pagina senza il contenitore atteso</body></html>",
                status_code=200,
            )
        return SimpleNamespace(text=body, status_code=200)

    monkeypatch.setattr(canary, "retry_request", fake_retry)
    return calls


def _run(monkeypatch, history_dir: Path) -> int:
    monkeypatch.setattr(canary, "today_local", lambda: TODAY)
    return canary.main(["--history-dir", str(history_dir)])


def test_exits_one_when_a_source_has_broken_structure(monkeypatch, tmp_path, capsys):
    _install_fake_http(monkeypatch, broken_slugs={"cinema-zenith"})
    _write_snapshot(tmp_path, ALL_SLUGS)

    code = _run(monkeypatch, tmp_path)
    output = capsys.readouterr().out

    assert code == 1
    assert "struttura rotta" in output
    assert "cinema-zenith" in output


def test_exits_one_when_a_weekly_source_is_silent_beyond_the_threshold(monkeypatch, tmp_path, capsys):
    _install_fake_http(monkeypatch)
    _write_snapshot(tmp_path, [slug for slug in ALL_SLUGS if slug != "cinema-melies"])

    code = _run(monkeypatch, tmp_path)
    output = capsys.readouterr().out

    assert code == 1
    assert "mute da" in output
    assert "cinema-melies" in output


def test_exits_zero_when_an_occasional_source_is_silent(monkeypatch, tmp_path, capsys):
    _install_fake_http(monkeypatch)
    _write_snapshot(tmp_path, [slug for slug in ALL_SLUGS if slug != "cinema-sala-frau"])

    code = _run(monkeypatch, tmp_path)
    output = capsys.readouterr().out

    assert code == 0
    assert "mute da" in output
    assert "cinema-sala-frau" in output


def test_prints_non_valutabile_and_exits_zero_when_the_history_is_short(monkeypatch, tmp_path, capsys):
    _install_fake_http(monkeypatch)

    code = _run(monkeypatch, tmp_path)
    output = capsys.readouterr().out

    assert code == 0
    assert "non valutabile" in output
    assert "history piu' corta di 14 giorni" in output


def test_prints_non_valutabile_and_exits_zero_when_the_get_fails(monkeypatch, tmp_path, capsys):
    _install_fake_http(monkeypatch, failure_status={"cinema-zenith": 403, "nuovo-cinema-castello": 500})
    _write_snapshot(tmp_path, ALL_SLUGS)

    code = _run(monkeypatch, tmp_path)
    output = capsys.readouterr().out

    assert code == 0
    assert "non valutabile" in output
    assert "HTTP 403" in output
    assert "HTTP 500" in output


def test_does_one_get_per_url_shared_by_two_cinemas(monkeypatch, tmp_path):
    calls = _install_fake_http(monkeypatch)
    _write_snapshot(tmp_path, ALL_SLUGS)

    code = _run(monkeypatch, tmp_path)

    expected_urls = {canary.resolve_url(source, TODAY) for source in CANARY_SOURCES}
    assert code == 0
    assert calls.count(CLARICI_MOVIES_URL) == 1
    assert len(calls) == len(expected_urls)
    assert len(calls) == len(set(calls))


def test_substitutes_the_date_in_the_uci_url(monkeypatch, tmp_path):
    calls = _install_fake_http(monkeypatch)
    _write_snapshot(tmp_path, ALL_SLUGS)

    _run(monkeypatch, tmp_path)

    assert UCI_PROGRAMMING_URL.format(date=TODAY.isoformat()) in calls
    assert all("{date}" not in url for url in calls)

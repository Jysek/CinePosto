"""Comportamento del canarino offline delle fonti (parte 1).

Copre le quattro fonti toccate dai passi 7-8 (Astra San Giustino, Ed Lewis,
Méliès, Sant'Angelo) e il calcolo del silenzio sugli snapshot `movies_*.json`.
Nessuna rete: le fixture si leggono dal disco e la history vive in `tmp_path`.
"""

from __future__ import annotations

from datetime import date
import json
import logging
from pathlib import Path

from scraper.config import SOURCE_CADENCE, SOURCE_SILENCE_DAYS
from scraper.source_canary import CANARY_SOURCES, silence_days

FIXTURES = Path(__file__).resolve().parent / "fixtures"

# Fixture datata in cui deve comparire il marcatore strutturale della voce.
EXPECTED_FIXTURES = {
    "cinema-teatro-astra-san-giustino": "astra_san_giustino_eventi_2026-12-05.html",
    "cinema-ed-lewis": "ed_lewis_eventi_2026-12-05.html",
    "cinema-melies": "cinegatti_melies_2026-12-03.html",
    "sant-angelo-cinematografo": "cinegatti_santangelo_2026-12-05.html",
}


def _write_snapshot(history_dir: Path, snapshot_date: str, showings: list[tuple[str, str]]) -> Path:
    """Scrive uno snapshot con uno spettacolo per ogni coppia (slug, data)."""
    payload = {
        "generated_at": f"{snapshot_date}T09:00:00+01:00",
        "city": "Perugia",
        "films": [
            {
                "title": "Film di prova",
                "present_in": [
                    {"cinema": "Sala", "cinema_slug": slug, "date": day, "times": ["21:00"]} for slug, day in showings
                ],
            }
        ],
        "errors": [],
    }
    path = history_dir / f"movies_{snapshot_date}.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_returns_zero_when_the_cinema_has_a_showing_today(tmp_path):
    # Arrange: history ampia (copre la soglia) e uno showing di oggi.
    _write_snapshot(tmp_path, "2026-11-01", [])
    _write_snapshot(tmp_path, "2026-12-20", [("cinema-melies", "2026-12-20")])

    # Act
    result = silence_days("cinema-melies", date(2026, 12, 20), tmp_path)

    # Assert
    assert result == 0


def test_returns_the_days_since_the_last_showing(tmp_path):
    # Arrange: l'ultimo spettacolo è 9 giorni prima di oggi.
    _write_snapshot(tmp_path, "2026-11-01", [])
    _write_snapshot(tmp_path, "2026-12-11", [("cinema-melies", "2026-12-11")])

    # Act
    result = silence_days("cinema-melies", date(2026, 12, 20), tmp_path)

    # Assert
    assert result == 9


def test_returns_none_when_the_history_is_shorter_than_the_silence_threshold(tmp_path):
    # Arrange: un solo snapshot recente, meno di SOURCE_SILENCE_DAYS di copertura.
    _write_snapshot(tmp_path, "2026-12-18", [("cinema-melies", "2026-12-18")])

    # Act
    result = silence_days("cinema-melies", date(2026, 12, 20), tmp_path)

    # Assert: il silenzio non è giudicabile su una finestra così corta.
    assert SOURCE_SILENCE_DAYS > 2
    assert result is None


def test_skips_a_malformed_snapshot_without_raising(tmp_path, caplog):
    # Arrange: uno snapshot valido e uno con JSON rotto.
    _write_snapshot(tmp_path, "2026-11-01", [("cinema-melies", "2026-11-01")])
    (tmp_path / "movies_2026-12-19.json").write_text("{ non è JSON", encoding="utf-8")

    # Act
    with caplog.at_level(logging.WARNING, logger="scraper.source_canary"):
        result = silence_days("cinema-melies", date(2026, 12, 20), tmp_path)

    # Assert: lo snapshot rotto non blocca il calcolo e finisce nel log.
    assert result == 49
    assert "movies_2026-12-19.json" in caplog.text


def test_declares_the_four_sources_with_coherent_cadence_and_marker():
    # Arrange
    sources = {source.slug: source for source in CANARY_SOURCES}

    # Assert
    assert set(sources) == set(EXPECTED_FIXTURES)
    for slug, fixture_name in EXPECTED_FIXTURES.items():
        source = sources[slug]
        assert source.url.startswith("https://")
        assert source.label.strip()
        assert source.marker.strip()
        assert source.cadence == SOURCE_CADENCE[slug]
        fixture_html = (FIXTURES / fixture_name).read_text(encoding="utf-8")
        assert source.marker in fixture_html

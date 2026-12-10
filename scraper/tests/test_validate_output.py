"""Test della regola `province` in `validate_cinemas`.

Tutte le sale di cinemas.json sono coperte dal registro: la provincia fa parte
del contratto, quindi mancante o vuota e' un errore critico (exit code 1), non
un avviso da tollerare.
"""

import json

import pytest

import validate_output


def _write_cinemas(tmp_path, cinemas) -> None:
    path = tmp_path / "cinemas.json"
    path.write_text(json.dumps({"cinemas": cinemas}), encoding="utf-8")
    return path


def _cinema(**extra) -> dict:
    base = {
        "slug": "sala-test",
        "name": "Sala Test",
        "lat": 43.0,
        "lon": 12.0,
        "website": "https://example.com",
        "maps_place_url": "https://www.google.com/maps/place/Sala+Test/@43.0,12.0,17z",
    }
    base.update(extra)
    return base


def _validate(tmp_path, monkeypatch, cinemas):
    """Esegue validate_cinemas su un file isolato e torna (ERRORS, WARNINGS)."""
    monkeypatch.setattr(validate_output, "CINEMAS_JSON", _write_cinemas(tmp_path, cinemas))
    monkeypatch.setattr(validate_output, "ERRORS", [])
    monkeypatch.setattr(validate_output, "WARNINGS", [])
    validate_output.validate_cinemas()
    return validate_output.ERRORS, validate_output.WARNINGS


def test_cinema_without_province_is_a_critical_error(tmp_path, monkeypatch):
    errors, _ = _validate(tmp_path, monkeypatch, [_cinema()])

    assert any("province mancante" in error for error in errors)


def test_cinema_with_empty_province_is_a_critical_error(tmp_path, monkeypatch):
    errors, _ = _validate(tmp_path, monkeypatch, [_cinema(province="   ")])

    assert any("province mancante" in error for error in errors)


@pytest.mark.parametrize("province", ["Perugia", "Terni"])
def test_cinema_with_province_has_no_error(tmp_path, monkeypatch, province):
    errors, _ = _validate(tmp_path, monkeypatch, [_cinema(province=province)])

    assert errors == []

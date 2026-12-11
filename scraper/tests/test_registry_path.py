"""Test della risoluzione del file del registro nei layout di sviluppo e container.

Il P0 del 2026-12-11: l'immagine installava lo scraper in site-packages, quindi
`__file__.parent.parent` puntava a `site-packages/data/`, inesistente, e la run
partiva senza sale. Qui si fissa il contratto: override esplicito, sorgente
(dev e installazione editable), pacchetto installato, e percorso atteso quando
manca tutto.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from scraper import registry

BASE_DIR = Path(__file__).resolve().parent.parent


def _write_registry(path: Path, slugs: list[str]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"cinemas": [{"slug": slug, "status": "covered", "name": slug} for slug in slugs]}),
        encoding="utf-8",
    )
    return path


def test_development_module_resolves_the_checkout_registry():
    """In sviluppo il modulo vive accanto ai dati e deve leggerli, non un fallback."""
    checkout_registry = BASE_DIR / "data" / "cinemas_master.json"

    assert registry.REGISTRY_PATH == checkout_registry
    assert registry.REGISTRY_PATH.is_file()


def test_override_env_wins_over_both_existing_layouts(tmp_path):
    source = _write_registry(tmp_path / "src" / "data" / "cinemas_master.json", ["dal-sorgente"])
    installed = _write_registry(
        tmp_path / "site-packages" / "scraper" / "data" / "cinemas_master.json", ["dal-pacchetto"]
    )
    override = tmp_path / "override.json"

    resolved = registry.resolve_registry_path(
        tmp_path / "src" / "scraper" / "registry.py",
        {registry.REGISTRY_ENV: str(override)},
    )

    assert source.is_file() and installed.is_file()
    assert resolved == override.resolve()


def test_override_env_is_not_ignored_when_its_file_is_missing(tmp_path):
    """Un override esplicito sbagliato deve emergere col suo percorso, non sparire."""
    override = tmp_path / "manca.json"

    resolved = registry.resolve_registry_path(
        tmp_path / "src" / "scraper" / "registry.py",
        {registry.REGISTRY_ENV: str(override)},
    )

    assert resolved == override.resolve()


def test_editable_container_layout_finds_the_registry_next_to_the_source(tmp_path):
    """Con `pip install -e` il modulo e' in /opt/scraper-src/scraper e i dati in /opt/scraper-src/data."""
    source = _write_registry(tmp_path / "opt" / "scraper-src" / "data" / "cinemas_master.json", ["dal-sorgente"])
    module_file = tmp_path / "opt" / "scraper-src" / "scraper" / "registry.py"

    resolved = registry.resolve_registry_path(module_file, {})

    assert resolved == source


def test_source_adjacent_wins_over_the_installed_package_copy(tmp_path):
    source = _write_registry(tmp_path / "src" / "data" / "cinemas_master.json", ["dal-sorgente"])
    _write_registry(tmp_path / "src" / "scraper" / "data" / "cinemas_master.json", ["dal-pacchetto"])
    module_file = tmp_path / "src" / "scraper" / "registry.py"

    resolved = registry.resolve_registry_path(module_file, {})

    assert resolved == source


def test_installed_package_data_is_the_fallback(tmp_path):
    """Installazione non editable con i dati dentro il pacchetto: si usa `scraper/data/`."""
    installed = _write_registry(
        tmp_path / "site-packages" / "scraper" / "data" / "cinemas_master.json", ["dal-pacchetto"]
    )
    module_file = tmp_path / "site-packages" / "scraper" / "registry.py"

    resolved = registry.resolve_registry_path(module_file, {})

    assert resolved == installed


def test_missing_registry_returns_the_source_path_and_the_warning_names_it(tmp_path, caplog):
    """Nessun candidato esiste: resta il percorso atteso e l'errore dice quale file manca."""
    module_file = tmp_path / "src" / "scraper" / "registry.py"
    expected_missing = tmp_path / "src" / "data" / "cinemas_master.json"

    resolved = registry.resolve_registry_path(module_file, {})

    assert resolved == expected_missing
    assert not resolved.exists()
    with caplog.at_level(logging.WARNING, logger="scraper.registry"):
        assert registry.load_cinemas(resolved) == []
    assert "Registro sale illeggibile" in caplog.text
    assert str(expected_missing) in caplog.text

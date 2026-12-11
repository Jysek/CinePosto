"""Contratto dell'immagine Fly: lo scraper deve leggere il registro dal sorgente.

Il 2026-12-11 la produzione ha passato una giornata senza scrape perche' il
Dockerfile installava `scraper/` in `site-packages` (copia) mentre
`registry.py` cerca `data/cinemas_master.json` accanto al sorgente. Con l'install
non editable il percorso diventava `site-packages/data/...`, inesistente, e ogni
run falliva con "Nessuna sala selezionata dai filtri".

Questo test non builda l'immagine (lento e dipendente dalla rete): blocca la
regressione nel punto in cui e' nata, cioe' la forma dell'installazione.
"""

from pathlib import Path

DOCKERFILE = Path(__file__).resolve().parents[2] / "deploy" / "fly.Dockerfile"


def test_scraper_is_installed_editable_so_the_registry_stays_next_to_its_source():
    assert DOCKERFILE.is_file(), f"Dockerfile di produzione assente: {DOCKERFILE}"
    righe = [
        riga.strip()
        for riga in DOCKERFILE.read_text(encoding="utf-8").splitlines()
        if riga.strip().startswith("RUN pip install")
    ]

    assert "RUN pip install -e /opt/scraper-src" in righe, (
        "Lo scraper deve essere installato in editable mode: senza, "
        "registry.py cerca il registro in site-packages/data e la run notturna "
        f"fallisce. Righe trovate: {righe}"
    )

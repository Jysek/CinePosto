"""Le fixture sono pagine reali: non devono contenere credenziali di terze parti.

La ricognizione salva l'HTML così com'è, e i siti possono incorporare chiavi API
lato client (Google Maps, analytics) o token. Una chiave committata resta nella
storia del repository anche dopo la rimozione, quindi la guardia gira su ogni
fixture e fallisce prima del commit.
"""

from __future__ import annotations

from pathlib import Path
import re

import pytest

FIXTURES = Path(__file__).resolve().parent / "fixtures"

# Forme di credenziale che non hanno mai un motivo legittimo in una fixture:
# sono identificatori con un prefisso riconoscibile, non testo di pagina.
CREDENTIAL_PATTERNS = {
    "google_api_key": re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    "aws_access_key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "github_token": re.compile(r"gh[pousr]_[0-9A-Za-z]{36,}"),
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}

FIXTURE_FILES = sorted(path for path in FIXTURES.iterdir() if path.is_file())


@pytest.mark.parametrize("fixture", FIXTURE_FILES, ids=lambda path: path.name)
def test_fixture_contains_no_credentials(fixture: Path):
    """Nessuna fixture contiene una chiave API o una chiave privata."""
    text = fixture.read_text(encoding="utf-8", errors="replace")

    found = [name for name, pattern in CREDENTIAL_PATTERNS.items() if pattern.search(text)]

    assert found == [], f"{fixture.name}: credenziali trovate ({', '.join(found)})"

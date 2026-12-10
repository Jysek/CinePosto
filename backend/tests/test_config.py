"""Test delle Settings: i segreti non devono mai finire nei log di produzione.

Il token admin protegge gli endpoint di riimportazione. In sviluppo è comodo generarlo
al volo (e stamparlo, per poterlo usare); in produzione no: o c'è, o il processo non parte.
"""

import ipaddress

from pydantic import ValidationError
import pytest

from app.config import Settings

VALID_TOKEN = "token-di-prova-lungo-abbastanza-1234567890"


def _settings(**overrides) -> Settings:
    """Costruisce Settings senza leggere il file .env (i test devono essere ermetici)."""
    return Settings(_env_file=None, **overrides)


def test_uses_the_token_from_configuration_when_present():
    settings = _settings(env="production", admin_token=VALID_TOKEN)

    assert settings.admin_token == VALID_TOKEN


def test_generates_a_random_token_in_development_when_missing(capsys):
    settings = _settings(env="development", admin_token="")

    assert len(settings.admin_token) >= 32
    assert settings.admin_token in capsys.readouterr().out


def test_replaces_the_placeholder_token_in_development():
    settings = _settings(env="development", admin_token="change-me-before-deploy")

    assert settings.admin_token != "change-me-before-deploy"
    assert len(settings.admin_token) >= 32


def test_refuses_to_start_in_production_without_a_token():
    with pytest.raises(ValidationError, match="ADMIN_TOKEN è obbligatorio"):
        _settings(env="production", admin_token="")


def test_never_prints_the_token_in_production(capsys):
    placeholder = "change-me-before-deploy"

    with pytest.raises(ValidationError):
        _settings(env="production", admin_token=placeholder)

    captured = capsys.readouterr()
    assert placeholder not in captured.out
    assert placeholder not in captured.err


def test_no_proxy_is_trusted_by_default():
    """Fuori produzione la chiave del limiter resta il peer diretto."""
    assert _settings(trusted_proxies="").trusted_proxies_networks == ()


def test_parses_the_trusted_proxies_csv_into_networks():
    settings = _settings(trusted_proxies=" 172.16.0.0/12 , fdaa::/16 ,, ")

    assert settings.trusted_proxies_networks == (
        ipaddress.ip_network("172.16.0.0/12"),
        ipaddress.ip_network("fdaa::/16"),
    )


def test_invalid_trusted_proxy_fails_fast():
    """Una rete scritta male deve fermare l'avvio, non far contare tutti insieme."""
    settings = _settings(trusted_proxies="non-un-indirizzo")

    with pytest.raises(ValueError, match="TRUSTED_PROXIES: voce non valida 'non-un-indirizzo'"):
        _ = settings.trusted_proxies_networks


def test_client_ip_header_is_empty_by_default():
    """Senza un header esplicito del deployment la chiave resta sullo scan XFF."""
    assert _settings().client_ip_header == ""

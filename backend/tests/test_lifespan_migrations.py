"""Test del lifespan: le migrazioni girano a ogni avvio, non solo nel seed delle 09:00.

Prova di regressione del P0 `main.py:76`: un DB di produzione che esiste già non
viene alterato da `create_all`, quindi senza le due migrazioni nel lifespan ogni
endpoint che carica `Cinema` risponde 500 finché non gira il seed notturno.
"""

import ipaddress

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app


def _legacy_database_engine(db_path):
    """Engine SQLite su file con lo schema di un DB già in produzione.

    `create_all` costruisce lo schema nuovo, poi si tolgono l'indice e la colonna
    `province` per riprodurre un DB creato prima che quel campo esistesse. La riga
    inserita non ha `province`: è lo storico che il seed non ricrea.
    """
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.exec_driver_sql("DROP INDEX IF EXISTS ix_cinemas_province")
        conn.exec_driver_sql("ALTER TABLE cinemas DROP COLUMN province")
        conn.exec_driver_sql(
            "INSERT INTO cinemas (slug, name, city, address, region, lat, lon) "
            "VALUES ('sala-legacy', 'Sala Legacy', 'Perugia', 'Via Test 1', 'Umbria', 43.1, 12.39)"
        )
    return engine


def test_lifespan_migrates_a_legacy_db_before_serving_requests(tmp_path, monkeypatch):
    """DB legacy senza `cinemas.province`: il lifespan la aggiunge e GET /cinema risponde 200."""
    legacy_engine = _legacy_database_engine(tmp_path / "legacy.db")
    # Il lifespan usa l'engine del modulo: sostituirlo è ciò che porta la migrazione
    # sul DB legacy invece che sull'engine di produzione.
    monkeypatch.setattr("app.main.engine", legacy_engine)

    TestSessionLocal = sessionmaker(bind=legacy_engine, autocommit=False, autoflush=False)

    def _override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    try:
        # Come in produzione: un 500 è una risposta, non un'eccezione da sollevare nel test.
        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.get("/api/v1/cinema")
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["slug"] == "sala-legacy"
    assert body[0]["province"] is None


def test_lifespan_builds_the_poster_limiter_and_trusted_proxies_from_settings(monkeypatch):
    """Dopo lo startup i due stati letti dal middleware del rate limit vengono dalle settings."""

    class _StubSettings:
        rate_limit_requests = 7
        rate_limit_window_seconds = 11
        poster_rate_limit_requests = 3
        trusted_proxies_networks = (ipaddress.ip_network("10.0.0.0/8"),)
        client_ip_header = "fly-client-ip"

    monkeypatch.setattr("app.main.get_settings", lambda: _StubSettings())

    with TestClient(app):
        pass

    assert app.state.rate_limiter.limit == 7
    assert app.state.poster_rate_limiter.limit == 3
    assert app.state.poster_rate_limiter.window_seconds == 11
    assert app.state.trusted_proxies == (ipaddress.ip_network("10.0.0.0/8"),)
    assert app.state.client_ip_header == "fly-client-ip"

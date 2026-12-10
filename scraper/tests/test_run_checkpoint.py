"""Checkpoint e ripresa delle run: una sala già fatta non si rifà, una parziale si dichiara.

Le run dei test usano connettori finti e un RUN_DIR in tmp_path: nessuna rete,
nessun file nel repository. Il budget è governato da un orologio finto, così il
test non aspetta davvero.
"""

from __future__ import annotations

from datetime import date
import json

import pytest

import scraper.main as main_module
from scraper.models import Film, ScrapeResult, Showing

TODAY = date(2026, 12, 9)


def _film(title: str) -> Film:
    return Film(
        title=title,
        title_normalized=title.lower(),
        present_in=[Showing(cinema="Sala Finta", cinema_slug="sala-finta", date=TODAY.isoformat(), times=["20:00"])],
    )


class FakeConnector:
    """Connettore senza rete: conta le chiamate e restituisce i film configurati."""

    def __init__(self, slug: str, name: str, films: list[Film] | None = None) -> None:
        self.cinema_slug = slug
        self.cinema_name = name
        self.films = list(films or [])
        self.calls = 0

    def scrape(self, today, dates=None):
        self.calls += 1
        return ScrapeResult(films=list(self.films), errors=[])


def _seed_state(day: date, *, complete: bool, completed: list[str], pending: list[str]) -> None:
    """Scrive uno state.json come lo lascerebbe una run interrotta il giorno indicato."""
    run_dir = main_module.RUN_DIR
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "state.json").write_text(
        json.dumps(
            {
                "date": day.isoformat(),
                "complete": complete,
                "reason": None if complete else "budget",
                "started_at": f"{day.isoformat()}T09:00:00",
                "updated_at": f"{day.isoformat()}T09:01:00",
                "completed": completed,
                "pending": pending,
            }
        ),
        encoding="utf-8",
    )


def _seed_checkpoint(slug: str, day: date, films: list[Film], *, fresh: bool) -> None:
    """Scrive il checkpoint di una sala con lo stesso formato di `_write_checkpoint`."""
    from scraper.models import film_to_dict

    results = main_module.RUN_DIR / "results"
    results.mkdir(parents=True, exist_ok=True)
    (results / f"{slug}.json").write_text(
        json.dumps(
            {
                "slug": slug,
                "name": slug,
                "date": day.isoformat(),
                "fresh": fresh,
                "failed": False,
                "films": [film_to_dict(f) for f in films],
                "errors": [],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def _read_state() -> dict:
    return json.loads((main_module.RUN_DIR / "state.json").read_text(encoding="utf-8"))


@pytest.fixture
def isolated_run(monkeypatch, tmp_path):
    """Isola la run: RUN_DIR e i quattro JSON finali in tmp_path, scritture vere."""
    output = tmp_path / "output"
    output.mkdir()
    monkeypatch.setattr(main_module, "RUN_DIR", tmp_path / ".run")
    monkeypatch.setattr(main_module, "MOVIES_JSON", output / "movies.json")
    monkeypatch.setattr(main_module, "FILMS_JSON", output / "films.json")
    monkeypatch.setattr(main_module, "SHOWINGS_JSON", output / "showings.json")
    monkeypatch.setattr(main_module, "CINEMAS_JSON", output / "cinemas.json")
    monkeypatch.setattr(main_module, "today_local", lambda: TODAY)
    monkeypatch.setattr(main_module, "get_week_dates", lambda: [TODAY.isoformat()] * 8)
    monkeypatch.setattr(main_module, "load_previous_movies", lambda: [])
    monkeypatch.setattr(main_module, "merge_films", lambda new, previous, today: list(new))
    monkeypatch.setattr(main_module, "enrich_film", lambda film: film)
    monkeypatch.setattr(main_module, "_save_cache", lambda slug, films: None)
    monkeypatch.setattr(main_module, "save_snapshot", lambda today: None)
    monkeypatch.setattr(main_module, "write_errors", lambda errors, today: None)
    return output


def test_run_exit_code_succeeds_when_the_budget_stopped_the_run():
    # Il budget è una scelta operativa: uscire 1 farebbe sembrare rotta una run
    # interrotta di proposito, e il job non deve trattarla come un fallimento.
    assert main_module.run_exit_code(main_module.ScrapeSummary(0, 0, budget_exhausted=True)) == 0


def test_budget_exhausted_exits_zero_and_leaves_partial_state_without_final_json(isolated_run, monkeypatch):
    prima = FakeConnector("sala-a", "Sala A", films=[_film("Film A")])
    seconda = FakeConnector("sala-b", "Sala B", films=[_film("Film B")])
    monkeypatch.setattr(main_module, "connectors_for", lambda region=None, chain=None: [prima, seconda])
    # Prima lettura: calcolo della deadline. Seconda: il budget è già scaduto.
    orologio = iter([0.0, 100.0])
    monkeypatch.setattr(main_module.time, "monotonic", lambda: next(orologio))
    # Un movies.json di una run precedente: il budget non deve toccarlo.
    sentinella = {"sentinella": "run precedente"}
    (isolated_run / "movies.json").write_text(json.dumps(sentinella), encoding="utf-8")

    exit_code = main_module.main(["--once", "--budget-seconds", "0.001"])

    assert exit_code == 0
    assert prima.calls == 0 and seconda.calls == 0
    state = _read_state()
    assert state["complete"] is False
    assert state["reason"] == "budget"
    assert state["completed"] == []
    assert state["pending"] == ["sala-a", "sala-b"]
    # I JSON finali non vengono né creati né sovrascritti da una run parziale.
    assert json.loads((isolated_run / "movies.json").read_text(encoding="utf-8")) == sentinella
    assert not (isolated_run / "films.json").exists()
    assert not (isolated_run / "showings.json").exists()
    assert not (isolated_run / "cinemas.json").exists()


def test_interrupted_run_resumes_without_rerunning_the_completed_cinemas(isolated_run, monkeypatch):
    sala_a = FakeConnector("sala-a", "Sala A", films=[_film("Zeta")])
    sala_b = FakeConnector("sala-b", "Sala B", films=[_film("Alfa")])
    sala_c = FakeConnector("sala-c", "Sala C", films=[_film("Omega")])
    connettori = [sala_a, sala_b, sala_c]
    monkeypatch.setattr(main_module, "connectors_for", lambda region=None, chain=None: connettori)

    # Prima run: la sala A finisce, poi il budget scade prima della sala B.
    orologio = iter([0.0, 1.0, 11.0])
    monkeypatch.setattr(main_module.time, "monotonic", lambda: next(orologio))
    prima = main_module.run_scraper(budget_seconds=10.0)

    assert prima.budget_exhausted is True
    assert [connector.calls for connector in connettori] == [1, 0, 0]
    checkpoint = json.loads((main_module.RUN_DIR / "results" / "sala-a.json").read_text(encoding="utf-8"))
    assert checkpoint["fresh"] is True
    assert [film["title"] for film in checkpoint["films"]] == ["Zeta"]
    state = _read_state()
    assert state["completed"] == ["sala-a"]
    assert state["pending"] == ["sala-b", "sala-c"]

    # Seconda run senza budget: la sala A non si tocca, le altre due sì.
    monkeypatch.setattr(main_module.time, "monotonic", lambda: 0.0)
    seconda = main_module.run_scraper()

    assert [connector.calls for connector in connettori] == [1, 1, 1]
    state = _read_state()
    assert state["complete"] is True
    assert state["reason"] is None
    assert state["completed"] == ["sala-a", "sala-b", "sala-c"]
    assert state["pending"] == []
    # Il checkpoint fresco di oggi di sala-a vale come fonte fresca anche in ripresa.
    assert seconda.fresh_sources == 3
    assert seconda.active_films == 3


def test_resumed_checkpoint_counts_as_fresh_source_only_when_fresh(isolated_run, monkeypatch):
    fresca = FakeConnector("sala-fresca", "Sala Fresca", films=[_film("Zeta")])
    da_cache = FakeConnector("sala-cache", "Sala Cache", films=[_film("Alfa")])
    connettori = [fresca, da_cache]
    monkeypatch.setattr(main_module, "connectors_for", lambda region=None, chain=None: connettori)
    _seed_state(TODAY, complete=False, completed=["sala-fresca", "sala-cache"], pending=[])
    _seed_checkpoint("sala-fresca", TODAY, [_film("Zeta")], fresh=True)
    _seed_checkpoint("sala-cache", TODAY, [_film("Alfa")], fresh=False)

    summary = main_module.run_scraper()

    # Nessuno scraping: i checkpoint sono il risultato definitivo delle due sale.
    assert fresca.calls == 0 and da_cache.calls == 0
    assert summary.fresh_sources == 1
    assert summary.active_films == 2
    assert _read_state()["complete"] is True


def test_new_run_ignores_the_previous_days_checkpoints(isolated_run, monkeypatch):
    ieri = date(2026, 12, 8)
    sala_a = FakeConnector("sala-a", "Sala A", films=[_film("Zeta")])
    sala_b = FakeConnector("sala-b", "Sala B", films=[_film("Alfa")])
    connettori = [sala_a, sala_b]
    monkeypatch.setattr(main_module, "connectors_for", lambda region=None, chain=None: connettori)
    _seed_state(ieri, complete=False, completed=["sala-a"], pending=["sala-b"])
    _seed_checkpoint("sala-a", ieri, [_film("Film vecchio")], fresh=True)

    summary = main_module.run_scraper()

    # I checkpoint di ieri non valgono per oggi: entrambe le sale vengono rifatte
    # e il vecchio risultato viene sostituito da quello della run di oggi.
    assert [connector.calls for connector in connettori] == [1, 1]
    assert summary.active_films == 2
    checkpoint = json.loads((main_module.RUN_DIR / "results" / "sala-a.json").read_text(encoding="utf-8"))
    assert checkpoint["date"] == TODAY.isoformat()
    assert [film["title"] for film in checkpoint["films"]] == ["Zeta"]
    state = _read_state()
    assert state["date"] == TODAY.isoformat()
    assert state["complete"] is True
    assert state["completed"] == ["sala-a", "sala-b"]
    assert state["pending"] == []


def test_filtered_chain_run_keeps_final_json_and_writes_partial_outputs(isolated_run, monkeypatch):
    """P0: una run per catena non deve sovrascrivere il palinsesto completo.

    Scenario: la catena ha due sale su trenta. `main()` esce 1, i quattro JSON
    finali restano byte-identici a prima e i quattro parziali finiscono in
    RUN_DIR/partial, con lo stato `partial` che lascia riprendere le sale fatte.
    """
    sala_a = FakeConnector("thespace-perugia", "The Space Cinema Perugia", films=[_film("Zeta")])
    sala_b = FakeConnector("thespace-mestre", "The Space Cinema Mestre", films=[_film("Alfa")])
    chiamate: list[tuple[str | None, str | None]] = []

    def connectors_for(region=None, chain=None):
        chiamate.append((region, chain))
        return [sala_a, sala_b]

    monkeypatch.setattr(main_module, "connectors_for", connectors_for)
    finali = [
        main_module.MOVIES_JSON,
        main_module.FILMS_JSON,
        main_module.SHOWINGS_JSON,
        main_module.CINEMAS_JSON,
    ]
    sentinelle = {path.name: f'{{"sentinella": "{path.name}"}}'.encode() for path in finali}
    for path in finali:
        path.write_bytes(sentinelle[path.name])

    exit_code = main_module.main(["--once", "--only-chain", "The Space Cinema"])

    assert exit_code == 1
    assert chiamate == [(None, "The Space Cinema")]
    assert {path.name: path.read_bytes() for path in finali} == sentinelle
    partial_dir = main_module.RUN_DIR / "partial"
    assert partial_dir.is_dir()
    for nome in sentinelle:
        assert (partial_dir / nome).is_file()
    parziale = json.loads((partial_dir / "movies.json").read_text(encoding="utf-8"))
    assert sorted(film["title"] for film in parziale["films"]) == ["Alfa", "Zeta"]
    state = _read_state()
    assert state["complete"] is False
    assert state["reason"] == "partial"
    assert state["completed"] == ["thespace-perugia", "thespace-mestre"]


def test_empty_selection_exits_one_without_creating_any_file(isolated_run, monkeypatch):
    """Selezione vuota: nessuna run, nessun JSON finale e nessuno stato da riprendere."""
    monkeypatch.setattr(main_module, "connectors_for", lambda region=None, chain=None: [])

    exit_code = main_module.main(["--once", "--only-region", "Marte"])

    assert exit_code == 1
    assert not main_module.RUN_DIR.exists()
    for path in (
        main_module.MOVIES_JSON,
        main_module.FILMS_JSON,
        main_module.SHOWINGS_JSON,
        main_module.CINEMAS_JSON,
    ):
        assert not path.exists()


class ConnectorRotto(FakeConnector):
    """Connettore che fallisce sempre: serve a misurare l'attesa del retry."""

    def scrape(self, today, dates=None):
        self.calls += 1
        raise RuntimeError("CDN irraggiungibile")


def test_budget_caps_retry_wait_and_calls_scrape_once(isolated_run, monkeypatch):
    """P1: il retry non può sforare il budget con lo sleep fisso di RETRY_DELAY.

    Con tetto di 10 secondi e la sala già fallita, l'orologio finto deve avanzare
    al massimo del residuo (10s), non di RETRY_DELAY (300s): allo scadere la run
    chiude come `budget_exhausted` senza ritentare la sala.
    """
    rotta = ConnectorRotto("sala-rotta", "Sala Rotta")
    monkeypatch.setattr(main_module, "connectors_for", lambda region=None, chain=None: [rotta])
    # Nessuna cache reale per la sala: il fallback non deve nascondere il retry.
    monkeypatch.setattr(main_module, "_load_cache", lambda slug: None)
    adesso = [0.0]
    sospensioni: list[float] = []

    def orologio_avanzato(secondi: float) -> None:
        sospensioni.append(secondi)
        adesso[0] += secondi

    monkeypatch.setattr(main_module.time, "monotonic", lambda: adesso[0])
    monkeypatch.setattr(main_module.time, "sleep", orologio_avanzato)

    summary = main_module.run_scraper(budget_seconds=10.0)

    assert summary.budget_exhausted is True
    assert rotta.calls == 1
    assert adesso[0] <= 10.0
    assert sospensioni == [10.0]

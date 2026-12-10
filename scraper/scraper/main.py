"""Entry point: orchestrates scraper run, deduplication, Wikidata enrichment, and JSON output."""

from __future__ import annotations

import argparse
from dataclasses import replace
from datetime import datetime
import json
import logging
import shutil
import sys
import time
from typing import NamedTuple

from scraper.config import (
    CACHE_DIR,
    CINEMA_LOCATIONS,
    CINEMAS_JSON,
    CITY,
    FILMS_JSON,
    LOG_FORMAT,
    LOG_LEVEL,
    MOVIES_JSON,
    RUN_DIR,
    SCHEDULE_INTERVAL_HOURS,
    SCRAPER_LOG,
    SHOWINGS_JSON,
    get_week_dates,
    today_local,
)
from scraper.config import (
    SCRAPER_RETRY_DELAY as RETRY_DELAY,
)
from scraper.delta import load_previous_movies, merge_films, save_snapshot
from scraper.errors import write_errors
from scraper.metadata import enrich_film
from scraper.models import (
    CinemaError,
    Film,
    ScrapeResult,
    Showing,
    cinemas_to_json,
    film_to_dict,
    films_to_json,
    output_to_json,
    showings_to_json,
)
from scraper.normalizer import pick_fuller_description
from scraper.registry import connectors_for
from scraper.run_state import (
    film_from_dict,
    prepare_run,
    write_checkpoint,
    write_state,
)
from scraper.run_state import (
    write_atomic as _write_atomic,
)
from scraper.title_aliases import canonical_title, match_cross_source

logger = logging.getLogger("cinema_scraper")


def _save_cache(cinema_slug: str, films: list[Film]) -> None:
    """Salva l'ultimo risultato buono del connettore in output/cache/<slug>.json.

    È la rete di sicurezza per run future: se domani il sito è irraggiungibile,
    si riparte da questi dati invece di perdere il cinema (vedi _load_cache).
    """
    try:
        cache_file = CACHE_DIR / f"{cinema_slug}.json"
        data = [film_to_dict(f) for f in films]
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info("  Cache saved for %s (%d films)", cinema_slug, len(films))
    except Exception as exc:
        logger.warning("  Failed to save cache for %s: %s", cinema_slug, exc)


def _load_cache(cinema_slug: str) -> list[Film] | None:
    """Ricostruisce i Film dell'ultima run buona del connettore; None se cache assente/corrotta.

    Usato come fallback quando un connettore fallisce anche dopo il retry:
    meglio dati di ieri che un cinema sparito dall'app.
    """
    try:
        cache_file = CACHE_DIR / f"{cinema_slug}.json"
        if not cache_file.exists():
            return None
        with open(cache_file, encoding="utf-8") as f:
            data = json.load(f)
        films = [film_from_dict(d) for d in data]
        logger.info("  Cache loaded for %s (%d films)", cinema_slug, len(films))
        return films
    except Exception as exc:
        logger.warning("  Failed to load cache for %s: %s", cinema_slug, exc)
        return None


def setup_logging() -> None:
    """Configura il logging su stdout (journald in produzione) + file scraper.log."""
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL, logging.INFO),
        format=LOG_FORMAT,
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(str(SCRAPER_LOG), encoding="utf-8"),
        ],
    )


class ScrapeSummary(NamedTuple):
    """Esito minimo di una run per il codice di uscita del processo."""

    active_films: int
    fresh_sources: int
    budget_exhausted: bool = False
    partial: bool = False


def _deadline_reached(deadline: float | None) -> bool:
    """True se il budget della run è scaduto. Nessun budget = mai scaduto."""
    return deadline is not None and time.monotonic() >= deadline


def _close_browser() -> None:
    """Chiude il browser condiviso a fine run; best-effort, mai fatale."""
    try:
        from scraper.browser import close_browser

        close_browser()
    except Exception as exc:
        # Mai silenzio su un errore: la pulizia del browser puo' fallire (processo
        # gia' chiuso, browser mai avviato) e allora si logga e basta.
        logger.warning("Browser cleanup failed: %s", exc)


def _write_partial_outputs(output: dict, active_films: list[Film], week_dates: list[str]) -> None:
    """Scrive i quattro JSON di una run filtrata in RUN_DIR/partial, svuotata prima.

    I nomi dei file restano quelli finali: cambia solo la cartella, così il
    contratto JSON è identico. Lo svuotamento evita che un file di una run
    precedente sopravviva come se appartenesse a questa.
    """
    partial_dir = RUN_DIR / "partial"
    shutil.rmtree(partial_dir, ignore_errors=True)
    partial_dir.mkdir(parents=True, exist_ok=True)
    _write_atomic(partial_dir / MOVIES_JSON.name, output)
    _write_atomic(partial_dir / FILMS_JSON.name, films_to_json(active_films))
    _write_atomic(
        partial_dir / SHOWINGS_JSON.name,
        showings_to_json(active_films, week_dates[0], week_dates[-1]),
    )
    _write_atomic(partial_dir / CINEMAS_JSON.name, cinemas_to_json(CINEMA_LOCATIONS))


def run_scraper(
    connectors: list | None = None,
    budget_seconds: float | None = None,
    partial: bool = False,
) -> ScrapeSummary:
    """Orchestrazione di una run completa: connettori → dedup → delta → Wikidata → JSON.

    Politica errori: nessun connettore singolo può far fallire la run. Chi fallisce
    viene ritentato una volta dopo RETRY_DELAY; se fallisce ancora si usa la
    cache dell'ultima run buona e l'errore finisce in errors.json.

    `connectors` è il punto di innesto dei test (default: le sale del registro);
    `main()` passa la lista già filtrata per regione e catena.

    `budget_seconds` è un tetto operativo per run di sviluppo o di emergenza:
    allo scadere nessuna altra sala viene avviata, i JSON finali NON vengono
    scritti (una run parziale non deve sovrascrivere il palinsesto buono) e lo
    stato parziale resta in RUN_DIR per la ripresa. Il riepilogo ha
    `budget_exhausted=True`, che `run_exit_code` traduce in exit 0: il budget è
    una scelta operativa, non un errore. Il job di produzione usa `--once`
    senza budget.

    `partial=True` è una run filtrata (regione o catena): i quattro JSON
    finiscono in RUN_DIR/partial/ (cartella svuotata a ogni run), senza snapshot
    né errors.json, e lo stato resta `complete=False, reason="partial"` così una
    run completa dello stesso giorno può riprendere i checkpoint delle sale già
    fatte. Il riepilogo ha `partial=True`, che `run_exit_code` traduce in exit 1:
    il job di produzione non deve seedare dati parziali.

    Ritorna il riepilogo (film attivi, fonti fresche) che `run_exit_code` traduce
    nel codice di uscita del processo. Una run con cache/delta ma nessuna fonte
    fresca non è una run: il DB verrebbe marcato con un `generated_at` nuovo sopra
    dati vecchi.
    """
    today = today_local().isoformat()
    week_dates = get_week_dates()
    logger.info("=== Cinema Scraper started (%s) ===", today)
    logger.info("Week dates: %s", week_dates)

    if connectors is None:
        connectors = connectors_for()

    selected_slugs = [connector.cinema_slug for connector in connectors]
    deadline = None if budget_seconds is None else time.monotonic() + budget_seconds

    completed, resumed, started_at = prepare_run(today, selected_slugs, run_dir=RUN_DIR)
    completed_set = set(completed)

    def save_state(*, complete: bool = False, reason: str | None = None) -> None:
        """Aggiorna lo stato dopo ogni sala: la ripresa sa sempre dove eravamo."""
        write_state(
            today=today,
            complete=complete,
            reason=reason,
            started_at=started_at,
            completed=[slug for slug in selected_slugs if slug in completed_set],
            pending=[slug for slug in selected_slugs if slug not in completed_set],
            run_dir=RUN_DIR,
        )

    def finish_budget() -> ScrapeSummary:
        """Uscita pulita per budget: stato parziale, nessun JSON finale, exit 0."""
        logger.warning(
            "Budget di %s secondi esaurito: fermo la run, i JSON finali non vengono scritti",
            budget_seconds,
        )
        save_state(reason="budget")
        _close_browser()
        return ScrapeSummary(active_films=0, fresh_sources=0, budget_exhausted=True)

    all_films: list[Film] = []
    all_errors: list[CinemaError] = []
    failed_connectors: list = []
    cache_fallbacks: dict[str, list[Film]] = {}
    first_attempt_errors: dict[str, CinemaError] = {}
    # Fonti che hanno davvero prodotto film in questa run (cache esclusa): è il
    # segnale che distingue una run fresca da una che vive solo di delta/cache.
    # Un checkpoint di oggi con fresh=True conta: è il risultato di questa run.
    fresh_sources = 0

    def record(
        connector,
        films: list[Film],
        *,
        errors: list[CinemaError],
        checkpoint_errors: list[CinemaError] | None = None,
        fresh: bool,
        failed: bool,
    ) -> None:
        """Registra l'esito definitivo della sala: film, errori, checkpoint, stato."""
        nonlocal fresh_sources
        if fresh:
            # Solo un risultato fresco aggiorna la cache: un fallback è già la
            # cache di ieri e riscriverla non aggiunge nulla.
            fresh_sources += 1
            _save_cache(connector.cinema_slug, films)
        all_films.extend(films)
        all_errors.extend(errors)
        completed_set.add(connector.cinema_slug)
        write_checkpoint(
            connector,
            today,
            films,
            errors if checkpoint_errors is None else checkpoint_errors,
            fresh=fresh,
            failed=failed,
            run_dir=RUN_DIR,
        )
        save_state()

    for connector in connectors:
        slug = connector.cinema_slug
        if slug in resumed:
            checkpoint = resumed[slug]
            logger.info("Salto %s: già completata nel checkpoint di oggi", connector.cinema_name)
            all_films.extend(checkpoint.films)
            all_errors.extend(checkpoint.errors)
            if checkpoint.fresh:
                fresh_sources += 1
            continue
        if _deadline_reached(deadline):
            return finish_budget()

        logger.info("Scraping %s ...", connector.cinema_name)
        try:
            result: ScrapeResult = connector.scrape(today, dates=week_dates)
            logger.info(
                "  %s: %d films, %d errors",
                connector.cinema_name,
                len(result.films),
                len(result.errors),
            )
            record(connector, result.films, errors=result.errors, fresh=bool(result.films), failed=False)
        except Exception as exc:
            logger.error("  %s: SCRAPE FAILED - %s", connector.cinema_name, exc, exc_info=True)
            failed_connectors.append(connector)
            # Store cache for later — only use it if retry also fails
            cached = _load_cache(connector.cinema_slug)
            if cached:
                cache_fallbacks[connector.cinema_slug] = cached

            error = CinemaError(
                cinema=connector.cinema_name,
                timestamp=datetime.now().isoformat(),
                exception=type(exc).__name__,
                phase="scrape",
                detail=str(exc),
            )
            all_errors.append(error)
            first_attempt_errors[slug] = error

    if failed_connectors:
        if deadline is None:
            retry_delay = RETRY_DELAY
        else:
            # Con un budget, l'attesa non può sforare il tetto della run:
            # si aspetta al massimo il residuo, zero se è già scaduto.
            retry_delay = min(RETRY_DELAY, max(0.0, deadline - time.monotonic()))
        if retry_delay <= 0:
            return finish_budget()

        logger.info("Retrying %d failed cinemas in %.1f seconds ...", len(failed_connectors), retry_delay)
        time.sleep(retry_delay)
        for connector in failed_connectors:
            if _deadline_reached(deadline):
                return finish_budget()

            logger.info("Retrying %s ...", connector.cinema_name)
            try:
                result = connector.scrape(today, dates=week_dates)
                logger.info(
                    "  %s (retry): %d films, %d errors",
                    connector.cinema_name,
                    len(result.films),
                    len(result.errors),
                )
                record(
                    connector,
                    result.films,
                    errors=result.errors,
                    checkpoint_errors=[first_attempt_errors[connector.cinema_slug], *result.errors],
                    fresh=bool(result.films),
                    failed=False,
                )
            except Exception as exc:
                logger.error("  %s (retry): STILL FAILED - %s", connector.cinema_name, exc)
                # Both attempts failed — fall back to stale cache
                cached = cache_fallbacks.get(connector.cinema_slug) or []
                if cached:
                    logger.info("  %s: using %d cached films as fallback", connector.cinema_name, len(cached))
                record(
                    connector,
                    cached,
                    errors=[],
                    checkpoint_errors=[first_attempt_errors[connector.cinema_slug]],
                    fresh=False,
                    failed=True,
                )

    logger.info("Deduplicating %d films ...", len(all_films))
    all_films = _deduplicate_films(all_films)

    logger.info("Enriching %d films with Wikidata ...", len(all_films))
    for film in all_films:
        try:
            enrich_film(film)
        except Exception as exc:
            logger.warning("Wikidata enrichment failed for '%s': %s", film.title, exc)

    # Seconda fusione: dopo Wikidata, perché prima l'identità non esisteva ancora.
    all_films = _merge_films_by_wikidata_id(all_films)

    logger.info("Merging with previous data ...")
    previous_data = load_previous_movies()
    merged_films = merge_films(all_films, previous_data, today)

    for film in merged_films:
        if not film.poster and film.source_poster:
            film.poster = film.source_poster

    output = output_to_json(merged_films, all_errors, CITY)
    active_films = [f for f in merged_films if f.status == "in_programmazione"]

    if partial:
        # Run filtrata: i JSON restano separati dai finali e niente snapshot/errors.
        _write_partial_outputs(output, active_films, week_dates)
        # Non è una run completa: una run intera dello stesso giorno può
        # riprendere i checkpoint delle sale già fatte.
        save_state(reason="partial")
    else:
        # movies.json — stato interno: include history per il delta
        _write_atomic(MOVIES_JSON, output)

        # DB-ready: tabella films (id, title, poster, genres, director, duration, first_seen, last_seen)
        _write_atomic(FILMS_JSON, films_to_json(active_films))

        # DB-ready: tabella showings (film_id FK, cinema_slug FK, date, times, screen, language)
        _write_atomic(SHOWINGS_JSON, showings_to_json(active_films, week_dates[0], week_dates[-1]))

        # cinemas.json — tabella cinemas (slug, name, lat, lon, website)
        _write_atomic(CINEMAS_JSON, cinemas_to_json(CINEMA_LOCATIONS))

        save_snapshot(today)
        write_errors(all_errors, today)
        # Solo ora la run è completa: una nuova invocazione dello stesso giorno non
        # deve riprendere i checkpoint, ma rifare tutto da capo come sempre.
        save_state(complete=True)
    _close_browser()

    active = len(active_films)
    removed = sum(1 for f in merged_films if f.status == "rimosso")
    logger.info(
        "=== Scraper %s: %d active, %d removed, %d errors, %d fresh sources ===",
        "partial" if partial else "complete",
        active,
        removed,
        len(all_errors),
        fresh_sources,
    )
    if fresh_sources == 0:
        logger.warning("Nessuna fonte ha prodotto film freschi: la run non è utilizzabile e il seed non partirà")
    return ScrapeSummary(active_films=active, fresh_sources=fresh_sources, partial=partial)


def run_exit_code(summary: ScrapeSummary) -> int:
    """Codice di uscita: 1 se la run è inutilizzabile, 0 altrimenti.

    Inutilizzabile significa **zero film attivi** (palinsesto vuoto) oppure **zero
    fonti fresche** (tutti i connettori a vuoto): nel secondo caso cache e delta
    possono riempire `merged_films`, ma il seed marcherebbe con un `generated_at`
    nuovo un palinsesto che non è stato raccolto oggi. In entrambi i casi il seed
    non deve partire. Gli errori di una singola fonte restano non fatali: lì le
    altre sale e la sentinella sui conteggi per sala tengono la run in piedi.

    La run fermata dal budget è un caso a parte: è un'interruzione voluta, non
    un fallimento, e deve uscire 0 (i JSON finali non sono stati toccati); il
    budget ha la precedenza anche su una run filtrata. Una run filtrata
    (`partial`) esce 1, anche se produce film: non è una run completa e il job
    di produzione non deve seedare i JSON parziali.
    """
    if summary.budget_exhausted:
        return 0
    if summary.partial:
        return 1
    if summary.active_films == 0 or summary.fresh_sources == 0:
        return 1
    return 0


# Metadati che un film fuso adotta dagli altri membri del gruppo quando gli mancano.
# `description` è esclusa: non è "il primo valore utile" ma la più completa (vedi
# `pick_fuller_description`), altrimenti una sinossi intera si perderebbe dietro
# alla meta description tronca del primo membro.
_MERGE_FILL_FIELDS = (
    "poster",
    "source_poster",
    "genres",
    "director",
    "duration",
    "original_title",
    "year",
)


def _choose_master_title(titles: list[str]) -> str:
    """Titolo del film fuso: la prima forma non "urlata", altrimenti la prima.

    La scelta non dipende dall'ordine dei connettori (che cambia quando si
    aggiunge una sala): «Amori e incantesimi 2» è più presentabile di
    «AMORI & INCANTESIMI 2» nella scheda dell'app. Le varianti di un alias noto
    contano come il loro titolo canonico (la forma che si vuole mostrare).
    """
    candidates = [canonical_title(t) for t in titles if t]
    for title in candidates:
        if not title.isupper():
            return title
    return candidates[0] if candidates else ""


def _with_member_form(film: Film) -> list[Showing]:
    """Restituisce gli showing del film con la forma della sua sala in `display_title`.

    Non sovrascrive una forma già valorizzata: il connettore UCI ci mette il
    titolo grezzo «C.A.» e la fusione deve conservarlo. È "fallback" per i film
    singoli: uno showing senza forma propria adotta il titolo del film, che a
    serializzazione coincide col canonico e quindi non viene emesso.
    """
    return [replace(s, display_title=s.display_title or film.title) for s in film.present_in]


def _fuse_group(group: list[Film]) -> Film:
    """Fonde un gruppo di Film già riconosciuti come lo stesso film.

    Il primo fa da base, gli altri cedono `present_in`, `history` e i metadati
    che gli mancano. Ogni showing porta in `display_title` la forma della sua
    sala (stampata PRIMA della fusione, perché il titolo del gruppo cambia con
    `_choose_master_title`). Restituisce un Film NUOVO: l'input non viene modificato.
    """
    master = group[0]
    filled = {
        field: next(
            (getattr(f, field) for f in group if getattr(f, field)),
            getattr(master, field),
        )
        for field in _MERGE_FILL_FIELDS
    }
    # La descrizione del fuso è la più completa del gruppo, non la prima: una
    # meta description tronca non deve battere la sinossi intera di un'altra fonte.
    description: str | None = None
    for member in group:
        description = pick_fuller_description(description, member.description)
    return replace(
        master,
        title=_choose_master_title([f.title for f in group]),
        present_in=[s for f in group for s in _with_member_form(f)],
        history=[h for f in group for h in f.history],
        description=description,
        **filled,
    )


def _merge_films_by_wikidata_id(films: list[Film]) -> list[Film]:
    """Fonde i film che Wikidata ha identificato come la stessa entità.

    Gira DOPO l'arricchimento (prima `wikidata_id` non esiste ancora): due
    varianti di titolo dello stesso film non vengono più sfiorate dal
    fuzzy_match, ma qui sono la stessa identità e si uniscono — e si toglie
    alla radice il rischio di `IntegrityError` su `UNIQUE(wikidata_id)` al seed.
    Nessuna sorpresa: si usa SOLO l'uguaglianza di `wikidata_id`, mai fuzzy_match.
    I film senza `wikidata_id` restano separati. Idempotente: l'input non viene
    modificato, si restituisce una lista nuova.
    """
    groups: dict[str, list[Film]] = {}
    for film in films:
        if film.wikidata_id:
            groups.setdefault(film.wikidata_id, []).append(film)

    result: list[Film] = []
    fused: set[str] = set()
    for film in films:
        wid = film.wikidata_id
        if not wid or len(groups[wid]) == 1:
            result.append(film)
            continue
        if wid in fused:
            continue
        fused.add(wid)
        group = groups[wid]
        for other in group[1:]:
            logger.info("Fusi per wikidata_id %s: %s + %s", wid, group[0].title, other.title)
        result.append(_fuse_group(group))

    return result


def _deduplicate_films(films: list[Film]) -> list[Film]:
    """Fonde in un unico Film le copie dello stesso titolo arrivate da cinema diversi.

    «Sono lo stesso film?» ha un solo giudice, `match_cross_source`
    (`title_aliases.py`), sui titoli GREZZI dei Film: alias noto (uguaglianza
    curata), contenimento sulle forme grezze o fuzzy sulle forme canoniche —
    in OR. Mai l'alias *al posto* del confronto grezzo: la canonizzazione
    sostituirebbe la forma lunga («CARS - MOTORI RUGGENTI - 20MO ANNIVERSARIO»)
    e perderebbe l'unica forma breve che la contiene («Cars - Motori Ruggenti»).

    Il raggruppamento è la chiusura transitiva del match: se A~B e B~C, anche
    A e C sono lo stesso film e finiscono in UNA scheda. Confrontare ogni film
    solo col primo risultato già presente dava 1 o 2 schede a seconda
    dell'ordine in cui arrivano i connettori. Gruppi e membri restano nell'ordine
    di arrivo (il primo del gruppo fa da base a `_fuse_group`, che sceglie anche
    il titolo). O(n²) ma n è dell'ordine delle decine: irrilevante.
    """
    parent = list(range(len(films)))

    def root(i: int) -> int:
        while parent[i] != i:
            i = parent[i]
        return i

    # Union-find: ogni match unisce le componenti, la radice resta il film più
    # vecchio (indice minore) così l'ordine di output non dipende dai match.
    for i in range(len(films)):
        for j in range(i + 1, len(films)):
            if match_cross_source(films[i].title_normalized, films[j].title_normalized):
                ri, rj = root(i), root(j)
                if ri != rj:
                    parent[max(ri, rj)] = min(ri, rj)

    groups: dict[int, list[Film]] = {}
    for i, film in enumerate(films):
        groups.setdefault(root(i), []).append(film)

    return [
        _fuse_group(group) if len(group) > 1 else replace(group[0], present_in=_with_member_form(group[0]))
        for group in groups.values()
    ]


def schedule() -> None:
    """SOLO DEV: loop APScheduler ogni SCHEDULE_INTERVAL_HOURS ore.

    In produzione lo scheduling è di systemd (timer + service --once, decisione
    L3): questo flag serve solo per lasciare girare lo scraper su una macchina
    di sviluppo. Import lazy: apscheduler è una dipendenza [dev].
    """
    from apscheduler.schedulers.blocking import BlockingScheduler

    scheduler = BlockingScheduler()
    scheduler.add_job(
        run_scraper,
        "interval",
        hours=SCHEDULE_INTERVAL_HOURS,
        id="daily_scrape",
        next_run_time=datetime.now(),
    )
    logger.info("Scheduler started: runs every %d hours", SCHEDULE_INTERVAL_HOURS)
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped")


def main(argv: list[str] | None = None) -> int:
    """Entry point CLI: una run sola, lo scheduler di sviluppo o l'elenco delle sale.

    Ritorna il codice di uscita della run: `__main__` lo passa a `sys.exit`,
    così il job di produzione vede il fallimento invece di un exit 0 sempre verde.
    `--list` elenca le sale selezionate senza fare rete (i costruttori dei
    connettori sono leggeri) e ritorna 0.

    Una selezione vuota (filtri che non trovano sale) esce 1 prima di avviare la
    run: nessun file di output o di stato viene creato. Una run filtrata per
    regione o catena è `partial`: i JSON vanno in RUN_DIR/partial e l'exit è 1.
    """
    parser = argparse.ArgumentParser(description="CinePosto Scraper — Perugia cinema scraper")
    parser.add_argument("--once", action="store_true", help="Run once and exit (no scheduling)")
    # NB: in produzione preferire systemd timer + --once. --schedule resta per uso dev locale.
    parser.add_argument("--schedule", action="store_true", help="Run with APScheduler (every 24h, dev only)")
    parser.add_argument(
        "--list",
        action="store_true",
        help="Elenca le sale coperte selezionate (slug e nome) senza avviare la run",
    )
    parser.add_argument("--only-region", metavar="REGIONE", help="Limita la run alle sale della regione")
    parser.add_argument("--only-chain", metavar="CATENA", help="Limita la run alle sale della catena (contenimento)")
    parser.add_argument(
        "--budget-seconds",
        type=float,
        metavar="N",
        help="Tetto di tempo della run in secondi; allo scadere la run si ferma senza scrivere i JSON finali",
    )
    args = parser.parse_args(argv)

    if args.budget_seconds is not None and args.budget_seconds <= 0:
        parser.error("--budget-seconds deve essere un numero positivo")

    if args.list:
        for connector in connectors_for(region=args.only_region, chain=args.only_chain):
            print(f"{connector.cinema_slug}  {connector.cinema_name}")
        return 0

    if args.once or not args.schedule:
        connectors = connectors_for(region=args.only_region, chain=args.only_chain)
        if not connectors:
            logger.error("Nessuna sala selezionata dai filtri: run non avviata")
            return 1
        partial = bool(args.only_region or args.only_chain)
        return run_exit_code(run_scraper(connectors, budget_seconds=args.budget_seconds, partial=partial))
    schedule()
    return 0


if __name__ == "__main__":
    setup_logging()
    sys.exit(main())

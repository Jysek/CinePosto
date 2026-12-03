"""Entry point: orchestrates scraper run, deduplication, Wikidata enrichment, and JSON output."""

from __future__ import annotations

import argparse
from dataclasses import replace
from datetime import datetime
import json
import logging
import os
import sys
import time
from typing import NamedTuple

from scraper.config import (
    CACHE_DIR,
    CINEGATTI_MELIES_URL,
    CINEGATTI_SANTANGELO_URL,
    CINEMA_LOCATIONS,
    CINEMAP_CORCIANO_URL,
    CINEMAP_TERNI_URL,
    CINEMAS_JSON,
    CITY,
    CLARICI_POLITEAMA_NAME,
    CLARICI_POLITEAMA_SLUG,
    CLARICI_SUPERCINEMA_NAME,
    CLARICI_SUPERCINEMA_SLUG,
    FILMS_JSON,
    LOG_FORMAT,
    LOG_LEVEL,
    MELIES_NAME,
    MELIES_SLUG,
    MOVIES_JSON,
    SANTANGELO_NAME,
    SANTANGELO_SLUG,
    SCHEDULE_INTERVAL_HOURS,
    SCRAPER_LOG,
    SHOWINGS_JSON,
    THE_SPACE_CINEMA_ID,
    THE_SPACE_CINEMA_NAME,
    THE_SPACE_CINEMA_SLUG,
    THE_SPACE_CINEMA_URL,
    THE_SPACE_TERNI_ID,
    THE_SPACE_TERNI_NAME,
    THE_SPACE_TERNI_SLUG,
    THE_SPACE_TERNI_URL,
    get_week_dates,
    today_local,
)
from scraper.config import (
    SCRAPER_RETRY_DELAY as RETRY_DELAY,
)
from scraper.connectors.cinegatti import CineGattiConnector
from scraper.connectors.cinema_astra_gubbio import CinemaAstraGubbioConnector
from scraper.connectors.cinema_astra_san_giustino import CinemaAstraSanGiustinoConnector
from scraper.connectors.cinema_caporali import NuovoCinemaCaporaliConnector
from scraper.connectors.cinema_don_bosco import CinemaDonBoscoConnector
from scraper.connectors.cinema_ed_lewis import CinemaEdLewisConnector
from scraper.connectors.cinema_esperia import CinemaEsperiaConnector
from scraper.connectors.cinema_metropolis import CinemaMetropolisConnector
from scraper.connectors.cinema_monicelli import CinemaMonicelliConnector
from scraper.connectors.cinema_multisala_corso import MultisalaCorsoConnector
from scraper.connectors.cinema_nido_dell_aquila import CinemaNidoDellAquilaConnector
from scraper.connectors.cinema_nuovo_carpine import NuovoCinemaCarpineConnector
from scraper.connectors.cinema_politeama_lucioli import PoliteamaLucioliConnector
from scraper.connectors.cinema_ridotto_assisi import CinemaRidottoAssisiConnector
from scraper.connectors.cinema_sala_frau import CinemaSalaFrauConnector
from scraper.connectors.cinema_sala_pegasus import CinemaSalaPegasusConnector
from scraper.connectors.cinema_teatro_concordia import CinemaTeatroConcordiaConnector
from scraper.connectors.cinema_zenith import CinemaZenithConnector
from scraper.connectors.clarici import ClariciConnector
from scraper.connectors.nuovo_cinema_castello import NuovoCinemaCastelloConnector
from scraper.connectors.postmodernissimo import PostModernissimoConnector
from scraper.connectors.thespace import TheSpaceConnector
from scraper.connectors.uci import UCIConnector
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
from scraper.title_aliases import canonical_title, match_cross_source

logger = logging.getLogger("cinema_scraper")


def _write_atomic(path, data: dict) -> None:
    """Write *data* as JSON to *path* using an atomic tmp-then-replace pattern."""
    tmp_path = str(path) + ".tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, str(path))
        logger.info("Wrote %s", path)
    except Exception as exc:
        logger.error("Failed to write %s: %s", path, exc, exc_info=True)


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
        films = []
        for d in data:
            showings_data = d.get("present_in", [])
            showings = [
                Showing(
                    cinema=s.get("cinema", ""),
                    cinema_slug=s.get("cinema_slug", ""),
                    date=s.get("date", ""),
                    times=s.get("times", []),
                    screen=s.get("screen"),
                    source_url=s.get("source_url"),
                    language=s.get("language"),
                    session_attributes=s.get("session_attributes", []),
                    display_title=s.get("display_title"),
                )
                for s in showings_data
            ]
            films.append(
                Film(
                    title=d.get("title", ""),
                    title_normalized=d.get("title_normalized", ""),
                    present_in=showings,
                    poster=d.get("poster"),
                    description=d.get("description"),
                    genres=d.get("genres", []),
                    status=d.get("status", "in_programmazione"),
                    director=d.get("director"),
                    duration=d.get("duration"),
                    source_poster=d.get("source_poster") or d.get("poster"),
                    original_title=d.get("original_title") or d.get("originalTitle"),
                    year=d.get("year"),
                    wikidata_id=d.get("wikidata_id"),
                )
            )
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


def run_scraper() -> ScrapeSummary:
    """Orchestrazione di una run completa: connettori → dedup → delta → Wikidata → JSON.

    Politica errori: nessun connettore singolo può far fallire la run. Chi fallisce
    viene ritentato una volta dopo RETRY_DELAY; se fallisce ancora si usa la
    cache dell'ultima run buona e l'errore finisce in errors.json.

    Ritorna il riepilogo (film attivi, fonti fresche) che `run_exit_code` traduce
    nel codice di uscita del processo. Una run con cache/delta ma nessuna fonte
    fresca non è una run: il DB verrebbe marcato con un `generated_at` nuovo sopra
    dati vecchi.
    """
    today = today_local().isoformat()
    week_dates = get_week_dates()
    logger.info("=== Cinema Scraper started (%s) ===", today)
    logger.info("Week dates: %s", week_dates)

    connectors = [
        PostModernissimoConnector(),
        TheSpaceConnector(
            THE_SPACE_CINEMA_ID,
            THE_SPACE_CINEMA_NAME,
            THE_SPACE_CINEMA_SLUG,
            THE_SPACE_CINEMA_URL,
            CINEMAP_CORCIANO_URL,
        ),
        TheSpaceConnector(
            THE_SPACE_TERNI_ID,
            THE_SPACE_TERNI_NAME,
            THE_SPACE_TERNI_SLUG,
            THE_SPACE_TERNI_URL,
            CINEMAP_TERNI_URL,
        ),
        UCIConnector(),
        CinemaZenithConnector(),
        NuovoCinemaCastelloConnector(),
        CinemaTeatroConcordiaConnector(),
        CinemaMetropolisConnector(),
        # --- ricognizione del 2026-11-30: sale con schema.org ---
        CinemaEsperiaConnector(),
        CinemaNidoDellAquilaConnector(),
        CineGattiConnector(MELIES_NAME, MELIES_SLUG, CINEGATTI_MELIES_URL),
        CineGattiConnector(SANTANGELO_NAME, SANTANGELO_SLUG, CINEGATTI_SANTANGELO_URL),
        NuovoCinemaCarpineConnector(),
        NuovoCinemaCaporaliConnector(),
        # --- Clarici: un solo backend, due sale distinte ---
        ClariciConnector("Politeama", CLARICI_POLITEAMA_NAME, CLARICI_POLITEAMA_SLUG, label="CLARICI POLITEAMA"),
        ClariciConnector(
            "Supercinema", CLARICI_SUPERCINEMA_NAME, CLARICI_SUPERCINEMA_SLUG, label="CLARICI SUPERCINEMA"
        ),
        # --- HTML dedicato ---
        CinemaAstraGubbioConnector(),
        CinemaSalaFrauConnector(),
        CinemaMonicelliConnector(),
        MultisalaCorsoConnector(),
        CinemaAstraSanGiustinoConnector(),
        CinemaEdLewisConnector(),
        # --- siti ufficiali con HTML dedicato, rivalutati il 2026-12-01 ---
        CinemaSalaPegasusConnector(),
        PoliteamaLucioliConnector(),
        # --- ricognizione del 2026-12-01: sala con JSON-LD schema.org ---
        CinemaRidottoAssisiConnector(),
        # --- fonte indiretta CineMap dichiarata (Don Bosco) ---
        CinemaDonBoscoConnector(),
    ]

    all_films: list[Film] = []
    all_errors = []
    failed_connectors: list = []
    cache_fallbacks: dict[str, list[Film]] = {}
    # Fonti che hanno davvero prodotto film in questa run (cache esclusa): è il
    # segnale che distingue una run fresca da una che vive solo di delta/cache.
    fresh_sources = 0

    for connector in connectors:
        logger.info("Scraping %s ...", connector.cinema_name)
        try:
            result: ScrapeResult = connector.scrape(today, dates=week_dates)
            logger.info(
                "  %s: %d films, %d errors",
                connector.cinema_name,
                len(result.films),
                len(result.errors),
            )
            if result.films:
                fresh_sources += 1
                _save_cache(connector.cinema_slug, result.films)
            all_films.extend(result.films)
            all_errors.extend(result.errors)
        except Exception as exc:
            logger.error("  %s: SCRAPE FAILED - %s", connector.cinema_name, exc, exc_info=True)
            failed_connectors.append(connector)
            # Store cache for later — only use it if retry also fails
            cached = _load_cache(connector.cinema_slug)
            if cached:
                cache_fallbacks[connector.cinema_slug] = cached

            all_errors.append(
                CinemaError(
                    cinema=connector.cinema_name,
                    timestamp=datetime.now().isoformat(),
                    exception=type(exc).__name__,
                    phase="scrape",
                    detail=str(exc),
                )
            )

    if failed_connectors:
        logger.info("Retrying %d failed cinemas in %d seconds ...", len(failed_connectors), RETRY_DELAY)
        time.sleep(RETRY_DELAY)
        for connector in failed_connectors:
            logger.info("Retrying %s ...", connector.cinema_name)
            try:
                result: ScrapeResult = connector.scrape(today, dates=week_dates)
                logger.info(
                    "  %s (retry): %d films, %d errors",
                    connector.cinema_name,
                    len(result.films),
                    len(result.errors),
                )
                if result.films:
                    fresh_sources += 1
                    _save_cache(connector.cinema_slug, result.films)
                    all_films.extend(result.films)
                all_errors.extend(result.errors)
            except Exception as exc:
                logger.error("  %s (retry): STILL FAILED - %s", connector.cinema_name, exc)
                # Both attempts failed — fall back to stale cache
                cached = cache_fallbacks.get(connector.cinema_slug)
                if cached:
                    logger.info("  %s: using %d cached films as fallback", connector.cinema_name, len(cached))
                    all_films.extend(cached)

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

    # movies.json — stato interno: include history per il delta
    _write_atomic(MOVIES_JSON, output)

    # DB-ready: tabella films (id, title, poster, genres, director, duration, first_seen, last_seen)
    active_films = [f for f in merged_films if f.status == "in_programmazione"]
    _write_atomic(FILMS_JSON, films_to_json(active_films))

    # DB-ready: tabella showings (film_id FK, cinema_slug FK, date, times, screen, language)
    _write_atomic(SHOWINGS_JSON, showings_to_json(active_films, week_dates[0], week_dates[-1]))

    # cinemas.json — tabella cinemas (slug, name, lat, lon, website)
    _write_atomic(CINEMAS_JSON, cinemas_to_json(CINEMA_LOCATIONS))

    save_snapshot(today)
    write_errors(all_errors, today)

    try:
        from scraper.browser import close_browser

        close_browser()
    except Exception as exc:
        # Mai silenzio su un errore: la pulizia del browser puo' fallire (processo
        # gia' chiuso, browser mai avviato) e allora si logga e basta.
        logger.warning("Browser cleanup failed: %s", exc)

    active = len(active_films)
    removed = sum(1 for f in merged_films if f.status == "rimosso")
    logger.info(
        "=== Scraper complete: %d active, %d removed, %d errors, %d fresh sources ===",
        active,
        removed,
        len(all_errors),
        fresh_sources,
    )
    if fresh_sources == 0:
        logger.warning("Nessuna fonte ha prodotto film freschi: la run non è utilizzabile e il seed non partirà")
    return ScrapeSummary(active_films=active, fresh_sources=fresh_sources)


def run_exit_code(summary: ScrapeSummary) -> int:
    """Codice di uscita: 1 se la run è inutilizzabile, 0 altrimenti.

    Inutilizzabile significa **zero film attivi** (palinsesto vuoto) oppure **zero
    fonti fresche** (tutti i connettori a vuoto): nel secondo caso cache e delta
    possono riempire `merged_films`, ma il seed marcherebbe con un `generated_at`
    nuovo un palinsesto che non è stato raccolto oggi. In entrambi i casi il seed
    non deve partire. Gli errori di una singola fonte restano non fatali: lì le
    altre sale e la sentinella sui conteggi per sala tengono la run in piedi.
    """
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
    """Entry point CLI: una run sola o lo scheduler di sviluppo.

    Ritorna il codice di uscita della run: `__main__` lo passa a `sys.exit`,
    così il job di produzione vede il fallimento invece di un exit 0 sempre verde.
    """
    parser = argparse.ArgumentParser(description="CinePosto Scraper — Perugia cinema scraper")
    parser.add_argument("--once", action="store_true", help="Run once and exit (no scheduling)")
    # NB: in produzione preferire systemd timer + --once. --schedule resta per uso dev locale.
    parser.add_argument("--schedule", action="store_true", help="Run with APScheduler (every 24h, dev only)")
    args = parser.parse_args(argv)

    if args.once or not args.schedule:
        return run_exit_code(run_scraper())
    schedule()
    return 0


if __name__ == "__main__":
    setup_logging()
    sys.exit(main())

"""Canarino live delle fonti: struttura della pagina e silenzio della sala.

Secondo livello del canarino deciso dal brief (decisione 3). Il primo livello e'
offline (`source_canary.py`) e in CI riesegue i parser sulle fixture; questo modulo
fa una GET per ogni URL unico delle 30 sale, controlla che il marcatore
strutturale sia nel corpo della pagina e legge la history per contare i giorni
dall'ultimo spettacolo.

Distinzione importante: un sito che non risponde non e' una struttura rotta. Se
la GET fallisce (eccezione di rete, timeout, 4xx/5xx, 403 Cloudflare) la fonte e'
«non valutabile», non «rotta»; solo un 2xx senza marcatore prova che il markup e'
cambiato. Allo stesso modo una history piu' corta della soglia non e' un guasto:
il silenzio non e' giudicabile.

Esito ed exit code:
- «struttura rotta» -> exit 1;
- «mute da N giorni» con cadenza `settimanale` oltre `SOURCE_SILENCE_DAYS` -> exit 1;
- «sano», «mute da N giorni» di una sala `occasionale`, «non valutabile» -> exit 0.

Uso (dalla radice di `scraper/` o dal container):
    python -m scraper.canary
    python -m scraper.canary --history-dir output/history

L'output e' ASCII: la console di Windows (CP850) non decodifica l'UTF-8.
Nessuna scrittura: il modulo legge solo pagine e snapshot.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date
from pathlib import Path
import sys

import requests

from scraper.config import (
    HISTORY_DIR,
    PROJECT_USER_AGENT,
    SOURCE_SILENCE_DAYS,
    today_local,
)
from scraper.http import retry_request
from scraper.source_canary import CANARY_SOURCES, SourceCanary, silence_days

STRUCTURE_SANA = "sana"
STRUCTURE_ROTTA = "rotta"
STRUCTURE_NON_VALUTABILE = "non-valutabile"


@dataclass(frozen=True)
class _FetchResult:
    """Esito di una GET: corpo, status e motivo dell'eventuale fallimento."""

    text: str | None
    status: int | None
    error: str | None


@dataclass(frozen=True)
class SourceResult:
    """Esito del canarino per una singola sala."""

    source: SourceCanary
    structure: str
    structure_detail: str
    silence: int | None
    silence_detail: str
    verdict: str
    fails: bool


def resolve_url(source: SourceCanary, today: date) -> str:
    """URL della fonte, con la data odierna al posto del template UCI."""
    if "{date}" in source.url:
        return source.url.format(date=today.isoformat())
    return source.url


def _group_by_url(today: date) -> dict[str, list[SourceCanary]]:
    """Raggruppa le sale per URL risolto, conservando l'ordine di `CANARY_SOURCES`.

    Due sale possono condividere la stessa pagina (Clarici Politeama/Supercinema):
    una sola GET per URL, il marcatore viene poi valutato per ciascuna.
    """
    grouped: dict[str, list[SourceCanary]] = {}
    for source in CANARY_SOURCES:
        grouped.setdefault(resolve_url(source, today), []).append(source)
    return grouped


def _error_reason(exc: requests.RequestException) -> str:
    """Motivo leggibile del fallimento: status HTTP se c'e', altrimenti il tipo."""
    response = getattr(exc, "response", None)
    status = getattr(response, "status_code", None)
    if status is not None:
        return f"HTTP {status}"
    return type(exc).__name__


def _fetch_all(urls: list[str], session: requests.Session) -> dict[str, _FetchResult]:
    """Una GET per URL unico; un fallimento non interrompe le altre fonti."""
    fetched: dict[str, _FetchResult] = {}
    for url in urls:
        try:
            response = retry_request("get", url, session, label="canary")
            fetched[url] = _FetchResult(
                text=response.text,
                status=response.status_code,
                error=None,
            )
        except requests.RequestException as exc:
            fetched[url] = _FetchResult(
                text=None,
                status=getattr(getattr(exc, "response", None), "status_code", None),
                error=_error_reason(exc),
            )
    return fetched


def _evaluate_structure(source: SourceCanary, fetch: _FetchResult) -> tuple[str, str]:
    """Classifica la struttura: sana, rotta oppure non valutabile con il motivo."""
    if fetch.error is not None:
        return STRUCTURE_NON_VALUTABILE, fetch.error
    status = fetch.status if fetch.status is not None else "?"
    if fetch.text is not None and source.marker in fetch.text:
        return STRUCTURE_SANA, f"marcatore trovato (HTTP {status})"
    return STRUCTURE_ROTTA, f"marcatore assente (HTTP {status})"


def _silence_detail(silence: int | None) -> str:
    """Descrizione del silenzio in giorni, senza inventare un ultimo spettacolo."""
    if silence is None:
        return f"history piu' corta di {SOURCE_SILENCE_DAYS} giorni"
    if silence == 0:
        return "spettacolo oggi"
    return f"silenzio {silence} giorni"


def _verdict(source: SourceCanary, structure: str, silence: int | None) -> tuple[str, bool]:
    """Esito complessivo e se la fonte deve far fallire il canarino.

    La struttura rotta ha sempre la precedenza. Il silenzio oltre soglia e' un
    guasto solo per le sale `settimanale`: le `occasionale` sono coperte dalla
    struttura ma non producono falsi allarmi.
    """
    if structure == STRUCTURE_ROTTA:
        return "struttura rotta", True
    if silence is not None and silence > SOURCE_SILENCE_DAYS:
        return f"mute da {silence} giorni", source.cadence == "settimanale"
    if structure == STRUCTURE_NON_VALUTABILE:
        return "non valutabile", False
    if silence is None:
        return "non valutabile", False
    return "sano", False


def run_canary(today: date, history_dir: Path = HISTORY_DIR) -> list[SourceResult]:
    """Esegue il canarino e restituisce un esito per ciascuna delle 30 sale."""
    grouped = _group_by_url(today)
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": PROJECT_USER_AGENT,
            "Accept-Language": "it-IT,it;q=0.9",
        }
    )
    try:
        fetched = _fetch_all(list(grouped), session)
    finally:
        session.close()

    results: list[SourceResult] = []
    for source in CANARY_SOURCES:
        fetch = fetched[resolve_url(source, today)]
        structure, structure_detail = _evaluate_structure(source, fetch)
        silence = silence_days(source.slug, today, history_dir)
        verdict, fails = _verdict(source, structure, silence)
        results.append(
            SourceResult(
                source=source,
                structure=structure,
                structure_detail=structure_detail,
                silence=silence,
                silence_detail=_silence_detail(silence),
                verdict=verdict,
                fails=fails,
            )
        )
    return results


def _print_header(today: date, url_count: int) -> None:
    print(f"Canarino live delle fonti - {today.isoformat()}")
    print(f"{len(CANARY_SOURCES)} sale, {url_count} URL unici")


def _print_results(results: list[SourceResult]) -> None:
    for result in results:
        source = result.source
        print(
            f"- {source.label} [{source.slug}, {source.cadence}]: {result.verdict}"
            f" | struttura: {result.structure_detail}; silenzio: {result.silence_detail}"
        )


def _print_summary(results: list[SourceResult]) -> None:
    counts: dict[str, int] = {}
    for result in results:
        counts[result.verdict] = counts.get(result.verdict, 0) + 1
    broken = counts.get("struttura rotta", 0)
    silent = sum(1 for result in results if result.fails and result.verdict != "struttura rotta")
    non_valutabile = counts.get("non valutabile", 0)
    sano = counts.get("sano", 0)

    print()
    print(
        f"Riepilogo: {sano} sano, {broken} struttura rotta, {silent} mute oltre soglia, {non_valutabile} non valutabile"
    )
    if broken:
        slugs = ", ".join(r.source.slug for r in results if r.verdict == "struttura rotta")
        print(f"Struttura rotta: {slugs}")
    if silent:
        slugs = ", ".join(r.source.slug for r in results if r.fails and r.verdict != "struttura rotta")
        print(f"Fonte settimanale muta oltre {SOURCE_SILENCE_DAYS} giorni: {slugs}")

    failed = any(result.fails for result in results)
    print("Esito: KO" if failed else "Esito: OK")


def exit_code(results: list[SourceResult]) -> int:
    """1 solo per struttura rotta o sala settimanale muta oltre soglia."""
    return 1 if any(result.fails for result in results) else 0


def main(argv: list[str] | None = None) -> int:
    """Entry point del canarino live; nessun argomento obbligatorio."""
    parser = argparse.ArgumentParser(description="Canarino live delle fonti CinePosto.")
    parser.add_argument(
        "--history-dir",
        type=Path,
        default=HISTORY_DIR,
        help="Directory degli snapshot movies_*.json (default: output/history).",
    )
    args = parser.parse_args(argv)

    today = today_local()
    results = run_canary(today, args.history_dir)
    _print_header(today, len(_group_by_url(today)))
    print()
    _print_results(results)
    _print_summary(results)
    return exit_code(results)


if __name__ == "__main__":
    sys.exit(main())

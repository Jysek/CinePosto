"""Censimento delle piattaforme dei cinema: una GET alla home, una volta, a 1 req/s.

Il censimento del ciclo `v1-scraper-nazionale` (passo 9) serve a decidere quali
piattaforme meritano un connettore. La regola etica e' quella di `NOTICE`:
User-Agent identificabile del progetto, una richiesta alla pagina pubblica per
sala, nessun login, nessun aggiramento di 403/Cloudflare. Un sito bloccato resta
`pending` nel documento: non si insiste.

Il campione e' deterministico e pesato sui domini: prima una sala per ogni
dominio condiviso (cosi' ogni piattaforma del registro e' rappresentata), poi le
seconde e terze sale dei domini piu' grandi. Cosi' un campione di 50 sale misura
le piattaforme invece di disperdersi su 50 siti indipendenti. I domini social e
gli aggregatori noti non si interrogano: non sono la fonte della sala.

Uso (l'unica esecuzione live ammessa, dalla cartella `scraper/`):

    python -m scraper.tools.platform_census --fetch

Il report finisce in `data/platform_census.json` (committato); gli HTML grezzi
restano in `output/census/` (ignorata da git) e solo le fixture scelte entrano in
`tests/fixtures/`. Senza `--fetch` il comando ricostruisce il report dagli HTML
gia' salvati e non tocca la rete.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime
import hashlib
import json
import logging
from pathlib import Path
import re
import time
from typing import Any
from urllib.parse import urlparse

from bs4 import BeautifulSoup
import requests

from scraper.config import OUTPUT_DIR, PROJECT_USER_AGENT, SCRAPER_TZ

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_REGISTRY = BASE_DIR / "data" / "cinemas_master.json"
DEFAULT_OUTPUT = BASE_DIR / "data" / "platform_census.json"
DEFAULT_HTML_DIR = OUTPUT_DIR / "census"

SCHEMA_VERSION = 1
SAMPLE_SIZE = 50
REQUEST_INTERVAL_SECONDS = 1.0
REQUEST_TIMEOUT_SECONDS = 30
MAX_PER_DOMAIN = 3

# Host che non sono il sito della sala: social e aggregatori noti. Nel campione
# restano contati come sale, ma non si interrogano (login/markup non utile).
NON_CINEMA_HOSTS = {
    "facebook.com",
    "instagram.com",
    "mymovies.it",
    "staseraalcinema.it",
    "youtube.com",
    "tiktok.com",
    "google.com",
}

# Host di biglietteria riconoscibili nel markup: sono indizi di piattaforma, non
# prove di parsabilita'. La prova resta la presenza di ScreeningEvent o Movie.
TICKETING_HOSTS = (
    "webtic.it",
    "18tickets.it",
    "vivaticket.it",
    "ticketone.it",
    "mymovies.it",
    "boxol.it",
    "ticka.it",
    "easyticket.it",
    "cinetel.it",
    "mooney.it",
)


def normalize_domain(url: str) -> str:
    """Nome host normalizzato (minuscolo, senza `www.`); stringa vuota se assente."""
    host = (urlparse(url).hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _cinema_domain(entry: dict) -> str:
    return normalize_domain(str(entry.get("website") or ""))


def _is_candidate(entry: dict) -> bool:
    """Una sala entra nel censimento se ha un sito http(s) e non e' esclusa."""
    website = str(entry.get("website") or "").strip()
    return entry.get("status") != "excluded" and website.startswith(("http://", "https://"))


def build_sample(cinemas: list[dict], sample_size: int = SAMPLE_SIZE) -> list[dict]:
    """Campione deterministico di sale, pesato sui domini condivisi.

    Ordine: una sala per ogni dominio con almeno due sale (domini piu' grandi
    prima), poi la seconda e la terza sala degli stessi domini, poi i siti
    singoli scelti a passo costante. Nessun dominio social/aggregatore entra
    nel campione.
    """
    candidates = [entry for entry in cinemas if _is_candidate(entry)]
    groups: dict[str, list[dict]] = defaultdict(list)
    for entry in sorted(candidates, key=lambda item: str(item.get("slug") or "")):
        domain = _cinema_domain(entry)
        if domain and domain not in NON_CINEMA_HOSTS:
            groups[domain].append(entry)

    multi = sorted((domain for domain in groups if len(groups[domain]) >= 2), key=lambda d: (-len(groups[d]), d))
    chosen: list[dict] = []
    seen: set[str] = set()

    def add(entry: dict) -> None:
        slug = str(entry.get("slug") or "")
        if slug and slug not in seen and len(chosen) < sample_size:
            seen.add(slug)
            chosen.append(entry)

    # Prima passata: una sala per dominio condiviso.
    for domain in multi:
        add(groups[domain][0])

    # Seconda e terza passata: i domini piu' grandi, fino al tetto per dominio.
    for domain in multi:
        for entry in groups[domain][1:MAX_PER_DOMAIN]:
            add(entry)

    # Riempimento: siti singoli, a passo costante, in ordine di slug.
    singles = [
        entry
        for entry in candidates
        if len(groups.get(_cinema_domain(entry), [])) == 1 and _cinema_domain(entry) not in NON_CINEMA_HOSTS
    ]
    singles.sort(key=lambda item: str(item.get("slug") or ""))
    if singles and len(chosen) < sample_size:
        remaining = sample_size - len(chosen)
        step = max(1, len(singles) // remaining)
        for entry in singles[::step]:
            add(entry)
            if len(chosen) >= sample_size:
                break
    return chosen


def _meta_content(soup: BeautifulSoup, name: str) -> str | None:
    tag = soup.find("meta", attrs={"name": name})
    content = tag.get("content") if tag is not None else None
    return str(content).strip() if content else None


def _iframe_hosts(soup: BeautifulSoup) -> list[str]:
    hosts = {normalize_domain(str(tag.get("src") or "")) for tag in soup.find_all("iframe")}
    return sorted(host for host in hosts if host)


def classify_html(html_text: str) -> dict[str, Any]:
    """Indizi di piattaforma e di programmazione in una pagina gia' scaricata.

    Non fa I/O e non giudica: `screening_event`, `movie_schema` e `html_schedule`
    dicono che la pagina espone una programmazione leggibile; gli altri campi
    aiutano a capire con che CMS e' fatto il sito. `html_schedule` copre i temi
    che non usano schema.org ma pubblicano una tabella giorni/orari (Creaweb:
    `filmContainer` + `orario_`; Giometti: `scheda-programmazione-cinema`).
    """
    soup = BeautifulSoup(html_text, "lxml")
    lower = html_text.lower()
    ticketing = [host for host in TICKETING_HOSTS if host in lower]
    json_ld = "application/ld+json" in lower
    screening = "screeningevent" in lower
    movie_schema = bool(re.search(r"(schema\.org/|\"|')movie(\"|')", lower))
    html_schedule = ("filmcontainer" in lower and "orario_" in lower) or "scheda-programmazione-cinema" in lower
    return {
        "title": soup.title.get_text(" ", strip=True) if soup.title is not None else None,
        "generator": _meta_content(soup, "generator"),
        "json_ld": json_ld,
        "screening_event": screening,
        "movie_schema": movie_schema,
        "microdata": "itemprop" in lower,
        "wordpress": "wp-content" in lower or "wp-json" in lower,
        "html_schedule": html_schedule,
        "ticketing": ticketing,
        "iframe_hosts": _iframe_hosts(soup),
    }


def fetch_sample(samples: list[dict], html_dir: Path, session: requests.Session | None = None) -> list[dict]:
    """Una GET per sala, a intervallo fisso, senza retry e senza aggirare blocchi.

    Un 403 o un errore di rete non ferma il censimento: si registra e si passa
    alla sala successiva. L'HTML 200 viene salvato in `html_dir/<slug>.html`
    cosi' il report si puo' ricostruire senza una seconda passata live.
    """
    html_dir.mkdir(parents=True, exist_ok=True)
    client = session or requests.Session()
    client.headers.update(
        {
            "User-Agent": PROJECT_USER_AGENT,
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "it-IT,it;q=0.9",
        }
    )
    started = time.monotonic()
    results: list[dict] = []
    for index, entry in enumerate(samples):
        wait = started + index * REQUEST_INTERVAL_SECONDS - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        url = str(entry["website"])
        result: dict[str, Any] = {
            "slug": entry["slug"],
            "name": entry.get("name"),
            "region": entry.get("region"),
            "domain": _cinema_domain(entry),
            "url": url,
            "status": None,
            "final_url": None,
            "bytes": None,
            "sha256": None,
            "fixture": None,
            "error": None,
        }
        try:
            response = client.get(url, timeout=REQUEST_TIMEOUT_SECONDS, allow_redirects=True)
            result["status"] = response.status_code
            result["final_url"] = response.url
            body = response.text
            result["bytes"] = len(response.content)
            result["sha256"] = hashlib.sha256(response.content).hexdigest()
            if response.ok and body.strip():
                fixture = html_dir / f"{entry['slug']}.html"
                fixture.write_text(body, encoding="utf-8")
                result["fixture"] = fixture.name
                result["signals"] = classify_html(body)
        except requests.RequestException as exc:
            result["error"] = f"{type(exc).__name__}: {exc}"
        logger.info("[%d/%d] %s %s %s", index + 1, len(samples), result["status"], result["domain"], entry["slug"])
        results.append(result)
    return results


def _platform_status(domain: str, registry_count: int, samples: list[dict]) -> str:
    """Classificazione prudente del dominio: candidata solo con prova di markup."""
    if domain in NON_CINEMA_HOSTS:
        return "aggregatore/social"
    if registry_count < 5:
        return "sotto-soglia"
    has_structure = any(
        (sample.get("signals") or {}).get("screening_event")
        or (sample.get("signals") or {}).get("movie_schema")
        or (sample.get("signals") or {}).get("html_schedule")
        for sample in samples
    )
    return "candidata" if has_structure else "pending"


def aggregate_platforms(cinemas: list[dict], samples: list[dict]) -> list[dict]:
    """Aggrega il registro e il campione per dominio, ordinato per numero di sale.

    `registry_cinemas` e' il numero di sale del registro sullo stesso dominio;
    `sampled` sono gli slug davvero interrogati. Una piattaforma con almeno 5
    sale e almeno una pagina con markup di programmazione diventa `candidata`;
    con 5 sale ma senza markup resta `pending` con il motivo nel report.
    """
    by_domain: dict[str, list[dict]] = defaultdict(list)
    for entry in cinemas:
        if entry.get("status") == "excluded":
            continue
        domain = _cinema_domain(entry)
        if domain:
            by_domain[domain].append(entry)

    samples_by_domain: dict[str, list[dict]] = defaultdict(list)
    for sample in samples:
        samples_by_domain[str(sample["domain"])].append(sample)

    platforms: list[dict] = []
    for domain, entries in by_domain.items():
        domain_samples = samples_by_domain.get(domain, [])
        signals: dict[str, int] = defaultdict(int)
        for sample in domain_samples:
            for key in ("screening_event", "movie_schema", "json_ld", "microdata", "wordpress"):
                if (sample.get("signals") or {}).get(key):
                    signals[key] += 1
        ticketing = sorted(
            {host for sample in domain_samples for host in ((sample.get("signals") or {}).get("ticketing") or [])}
        )
        blocked = sum(1 for sample in domain_samples if sample.get("status") == 403)
        errors = [sample["error"] for sample in domain_samples if sample.get("error")]
        platforms.append(
            {
                "domain": domain,
                "registry_cinemas": len(entries),
                "status": _platform_status(domain, len(entries), domain_samples),
                "sampled": [sample["slug"] for sample in domain_samples],
                "http_ok": sum(1 for sample in domain_samples if sample.get("status") == 200),
                "blocked": blocked,
                "error": errors[0] if errors else None,
                "signals": dict(signals),
                "ticketing": ticketing,
                "cinema_slugs": sorted(str(entry["slug"]) for entry in entries),
            }
        )
    return sorted(platforms, key=lambda item: (-item["registry_cinemas"], item["domain"]))


def load_registry(path: Path = DEFAULT_REGISTRY) -> list[dict]:
    """Legge le sale dal registro committato; ValueError se il file manca o e' rotto."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    cinemas = payload.get("cinemas") if isinstance(payload, dict) else None
    if not isinstance(cinemas, list):
        raise ValueError(f"registro senza lista `cinemas`: {path}")
    return [entry for entry in cinemas if isinstance(entry, dict)]


def build_report(cinemas: list[dict], samples: list[dict], access_date: str) -> dict:
    """Report committabile: meta, campione e piattaforme. Nessun dato personale."""
    return {
        "meta": {
            "schema_version": SCHEMA_VERSION,
            "access_date": access_date,
            "generated_at": datetime.now(SCRAPER_TZ).isoformat(),
            "user_agent": PROJECT_USER_AGENT,
            "request_interval_seconds": REQUEST_INTERVAL_SECONDS,
            "sample_size": len(samples),
            "requests": sum(1 for sample in samples if sample.get("status") is not None),
            "strategy": (
                "campione deterministico pesato sui domini: una sala per dominio condiviso, "
                "poi fino a tre sale per i domini con piu' cinema; social e aggregatori noti esclusi"
            ),
        },
        "samples": samples,
        "platforms": aggregate_platforms(cinemas, samples),
    }


def load_saved_samples(cinemas: list[dict], html_dir: Path) -> list[dict]:
    """Ricostruisce i campioni dagli HTML salvati (nessuna rete)."""
    samples: list[dict] = []
    for entry in build_sample(cinemas):
        fixture = html_dir / f"{entry['slug']}.html"
        if not fixture.exists():
            continue
        body = fixture.read_text(encoding="utf-8")
        samples.append(
            {
                "slug": entry["slug"],
                "name": entry.get("name"),
                "region": entry.get("region"),
                "domain": _cinema_domain(entry),
                "url": entry.get("website"),
                "status": 200,
                "final_url": entry.get("website"),
                "bytes": len(body.encode("utf-8")),
                "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
                "fixture": fixture.name,
                "error": None,
                "signals": classify_html(body),
            }
        )
    return samples


def reload_report_samples(report_path: Path, html_dir: Path) -> list[dict]:
    """Rilegge gli HTML e aggiorna la classificazione senza perdere gli esiti HTTP.

    Il report committato conserva i 404 e gli errori della passata live: una
    riclassificazione offline non deve cancellarli. Per i campioni con HTML
    salvato si ricalcolano solo gli indizi (e la dimensione/hash del corpo);
    gli altri restano com'erano.
    """
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    samples = payload.get("samples") if isinstance(payload, dict) else None
    if not isinstance(samples, list):
        raise ValueError(f"report senza lista `samples`: {report_path}")
    for sample in samples:
        if not isinstance(sample, dict):
            continue
        fixture = html_dir / f"{sample.get('slug')}.html"
        if not fixture.exists():
            continue
        body = fixture.read_text(encoding="utf-8")
        sample["signals"] = classify_html(body)
        sample["bytes"] = len(body.encode("utf-8"))
        sample["sha256"] = hashlib.sha256(body.encode("utf-8")).hexdigest()
        if sample.get("status") is None:
            sample["status"] = 200
    return samples


def _write_report(report: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _default_access_date(output: Path) -> str:
    """Data del censimento: quella del report precedente, altrimenti oggi.

    Ricostruire il report dagli HTML non deve cambiare la data dell'unica
    passata live: se il report esiste, la sua `access_date` resta la verita'.
    """
    try:
        payload = json.loads(output.read_text(encoding="utf-8"))
        value = payload.get("meta", {}).get("access_date") if isinstance(payload, dict) else None
        if value:
            return str(value)
    except (OSError, ValueError):
        pass
    return datetime.now(SCRAPER_TZ).date().isoformat()


def main(argv: list[str] | None = None) -> int:
    """Entry point: `--fetch` esegue l'unica passata live; senza, ricostruisce."""
    parser = argparse.ArgumentParser(description="Censimento delle piattaforme dei cinema.")
    parser.add_argument("--fetch", action="store_true", help="esegue le GET reali (una volta, 1 req/s)")
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--html-dir", type=Path, default=DEFAULT_HTML_DIR)
    parser.add_argument("--access-date", help="data ISO del censimento (default: quella del report precedente o oggi)")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    cinemas = load_registry(args.registry)
    samples = build_sample(cinemas, SAMPLE_SIZE)
    if args.fetch:
        results = fetch_sample(samples, args.html_dir)
    else:
        if args.output.exists():
            results = reload_report_samples(args.output, args.html_dir)
        else:
            results = load_saved_samples(cinemas, args.html_dir)
        if not results:
            print(f"Nessun HTML in {args.html_dir}: lancia prima --fetch")
            return 1
    access_date = args.access_date or _default_access_date(args.output)
    report = build_report(cinemas, results, access_date)
    _write_report(report, args.output)
    candidates = [platform for platform in report["platforms"] if platform["status"] == "candidata"]
    print(
        f"Censimento: {len(results)} sale, {report['meta']['requests']} richieste, {len(candidates)} piattaforme candidate"
    )
    for platform in report["platforms"][:10]:
        print(f"  {platform['registry_cinemas']:3d}  {platform['domain']}  {platform['status']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

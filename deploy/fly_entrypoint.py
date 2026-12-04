"""Entrypoint di produzione su Fly.io.

Un solo container fa due cose:
  1) serve l'API e il web statico: l'entrypoint e' il PID 1 e uvicorn gira nella
     thread principale;
  2) alle 09:00 Europe/Rome esegue scrape + seed in un thread daemon.

Perche' un thread e non un cron di piattaforma: il volume di Fly e' agganciato a una
sola macchina, quindi un job su una macchina separata non potrebbe scrivere i JSON
che il backend legge. Gli errori del job non devono fermare l'API: vengono loggati e
il ciclo riparte il giorno dopo.

Il seed parte **solo** se lo scrape e' riuscito: una run fallita non tocca il DB,
che resta quello dell'ultima run buona. Lo scrape fallisce (exit 1) quando non resta
nessun film attivo **oppure** nessuna fonte ha prodotto film freschi; gli errori di
una singola fonte no. Attenzione: i JSON sul volume vengono riscritti anche da una
run fallita, quindi un seed manuale dopo una notte rossa importerebbe quell'output.
"""

from collections.abc import Callable
from datetime import datetime, timedelta
import os
import subprocess
import sys
import threading
import time

# Le sale pubblicano la programmazione in mattinata: una run alle 03:00 vedeva
# palinsesti ancora incompleti (Melies 10/12 e Detective Conan, 2026-12-03).
SCRAPE_HOUR = 9
SCRAPE_MINUTE = 0
RETRY_DELAY_SECONDS = 600

SCRAPER_CMD = [sys.executable, "-m", "scraper.main", "--once"]
SEED_CMD = [sys.executable, "-m", "app.seed_from_json"]


def seconds_until_next_run(hour: int, minute: int) -> float:
    """Secondi da adesso al prossimo orario locale (Europe/Rome via TZ)."""
    now = datetime.now()
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return (target - now).total_seconds()


def run(cmd: list[str]) -> int:
    """Esegue un comando loggando l'esito e ne ritorna il codice di uscita.

    Il codice non si ingoia: e' l'unica cosa che distingue uno scrape riuscito da
    uno fallito, e il chiamante decide se seedare.
    """
    print(f"[job] {' '.join(cmd)}", flush=True)
    result = subprocess.run(cmd, check=False)
    if result.returncode != 0:
        print(f"[job] exit {result.returncode}", flush=True)
    return result.returncode


def scrape_and_seed(
    run_cmd: Callable[[list[str]], int] = run,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> bool:
    """Scrape una volta, un solo retry dopo dieci minuti, seed solo se lo scrape e' 0.

    Il retry copre i guasti transitori di rete: il primo tentativo e' di norma il
    caso buono, il secondo quello che salva la notte. Se falliscono entrambi si
    aspetta il giorno dopo — mai un seed sopra JSON parziali o vecchi. Un seed
    fallito dopo uno scrape buono lascia il DB indietro di un giorno: la sentinella
    lo vede dopo 36 ore e il log dice perche'.
    """
    code = run_cmd(SCRAPER_CMD)
    if code != 0:
        print(
            f"[job] scrape fallito (exit {code}): nuovo tentativo tra {RETRY_DELAY_SECONDS // 60} minuti",
            flush=True,
        )
        sleep_fn(RETRY_DELAY_SECONDS)
        code = run_cmd(SCRAPER_CMD)
    if code != 0:
        print(f"[job] scrape fallito due volte (exit {code}): niente seed, si riprova domani", flush=True)
        return False

    seed_code = run_cmd(SEED_CMD)
    if seed_code != 0:
        print(f"[job] seed fallito (exit {seed_code}): il DB resta indietro, la sentinella lo vede", flush=True)
        return False

    print("[job] scrape e seed completati", flush=True)
    return True


def scrape_loop() -> None:
    """Scrape + seed una volta al giorno; un errore non uccide il thread."""
    while True:
        time.sleep(seconds_until_next_run(SCRAPE_HOUR, SCRAPE_MINUTE))
        print(f"[job] avvio scraping {datetime.now().isoformat(timespec='seconds')}", flush=True)
        try:
            scrape_and_seed()
        except Exception as exc:  # noqa: BLE001 - il job non deve mai fermare l'API
            print(f"[job] errore inatteso: {exc!r}", flush=True)


def main(server_run: Callable[[], None] | None = None) -> None:
    """Avvia il job nel thread di servizio e serve l'API nella thread principale.

    Niente `os.execvp`: `exec` sostituisce l'immagine del processo e distrugge
    tutti gli altri thread, quindi il job notturno morirebbe prima del primo
    `sleep`. `uvicorn` gira nella thread principale e il thread dello scraping
    resta vivo accanto; `server_run` e' il punto di innesto dei test.
    """
    threading.Thread(target=scrape_loop, name="scrape-scheduler", daemon=True).start()
    if server_run is not None:
        server_run()
        return

    import uvicorn

    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, workers=1)


if __name__ == "__main__":
    main()

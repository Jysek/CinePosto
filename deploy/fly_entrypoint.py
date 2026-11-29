"""Entrypoint di produzione su Fly.io.

Un solo container fa due cose:
  1) serve l'API e il web statico (uvicorn come processo principale, RIP 1);
  2) alle 03:00 Europe/Rome esegue scrape + seed in un thread di servizio.

Perche' un thread e non un cron di piattaforma: il volume di Fly e' agganciato a una
sola macchina, quindi un job su una macchina separata non potrebbe scrivere i JSON
che il backend legge. Gli errori del job non devono fermare l'API: vengono loggati e
il ciclo riparte il giorno dopo.
"""

import os
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta

SCRAPE_HOUR = 3
SCRAPE_MINUTE = 0
RETRY_DELAY_SECONDS = 600


def seconds_until_next_run(hour: int, minute: int) -> float:
    """Secondi da adesso al prossimo orario locale (Europe/Rome via TZ)."""
    now = datetime.now()
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)
    return (target - now).total_seconds()


def run(cmd: list[str]) -> None:
    """Esegue un comando loggando l'esito, senza propagare l'eccezione."""
    print(f"[job] {' '.join(cmd)}", flush=True)
    result = subprocess.run(cmd, check=False)
    if result.returncode != 0:
        print(f"[job] exit {result.returncode}", flush=True)


def scrape_loop() -> None:
    """Scrape + seed una volta al giorno; un errore non uccide il thread."""
    while True:
        time.sleep(seconds_until_next_run(SCRAPE_HOUR, SCRAPE_MINUTE))
        print(f"[job] avvio scraping {datetime.now().isoformat(timespec='seconds')}", flush=True)
        try:
            run([sys.executable, "-m", "scraper.main", "--once"])
            run([sys.executable, "-m", "app.seed_from_json"])
        except Exception as exc:  # noqa: BLE001 - il job non deve mai fermare l'API
            print(f"[job] errore inatteso: {exc!r}", flush=True)
            time.sleep(RETRY_DELAY_SECONDS)


def main() -> None:
    threading.Thread(target=scrape_loop, name="scrape-scheduler", daemon=True).start()
    port = os.environ.get("PORT", "8000")
    os.execvp(
        "uvicorn",
        [
            "uvicorn",
            "app.main:app",
            "--host",
            "0.0.0.0",
            "--port",
            port,
            "--workers",
            "1",
        ],
    )


if __name__ == "__main__":
    main()

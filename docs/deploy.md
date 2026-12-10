# Deploy

> Verificato su `dede1f2` (`2026-12-05`): deploy dell'immagine
> `deployment-01M93XKCW99PT76QRSC2DWTM4H` con il ciclo «fiducia dati» (dedup sequel, Wikidata
> riedizioni/cache v2, Melies D+7, Astra/Ed Lewis/Sant'Angelo, canarino a due livelli). Volume
> aggiornato con i quattro JSON della run locale validata del `2026-12-05` (caricati senza
> ri-scrape, come da §Aggiornare), poi seed: 26 cinema, 48 film, 556 showings, 4 film archiviati,
> 60 showings archiviati, 0 conflitti. `/dataset` 1.145 spettacoli, `latest_scraped_at`
> `2026-12-05T17:27:34Z`, `is_stale=false`; a zero le tre sale note (Astra San Giustino, Ed Lewis,
> Sant'Angelo). Canarino live locale: 23 sane, 0 strutture rotte, exit 0.
> Precedente: `6c3a33c` (`2026-12-04`): deploy dell'immagine
> `deployment-01M91010HNX2JTH1XC1PVYGC64` con il fix della dedup HOME/Hexe; run live
> manuale 18:07-18:12 Europe/Rome (49 film attivi, 23 fonti fresche, 1 errore Astra San
> Giustino), seed 26 cinema / 49 film / 643 showings, `/dataset` 1.106 spettacoli,
> `is_stale=false`. API: HOME (film 82, 2020, 19 min) con lo spettacolo delle 21:00 del
> 04/12 al Cinema Esperia; Hexe (film 8, 2026) dal 05/12, `display_title` «Hexe».
> Precedente: `a74b403` (`2026-12-02`): deploy dell'immagine
> `deployment-01M8W5QT42MNB7BJ64E80JWE7C` con le correzioni scraper del pomeriggio (locandina del
> Monicelli, fusione del doppione «La notte delle fragole») e refresh del volume con i JSON della
> run delle 20:03, caricati senza ri-scrape: 26 cinema, 54 film, 754 righe di showings, 1.042
> spettacoli attivi, 22 fonti fresche, 0 errori; quattro sale mute (Astra di San Giustino, Don
> Bosco, Ed Lewis, Sant'Angelo).
> Precedente: `59e5705` (`2026-12-02`): deploy delle fonti ufficiali di Pegasus, Lucioli e
> Carpine più run manuale sul volume (26 cinema, 55 film, 760 righe di showings, 994 spettacoli
> attivi, 22 fonti fresche, 1 errore); quattro sale mute.
> Precedente: `dbec7fc` (`2026-12-01`): copertura a 26 sale in produzione, caricata con deploy
> più run manuale sul volume (53 film, 451 spettacoli); sette sale mute come nella run locale.
> Precedente: `0908be7` (`2026-11-29`): job notturno con `uvicorn.run` nella thread principale
> (niente `exec`), retry unico, seed solo dopo uno scrape riuscito, sentinella `prod-health`
> (anche con tutte le sale a 0) e `make health-sources`.
> Precedente: `0af560a` (`2026-11-29`): retry, sentinella e `sources[]`.
> Precedente: `b41bdef` (`2026-11-29`): deploy eseguito su Fly.io, app `cineposto`,
> regione `fra`; `/health`, home web e `/api/v1/cinema` rispondono.

Come CinePosto va in produzione: **una macchina Fly.io** che serve API e web sullo stesso
dominio, con SQLite e i JSON dello scraper su un volume persistente.

## Architettura

```mermaid
flowchart LR
  U[Browser e app] -->|HTTPS| E[Fly.io edge]
  E --> M[Macchina 512 MB - fra]
  M --> A[uvicorn: web statico, /api/v1, /health]
  M --> V[(Volume /data: cineposto.db + output JSON)]
  T[Thread alle 09:00 Europe/Rome] --> S[scraper --once + seed]
  S --> V
```

- **Un solo container** (`deploy/fly.Dockerfile`): backend FastAPI, pacchetto scraper e
  export web di Expo. Su Fly due macchine separate costerebbero più dei 5 $/mese del piano Free.
- **Un solo processo principale**: `uvicorn` (entrypoint `deploy/fly_entrypoint.py`); lo
  scraping gira in un thread di servizio perché il volume è agganciato a una macchina sola.
- **Web servito da FastAPI** (`WEB_DIST`), non da Caddy: un dominio, nessun CORS.
- **Dati in `/data`**: `cineposto.db` e `output/*.json`, fuori dall'immagine.
- La macchina è **sempre accesa** (`auto_stop_machines = "off"`): niente cold start.

## Prerequisiti

- Account Fly.io con carta (il piano Free personale include **5 $/mese** di risorse).
- `flyctl` installato: su Windows `iwr https://fly.io/install.ps1 -useb | iex`.
- `git clone` del repo e `fly auth login`.

## Primo deploy

```bash
fly apps create cineposto                    # il nome deve essere libero
fly volumes create cineposto_data --size 1 --region fra
fly secrets set ADMIN_TOKEN=<python3 -c "import secrets; print(secrets.token_urlsafe(32))">
fly deploy --ha=false                        # --ha=false: una sola macchina, un solo volume
```

`CORS_ORIGINS` e `ENV=production` stanno in `fly.toml` sotto `[env]`; `ADMIN_TOKEN` è un
segreto e non va mai nel repo. Dopo aver cambiato un segreto serve `fly secrets deploy`.

## Primo popolamento

Il volume nasce vuoto: il DB si crea al primo avvio, ma senza dati finché non gira lo
scraper. Un run manuale (una volta sola, non in loop):

```bash
fly ssh console -C "python -m scraper.main --once"
fly ssh console -C "python -m app.seed_from_json"
curl https://cineposto.fly.dev/health
curl -s https://cineposto.fly.dev/api/v1/cinema | head
```

## Scraping del mattino

Il thread in `deploy/fly_entrypoint.py` esegue `scraper.main --once` + `app.seed_from_json`
ogni giorno alle **09:00 Europe/Rome**: è l'orario in cui le sale hanno già pubblicato il
palinsesto della giornata (una run alle 03:00 trovava i siti ancora incompleti).

- se lo scrape fallisce, **ritenta una volta sola** dopo 10 minuti;
- il seed parte **solo** se lo scrape è riuscito (exit 0). Un fallimento non tocca il DB, che
  resta quello dell'ultima run buona: meglio un DB vecchio, che la sentinella vede, di un DB
  apparentemente aggiornato. I JSON sul volume vengono riscritti anche da una run fallita,
  quindi un seed manuale dopo una notte rossa importerebbe quell'output;
- lo scraper esce **1** quando la run non è utilizzabile: **zero film attivi** per tutte le
  sale, oppure **zero fonti fresche** (tutti i connettori a vuoto, anche se cache e delta
  riempiono il merge). Gli errori di una singola fonte restano non fatali: lì la sala muta si
  vede dai conteggi per sala, non dall'exit code;
- un errore del thread viene loggato e non ferma mai l'API. Ogni esito è una riga `[job]`.

```bash
fly logs                                              # righe "[job] ..." all'orario del run
fly ssh console -C "python -m scraper.main --once"    # run manuale motivato
```

## Sentinella del run del mattino

`.github/workflows/prod-health.yml` gira ogni giorno alle **09:30 UTC** (10:30 in ora solare,
11:30 in ora legale, dopo la run) e legge `GET /api/v1/dataset`:

- fallisce se `is_stale` è vero (dati oltre le 36 h), se `showings` è 0 o se **tutte** le sale
  hanno 0 spettacoli attivi;
- stampa i conteggi per sala, così l'email di GitHub dice *quale* sala è muta;
- non ha segreti né account nuovi: GitHub manda già l'email al proprietario sul fallimento.

Una o due sale a 0 sono **diagnostica, non un errore**: da Fly la fonte primaria di The Space risponde
403 (challenge Cloudflare), quindi le due sale sono coperte dal ripiego CineMap e restano mute solo
se anche quello si rompe. Se sono mute tutte, invece, è un errore. Un deploy precedente al campo `sources` risponde senza quell'elenco: la sentinella
ripiega sui totali.

GitHub **spegne i workflow schedulati dopo 60 giorni** senza attività nel repository. Per
riaccenderli basta un push; per la lettura a mano:

```bash
make health-sources      # conteggi per sala dal dataset di produzione
```

## Dominio personalizzato

```bash
fly certs add cineposto.me
```

Poi il record DNS indicato da `fly certs show cineposto.me` (A/AAAA verso gli IP Fly, oppure
CNAME verso `cineposto.fly.dev`). Quando il dominio è attivo, aggiornare `CORS_ORIGINS` in
`fly.toml` e rideployare. `fly certs show` deve riportare `Status: Ready`.

## Backup e ripristino

Il volume ha **snapshot giornalieri** con 5 giorni di retention (gratis sotto i 10 GB):

```bash
fly volumes snapshots list vol_<id>          # id da `fly volumes list`
fly ssh sftp get /data/cineposto.db          # copia puntuale sul PC
```

Ripristino: creare un volume da uno snapshot e riagganciarlo alla macchina

```bash
fly volumes create cineposto_data --snapshot-id <snap_id> --size 1 --region fra
fly deploy --ha=false
```

## Aggiornare

```bash
git pull
fly deploy --ha=false
```

Nessun bind mount: l'immagine nuova sostituisce la vecchia, il volume resta.

Se il deploy porta **connettori nuovi**, il dataset in produzione non li vede prima delle 09:00:
lancia subito la sequenza di §Primo popolamento (`scrape` + `seed` via `fly ssh console`), come
fatto il 2026-12-01 per le 26 sale. Il seed manuale importa l'output dell'ultima run: se l'ultima
notte è stata rossa, controlla prima `GET /api/v1/dataset`.

Se i JSON sono già stati prodotti e validati in locale (`validate_output.py`), si possono portare
sul volume **senza ripetere le richieste ai siti**: `fly sftp` non sovrascrive i file esistenti,
quindi si carica in una cartella di transito e si sposta sopra l'output.

```bash
fly ssh console -C "mkdir -p /data/incoming"
for f in cinemas films movies showings; do
  fly sftp put scraper/output/$f.json /data/incoming/$f.json
  fly ssh console -C "cp -f /data/incoming/$f.json /data/output/$f.json"
done
fly ssh console -C "python -m app.seed_from_json"
```

Il seed legge `/data/output` e riscrive il DB: l'API serve i dati nuovi subito, senza aspettare le
09:00. I JSON caricati devono essere una run reale e completa (quattro file dello stesso giro),
altrimenti si importa un palinsesto misto.

## Costi e limiti

| Voce | Costo |
|---|---|
| Macchina `shared-cpu-1x` 512 MB, sempre accesa | ~3,69 $/mese |
| Volume 1 GB | 0,15 $/mese |
| Egress Europa | 0,02 $/GB (il traffico dell'app è minimo) |
| Piano Free | **5 $/mese inclusi**: l'uso previsto resta sotto, quindi 0 $ di tasca |

Limiti da conoscere: una sola macchina (nessuna HA), volume legato a una zona, il container
gira come root perché deve scrivere il volume e far girare lo scraper.

## Diagnostica

| Sintomo | Cosa guardare |
|---|---|
| `health` 502 | `fly status`, `fly logs`: la macchina sta partendo o il processo è morto |
| API 401/403 su `/api/v1/admin/*` | `ADMIN_TOKEN` non impostato o non ancora deployato |
| Dati vecchi | `fly logs` cerca `[job]`; se la sentinella ha già mandato l'email, `make health-sources` dice quali sale sono mute |
| Deploy interrotto | `fly deploy --ha=false` di nuovo: il builder riparte dalla cache |
| Volume mancante | `fly volumes list`; il deploy fallisce se `cineposto_data` non esiste |

## Alternativa self-host

Il repo mantiene anche lo stack Docker con Caddy (`compose.prod.yaml`, `make prod-test`,
`make prod-up`) per chi vuole una VM propria: stessi container, TLS gestito da Caddy e
scraping con timer systemd. Non è il percorso di produzione attuale.

Lo stack compose passa `TRUSTED_PROXIES` con default `172.16.0.0/12` (la rete bridge Docker):
Caddy è l'unico peer fidato e il rate limit legge l'IP reale del client dall'ultimo hop non
fidato di `X-Forwarded-For`. Su Fly il proxy raggiunge la VM su IPv4 privato (peer tipo
`172.16.26.18`, rete `172.16.0.0/12`), ma l'ultimo `X-Forwarded-For` è l'IP pubblico
dell'app, condiviso da tutti gli utenti: lì `fly.toml` imposta anche
`CLIENT_IP_HEADER=fly-client-ip`, l'header che il proxy Fly sovrascrive con l'IP reale del
client e che il client non può scegliere.

Le immagini arrivano da GHCR (`ghcr.io/jysek/cineposto-*:prod`, pubblicate da `publish.yml`).
Su GitHub i package nascono **privati**: o si rendono pubblici da *Packages → Settings*, oppure
sulla VM si esegue una volta `docker login ghcr.io -u Jysek` con un PAT che abbia `read:packages`.

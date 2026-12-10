# Contratto — P0/P1 del review backend nazionale

> Fonte: `docs/reviews/v1-backend-nazionale-2026-12-10.md` (verdetto `BLOCK`).
> Branch di lavoro: `feat/backend-nazionale`. Base: albero pulito, `97a79f6`.

## Obiettivo

Chiudere i 2 P0 e i 5 P1 del review. Il backend deve reggere un deploy su un DB
già esistente (non solo uno ricreato dal seed) e un catalogo nazionale senza
degradare per utenti reali: niente 500 dopo il deploy, niente secchio unico
dietro il proxy, niente ricerca troncata in silenzio, niente disco pieno.

## Perimetro

| Sev | Finding | Effetto che chiudiamo |
|---|---|---|
| P0 | `main.py:76` | su un DB di produzione esistente la colonna `cinemas.province` manca e ogni endpoint che carica `Cinema` risponde 500 fino al primo seed |
| P0 | `ratelimit.py:91` | dietro Caddy/Fly tutti gli utenti condividono un secchio da 120/min e l'app riceve 429 a traffico normale |
| P1 | `SearchTab.js:66` + `api.js:61` | la settimana misura più di 500 righe e i cinema oltre la 500ª spariscono dai risultati, senza che il client lo sappia |
| P1 | `poster_proxy.py:249` | `#fragment` e `?v=random` creano un file di cache nuovo a ogni chiamata, senza tetto: il disco si riempie e il seed notturno fallisce |
| P1 | `ratelimit.py:26` | il proxy locandine è l'unico endpoint che esce in rete ed è senza limite |
| P1 | `poster_proxy.py:211` | la risoluzione DNS sta fuori dal timeout e occupa un thread condiviso con tutti gli endpoint sync |
| P1 | `migrate_cinema_province.py:44` | il comando standalone documentato non esegue nulla: manca il guard `__main__` |

## Decisioni chiuse

| Domanda | Risposta |
|---|---|
| Chi è il proxy fidato e come si ricava l'IP del client? | Elenco esplicito `TRUSTED_PROXIES` (CSV di IP/CIDR), **default vuoto** = nessuno fidato; solo un peer in elenco può dichiarare l'IP del client. Sull'host con Caddy (`172.16.0.0/12`, rete bridge Docker) si legge `X-Forwarded-For` e si prende l'ultimo hop non fidato. Su Fly il proxy raggiunge la macchina via **IPv4 privato** (`172.16.0.0/12`, non 6PN) e l'ultimo `X-Forwarded-For` è l'IP pubblico dell'app: lì si legge `Fly-Client-IP` (`CLIENT_IP_HEADER=fly-client-ip`), che il proxy sovrascrive e che il client non può scegliere. |
| Quante locandine può chiedere un utente? | Secchio dedicato, 60/min per IP (`poster_rate_limit_requests`), separato dalle 120 delle API: una pagina con 20 poster non consuma il budget dei dati. |
| Cosa succede quando la cache locandine è piena? | Tetto 64 MB (`poster_cache_max_bytes`) sul volume da 1 GB; prima di scrivere si cancellano le locandine più vecchie (mtime). Un file singolo oltre il tetto non viene salvato. |
| La ricerca deve mostrare tutto o i primi 500? | Il client pagina da solo (`offset` + `X-Total-Count`) e la schermata riceve la lista completa: `SearchTab` non cambia. Se l'header manca, si tiene la prima pagina (comportamento di oggi). |
| Anche `/cinema` (default 200) va paginato? | No: resta fuori da questo ciclo, dichiarato come residuo. Oggi le sale sono 30 e il tetto non morde. |

## Criteri di successo

0. (revisione dopo la review di correttezza) Con peer `172.16.26.18` — il proxy Fly —
   due `Fly-Client-IP` diversi producono due chiavi; con peer non fidato l'header è
   ignorato. La prima versione del contratto diceva `fdaa::/16`: la doc Fly
   (`/networking/request-headers`, `/networking/app-services`) dice che il proxy
   raggiunge la VM via IPv4 privato e che l'ultimo `X-Forwarded-For` è l'IP pubblico
   dell'app, quindi su Fly serve l'header esplicito.
1. Un file SQLite con schema vecchio (senza `cinemas.province`) + `TestClient`:
   `GET /api/v1/cinema` → 200 con `province: null`; senza le migrazioni nel
   lifespan → 500.
2. Con peer fidato, due `X-Forwarded-For` diversi producono due chiavi; con peer
   non fidato producono la stessa chiave, uguale al peer.
3. Con 2 pagine finte (500 + 400 righe, totale 900) un film in posizione 850 è
   nei risultati con i suoi cinema.
4. Due URL che differiscono solo per il `#fragment` producono un solo file di
   cache; con tetto 1 KB e tre immagini da 1 KB la directory non supera 1 KB.
5. La 61ª richiesta al poster dallo stesso IP in un minuto è `429`.
6. Con `_resolve_addresses` che dorme 5 s e `timeout=0.05`, `PosterNotFound`
   arriva in meno di 0,5 s.
7. Su un DB legacy, `python -m app.maintenance.migrate_cinema_province` stampa
   `OK: migrazione applicata` e la colonna compare.
8. Gate: `make lint`, `make test`, `cd app; npm test`, export web verdi.

## Esclusioni

- Tutti i finding **P2** del review: `HEAD` senza ETag, limiter su `/_expo/*`,
  indici di espressione su `lower(trim())`, test dell'offset debole, test di
  `/cinema?province=` vuoto, commenti di `config.py:22` e `config.py:83`,
  refuso in `migrate_cinema_province.py:54`, repository `list_by_date*`,
  esempi mancanti in `docs/backend/api.md`, contraddizione DNS-rebinding nel
  brief.
- Il contatore del rate limit resta in memoria e per processo (accettato da B8).
- Nessuna modifica a scraper, dataset o contratti JSON.

## Assunzioni

Nessuna: tutte le aree grigie sono state chiuse sopra.

## Residui dichiarati

- `-> piano dopo`: paginazione della lista cinema nell'app (tetto 200).
- `-> piano dopo`: i P2 del review, quando si chiude il ciclo di qualità.

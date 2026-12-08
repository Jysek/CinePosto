# Brief - Backend alla scala nazionale

> Deciso il `2026-12-08`. Verificato su `main` (`d82b111`).
> Contratto di prodotto: [../../product.md](../../product.md). Decisioni P7, P9, P11.

## Perché esiste questo ciclo

L'API di oggi è progettata per l'Umbria: `GET /showings` restituisce **tutti** gli spettacoli di
8 giorni per tutti i cinema, senza filtri e senza limite. Con 26 sale sono ~700 righe e va
benissimo; con 400 sale sono decine di migliaia di righe, un payload da decine di megabyte per
ogni apertura della home, e un telefono che si scalda.

Servono: filtro per città e regione, un limite vero, indici che tengano, cache HTTP, una
protezione dall'abuso e un proxy per le locandine che eviti di mandare l'IP dell'utente ai server
di venti cinema diversi.

## Decisioni chiuse

| # | Decisione | Fonte |
|---|---|---|
| B1 | Filtri per `city`, `region`, `cinema_slug`; il dump globale resta ma con tetto | `product.md` §6.4 |
| B2 | `limit` obbligatorio di default, con `X-Total-Count` per sapere quanto manca | questo brief |
| B3 | La risposta di una città resta **sotto 500 KB** | `product.md` §6.4 |
| B4 | La posizione si risolve **sul dispositivo**: il backend non riceve coordinate | decisione P9 |
| B5 | Locandine servite da `/api/v1/img/poster` con cache su disco e allowlist di host | decisione P7 |
| B6 | Analisi cookieless: nessun tracker, nessun cookie, nessun identificatore | decisione P6 |
| B7 | Cache HTTP corta (60 s) con `stale-while-revalidate`, dati aggiornati una volta al giorno | questo brief |
| B8 | Rate limit per IP, in memoria, 120 richieste al minuto, `429` con `Retry-After` | questo brief |

## Perimetro

Dentro: `backend/app/models/`, `backend/app/maintenance/`, `backend/app/repositories/`,
`backend/app/services/`, `backend/app/routers/`, `backend/app/schemas/`, `backend/app/main.py`,
`backend/app/config.py`, `backend/app/seed_from_json.py`, `backend/tests/`, `backend/requirements.txt`,
più la riga di contratto in `scraper/scraper/models.py` e `scraper/validate_output.py` per il
campo `province`.

Fuori: app, UI, contenuti, deploy.

## Il proxy delle locandine

`GET /api/v1/img/poster?u=<url>` risponde con l'immagine, non con un redirect.

- Solo `https`, solo host in allowlist (gli host presenti nei `poster_url` del database, più
  quelli in `POSTER_ALLOWED_HOSTS`).
- Timeout 5 s, dimensione massima 5 MB, `Content-Type` deve iniziare con `image/`.
- Cache su disco con nome `sha256(url).<ext>`; se il file esiste non si esce in rete.
- Header `Cache-Control: public, max-age=2592000, immutable`.
- Se l'host non è ammesso, `403`. Se l'immagine non arriva, `404` con corpo vuoto: l'app ha già
  il suo fallback.
- Nessun redirect verso host diversi dall'allowlist e nessuna richiesta verso IP privati.

## Criteri di accettazione

1. `GET /api/v1/showings?city=Perugia&date_from=…&date_to=…` restituisce solo quella città e
   resta sotto 500 KB.
2. `GET /api/v1/cinema?region=Lazio` restituisce solo le sale del Lazio, ordinate per nome.
3. `GET /api/v1/cinema` espone `province` e `region` su ogni sala.
4. Chiamare due volte lo stesso endpoint restituisce lo stesso `ETag` e un `304` con
   `If-None-Match`.
5. Oltre 120 richieste al minuto dallo stesso IP arrivano `429` con `Retry-After`.
6. `GET /api/v1/img/poster?u=https://host-non-ammesso/x.jpg` risponde `403`; con un host ammesso
   la seconda chiamata non esce in rete (verificabile dal log).
7. Tutti i test backend esistenti restano verdi; i nuovi coprono filtri, limiti, cache, proxy.

## Rischi

| Rischio | Mitigazione |
|---|---|
| SSRF attraverso il proxy | allowlist, niente redirect, blocco IP privati, timeout |
| Il limite di 500 KB non basta per una città grande | misurare su Roma e Milano; se serve, paginare per data e non per cinema |
| Indici mancanti che degradano con 400 sale | test di conteggio query e `EXPLAIN` documentato |
| Cache HTTP che serve dati vecchi dopo un deploy | TTL 60 s, il dato cambia una volta al giorno; il banner di freschezza resta |
| Rate limit in memoria perso al riavvio | accettato: una macchina, il riavvio è raro, l'obiettivo è fermare i loop |

## Dipendenze

- Dipende da `v1-registro-sale` (dati) e `v1-scraper-nazionale` (volume reale).
- Sblocca `v1-app-nazionale` (contratto API stabile) e `v1-web-distribuzione` (immagini).

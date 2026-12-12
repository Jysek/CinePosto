# CinePosto — Panoramica del sistema

> Verificato su `main` (`dbd267f`, `2026-12-12`): web installabile (PWA), meta SEO iniettati a
> runtime, `robots.txt` e `sitemap.xml` dal DB, misura predisposta e spenta senza fornitore.
> Conteggi dei test: 296 backend, 735 scraper, 260 app, 16 deploy (1.307 totali).
> Precedente `feat/backend-nazionale` (`a9a0425`, `2026-12-10`): registro nazionale a 30 sale
> coperte (26 manuali dell'Umbria + 4 di piattaforma in Lombardia, Sardegna e Veneto),
> orchestrazione guidata dal registro, canarino a 30 fonti; conteggi dei test 254 backend,
> 728 scraper, 75 app.
> Precedente: `a74b403` (`2026-12-02`): copertura chiusa al 100% dei 92 comuni, 26 sale
> permanenti (Cinema al Ridotto di Assisi è la nuova entrata); run di produzione con 26 cinema.
> Precedente: `59e5705` (`2026-12-02`): deploy delle fonti ufficiali di Pegasus, Lucioli e Carpine,
> 55 film e 994 spettacoli, stessi 469 test.
> Precedente: `c42a931` (`2026-11-30`): audit di programmazione siti vs app; 25 sale.
> La verifica completa del resto del documento resta quella di fase-7 (2026-10-03).

> **Il documento da leggere per capire il progetto da cima a fondo.** Spiega cosa fa ogni componente, come si parlano e perché sono stati fatti così. Per il dettaglio di ogni parte, i link alle aree tecniche sono in fondo a ogni sezione.

**Cos'è**: aggregatore della programmazione dei cinema. Parte dalle **30 sale coperte** del
registro nazionale (26 in Umbria + 4 di piattaforma), con orari, scheda film e link per comprare
il biglietto. L'elenco aggiornato delle sale sta in [`scraper/copertura.md`](scraper/copertura.md).
Nessuna registrazione.

---

## 1. Il flusso dei dati, end-to-end

Il sistema è una **pipeline in 3 stadi**: raccolta → esposizione → consumo. Ogni stadio è un componente indipendente, collegato al successivo da un contratto esplicito (file JSON tra scraper e backend, API REST tra backend e app).

```mermaid
flowchart LR
    SITI["Siti delle sale<br>+ Wikidata"]
    SCRAPER["Scraper<br>Python — ogni mattina alle 09:00"]
    JSON[("JSON<br>cinemas · films · showings")]
    BACKEND["Backend<br>FastAPI + SQLite"]
    APP["App<br>React Native Expo"]

    SITI --> SCRAPER --> JSON -->|seed| BACKEND -->|REST /api/v1| APP

    classDef process fill:#E0F2F1,stroke:#4DB6AC,color:#00897B
    classDef storage fill:#F1F8E9,stroke:#9CCC65,color:#689F38
    classDef api fill:#FFF9C4,stroke:#FDD835,color:#F9A825
    class SCRAPER,BACKEND process
    class JSON storage
    class SITI,APP api
```

**Una mattina tipo**: alle 09:00 il timer systemd sveglia lo scraper → i 30 connettori raccolgono la programmazione dei prossimi 8 giorni → i titoli vengono normalizzati e deduplicati → Wikidata arricchisce ogni film (poster, regista, anno, sinossi) → escono 3 JSON "DB-ready" → il backend li importa nel DB SQLite (seed idempotente: le righe non più
presenti nei JSON si **archiviano** con `removed_at`, mai cancellate) → da quel momento l'app riceve
dati freschi dall'API.

Lo stesso DB alimenta tre letture pubbliche: l'API REST sotto `/api/v1`, la sitemap e i meta
iniettati nelle pagine HTML del web. L'export Expo resta una SPA client-rendered: FastAPI
sostituisce il `<head>` a runtime per `/`, `/film/{id}` e `/cinema/{slug}` (niente prerender), e
gli asset PWA (manifest, service worker, icone, pagina offline) vivono in `deploy/web` e vengono
copiati nelle immagini. La misura è predisposta ma spenta: nessun fornitore, nessun cookie.
Dettagli in [deploy.md](deploy.md), [app/overview.md](app/overview.md) e
[backend/api.md](backend/api.md).

## 2. Stadio 1 — Scraper (`scraper/`)

**Compito**: trasformare siti web eterogenei in dati strutturati uniformi.

Ogni cinema ha il suo **connettore** (pattern Strategy: stessa interfaccia `scrape()`, implementazione diversa). Le tecniche si raggruppano in poche famiglie:

| Famiglia tecnica | Tecnica |
|---|---|
| HTML/JS proprietario | parsing del payload RSC (Next.js) + HTML (BeautifulSoup/lxml) |
| API REST con OAuth2 | chiamate API, con ripiego CineMap e poi CloakBrowser; un connettore parametrizzato copre più sale |
| API non documentata | chiamate dirette all'API Cloud Run (ricostruita dal traffico di rete) |
| schema.org | JSON-LD o microdata `Movie`+`ScreeningEvent`, con l'estrattore condiviso `SchemaOrgExtractor` |

Le **30 sale** e la tecnica di ciascuna sono nel registro [`scraper/copertura.md`](scraper/copertura.md); le schede tecniche delle famiglie non banali stanno in [`scraper/connettori/README.md`](scraper/connettori/README.md); il metodo con cui si sceglie una piattaforma è in [`scraper/piattaforme.md`](scraper/piattaforme.md).

Dopo la raccolta: **normalizzazione titoli** (minuscole, via accenti e punteggiatura — serve a capire che "Dune – Parte 2" e "DUNE Parte 2" sono lo stesso film), **dedup**, **arricchimento Wikidata** (SPARQL, con cache locale per non ribombardare l'endpoint), **delta tracking** (un film che sparisce dalla programmazione viene marcato "rimosso" dopo 7 giorni, non cancellato subito).

- Numeri: **735 test**, 30 connettori; l'output copre le 30 sale con qualche decina di film e alcune centinaia di spettacoli (i conteggi cambiano a ogni giro, perché i cinema pubblicano il palinsesto solo pochi giorni in anticipo).
- Etica scraping: rispetto robots.txt, rate limiting, una run al giorno, User-Agent identificabile con contatto reale (RF-09/RNF-04).
- Produzione: una macchina Fly.io con volume persistente; il run giornaliero è un thread dell'entrypoint che esegue `--once` e poi il seed (decisione L3: lo scraper resta `--once`, nessuno scheduler dentro il pacchetto).

📂 Dettaglio: [scraper/architecture.md](scraper/architecture.md)

## 3. Stadio 2 — Backend (`backend/`)

**Compito**: servire i dati all'app via REST, veloce e prevedibile.

**Architettura layered** (Sommerville §6.3) — ogni richiesta attraversa 4 strati, ognuno con una responsabilità sola:

```
routers/      → riceve HTTP, valida input, sceglie lo status code
services/     → logica di business ("film di oggi" = film con ≥1 spettacolo oggi)
repositories/ → uniche classi che parlano col DB (query SQLAlchemy)
models/       → le 3 tabelle: Cinema, Film, Showing
schemas/      → DTO Pydantic: il contratto JSON verso l'app (trasversale)
```

**Le 3 entità** (diagrammi completi in [iss/progettazione-uml.md](iss/progettazione-uml.md)):
- `Cinema` — PK = slug testuale (`"postmodernissimo"`): stabile e leggibile negli URL.
- `Film` — PK = id intero + vincolo UNIQUE su (titolo normalizzato, anno): il titolo è troppo fragile per fare da chiave (apostrofi, trattini, remake omonimi).
- `Showing` — la classe associativa: film X, al cinema Y, il giorno Z, con la lista orari. UNIQUE su (film, cinema, data) = il re-import non crea mai duplicati.

**Endpoint principali** (12 REST, Swagger su `/docs`, più 4 rotte web di sistema per SEO/PWA fuori da `/api/v1`): `/api/v1/film/oggi`, `/film/settimana`, `/film/search?q=`, `/film/{id}`, `/cinema`, `/cinema/{slug}/showings`, `/showings?date=` o `?date_from=&date_to=`, `/dataset` (stato e freschezza dei dati, pubblico), più 2 admin protetti da token (`/admin/reimport`, `/admin/dataset-info`) e `/health`. Le rotte web di sistema sono `/robots.txt`, `/sitemap.xml`, `/manifest.json` e `/sw.js`.

- Numeri: **296 test** (unit sui repository, seed con archiviazione dei residui e guardia di identità, script di manutenzione, end-to-end con TestClient su DB in-memory).
- Decisioni chiave: **SQLite anche in produzione** (D4 — un file, zero amministrazione, carico di lettura minuscolo: perfetto per l'MVP), **Wikidata-only senza TMDB** (D1 — niente API key, niente limiti commerciali).

📂 Dettaglio: [backend/architecture.md](backend/architecture.md) · [backend/schema-mapping.md](backend/schema-mapping.md) (come ogni campo JSON diventa colonna) · [backend/api.md](backend/api.md) (contratto API completo per l'app)

## 4. Stadio 3 — App (`app/`)

**Compito**: interfaccia utente iOS + Android + web da un'unica codebase.

- Stack: React Native + **Expo SDK 58** (nativo via development build, non Expo Go), navigazione con React Navigation — tre tab (Film, Cerca, Località) più uno stack per il dettaglio del film.
- Legge tutto dal backend via `fetch`: nessun dato finto. L'indirizzo dell'API è configurabile con la variabile `EXPO_PUBLIC_API_BASE`.
- Le schermate: Home con carosello e cartellone del giorno, dettaglio con gli orari raggruppati per cinema, ricerca per titolo con debounce, mappa delle sale (OpenFreeMap). L'anagrafica dei cinema arriva dall'API, non da costanti dell'app. Se il backend dichiara i dati non aggiornati (`GET /dataset`), la Home mostra un avviso non bloccante «Programmazione non aggiornata».
- Codice in JavaScript (`.js`); la migrazione a TypeScript resta rimandata (decisione D5).

📂 Dettaglio: [app/overview.md](app/overview.md)

## 5. Deploy

Produzione su **Fly.io** (app `cineposto`, regione `fra`): una sola macchina serve API e web
dallo stesso dominio, con SQLite e i JSON dello scraper su un volume persistente. Lo scraping
gira ogni giorno alle 09:00 Europe/Rome in un thread dell'entrypoint, perché il volume è
agganciato a una macchina sola. La build web (`npx expo export --platform web`) è dentro
l'immagine, quindi non esiste un secondo host da gestire. La CI GitHub Actions
(`.github/workflows/ci.yml`) lancia i test di scraper, backend e dell'entrypoint del job
(`deploy/tests`) a ogni push.

## 6. Le decisioni di design in una tabella

| ID | Decisione | Perché |
|---|---|---|
| L1/L2 | Codice e modelli in inglese, commenti in italiano | convenzione di settore + leggibilità per il team |
| L3 | Scheduling fuori dallo scraper: systemd nel self-host, thread nell'entrypoint su Fly | il processo scraper resta semplice; su Fly il volume è agganciato a una macchina sola |
| L5 | Scope congelato dal 07/07 | ultima settimana solo fix e polish, zero feature nuove |
| D1 | Wikidata-only per i metadati film | gratuito, senza API key, licenza aperta |
| D3 | PK Film intera + UNIQUE naturale; PK Cinema = slug | titoli fragili come chiavi; slug stabili e parlanti |
| D4 | SQLite anche in produzione | 30 sale coperte e letture leggere: un DB server sarebbe sovradimensionato |
| D5 | App in JavaScript (`.js`), TS rimandato | priorità alla consegna; migrazione post-MVP |

## 7. Qualità

- **1.047 test Python** verdi (735 scraper, 296 backend, 16 deploy) e **260 test app**, lint ruff pulito su entrambi, CI a 2 job.
- Seed **idempotente**: importare gli stessi JSON N volte produce sempre lo stesso DB.
- Docstring complete su tutto il codice di produzione (backend, scraper, connettori).

---

## Mappa della documentazione

| Vuoi capire… | Leggi |
|---|---|
| Il sistema in generale | questo documento |
| Come presentarlo il 14/07 | [presentazione-14-luglio.md](presentazione-14-luglio.md) |
| Lo scraper in dettaglio | [scraper/architecture.md](scraper/architecture.md) |
| Come si sceglie una piattaforma | [scraper/piattaforme.md](scraper/piattaforme.md) |
| Il backend in dettaglio | [backend/architecture.md](backend/architecture.md) + [backend/schema-mapping.md](backend/schema-mapping.md) |
| Il contratto API | [backend/api.md](backend/api.md) |
| L'app | [app/overview.md](app/overview.md) |
| I documenti formali ISS | [iss/analisi-requisiti.md](iss/analisi-requisiti.md) · [iss/sprint-plan.md](iss/sprint-plan.md) · [iss/progettazione-uml.md](iss/progettazione-uml.md) |
| Come si sviluppa/testa | [development.md](development.md) |

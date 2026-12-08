# Brief - Distribuzione web, SEO e misura

> Deciso il `2026-12-08`. Verificato su `main` (`d82b111`).
> Contratto di prodotto: [../../product.md](../../product.md). Decisioni P6, P7, P12.

## Perché esiste questo ciclo

Oggi il web è un'app che si apre solo se qualcuno sa già l'indirizzo. L'export Expo è una SPA
client-rendered: Google vede un `<div id="root">` vuoto, WhatsApp condivide un link senza titolo
né immagine, e il sito non si può installare come app. Non esiste `robots.txt`, non esiste
`sitemap.xml`, non esiste una misura di quanto viene usato.

Questo ciclo rende CinePosto **trovabile, condivisibile, installabile e misurabile**, senza
cookie e senza tracker.

## Decisioni chiuse

| # | Decisione | Fonte |
|---|---|---|
| W1 | I meta tag si iniettano **a runtime** nel `spa_fallback` di FastAPI, non con un prerender | questo brief (zero budget, zero build nuova) |
| W2 | `robots.txt` e `sitemap.xml` sono generati dal database, non scritti a mano | questo brief |
| W3 | PWA con manifest, icone 192 e 512, e service worker per la shell offline | `product.md` §6.7 |
| W4 | Analisi cookieless, nessun banner: GoatCounter se l'account gratuito è concesso, altrimenti Cloudflare Web Analytics | round 2, domanda 6 |
| W5 | L'attivazione dell'analisi è una variabile d'ambiente: senza, non si inietta nulla | questo brief |
| W6 | Dominio: si resta su `cineposto.fly.dev` finché non arrivano donazioni; il passo è `N/A` finché la condizione non è vera | decisione P12 |
| W7 | Le mappe usano tile di terze parti: dichiarate in privacy policy, nessun consenso necessario | `product.md` §5 |

## Perimetro

Dentro: `backend/app/main.py`, `backend/app/routers/seo.py` (nuovo), `backend/app/services/seo_service.py`
(nuovo), `backend/app/config.py`, `deploy/web/` (nuovo: manifest, service worker, icone),
`backend/tests/`, `app/src/constants/legal.js`, `app/e2e/smoke.spec.js`, `docs/`.

Fuori: redesign grafico, accessibilità, prestazioni (ciclo successivo), store.

## Perché non un prerender

Un prerender statico per film e cinema richiederebbe una build per ogni dato che cambia ogni
giorno, in un progetto senza Expo Router. L'iniezione a runtime costa una funzione e zero
infrastruttura: FastAPI legge `index.html`, sostituisce un blocco `<head>` e serve la pagina.
I crawler vedono titolo, descrizione, `JSON-LD` e anteprima social; il corpo resta la SPA.

Limite dichiarato: il contenuto testuale dei film non è nel DOM iniziale. Google esegue il JS,
ma la copertura SEO piena richiederebbe SSR. Si accetta e si scrive nel documento.

## Criteri di accettazione

1. `GET /robots.txt` e `GET /sitemap.xml` rispondono 200 con contenuto generato dal DB, e la
   sitemap contiene una URL per ogni cinema coperto e per i film in programmazione oggi.
2. `GET /film/<id>` restituisce HTML con `<title>`, `og:title`, `og:image`, `og:description` e
   `JSON-LD` del film, mentre per un utente resta la SPA.
3. `GET /cinema/<slug>` fa lo stesso per la sala.
4. `GET /` contiene `og:site_name`, descrizione e il tag del manifest.
5. `GET /manifest.json` valida: nome, `start_url`, icone 192 e 512, `display: standalone`.
6. Con rete assente, ricaricando una pagina già visitata si vede la shell con un messaggio, non
   la schermata bianca del browser.
7. Con `ANALYTICS_SRC` vuota non viene iniettato nessuno script; con un valore, uno solo, e la
   privacy policy lo nomina.
8. I test esistenti restano verdi; i nuovi coprono SEO, sitemap, manifest e iniezione condizionale.

## Rischi

| Rischio | Mitigazione |
|---|---|
| L'iniezione rompe l'HTML e la SPA non parte | il blocco è isolato, si inietta prima di `</head>`, e un test di rendering lo verifica |
| Cache di un meta sbagliato | `Cache-Control` breve sull'HTML, `ETag` sull'hash del blocco |
| Il service worker serve una versione vecchia dell'app | strategia network-first per l'HTML, cache-first solo per gli asset con hash, versione nel nome della cache |
| GoatCounter rifiuta l'uso commerciale | la variabile d'ambiente permette di cambiare fornitore senza toccare il codice |
| La sitemap diventa enorme | solo cinema coperti e film di oggi, non tutto lo storico |

## Dipendenze

- Dipende da `v1-backend-nazionale` (database e filtri) e da `v1-app-nazionale` (URL di deep
  linking, senza i quali `/film/:id` non esiste).
- Sblocca `v1-qualita-lancio` (misura e installabilità fanno parte del gate di lancio).

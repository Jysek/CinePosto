// Service worker della shell offline di CinePosto.
//
// Regole (brief v1-web-distribuzione, passo 7):
// - l'HTML non si mette MAI in cache: una navigazione va sempre in rete, cosi'
//   un deploy nuovo si vede subito; se la rete manca si mostra /offline.html.
// - gli asset di /_expo hanno l'hash nel nome: cache-first, senza rischio di
//   servire una versione vecchia.
// - il resto dei GET same-origin va in rete e, solo se la rete manca, si usa
//   la copia in cache.
// - API e richieste cross-origin non vengono intercettate: il service worker
//   non deve entrare nel percorso dei dati.
//
// Cambiare CACHE_VERSION quando cambia questa strategia: l'activate cancella
// le cache delle versioni precedenti.

const CACHE_VERSION = 'cineposto-shell-v1';
const CACHE_PREFIX = 'cineposto-';
const OFFLINE_URL = '/offline.html';
// Solo lo stretto necessario per rispondere offline: la pagina di emergenza e
// il manifest (che il browser puo' richiedere anche senza rete).
const PRECACHE_URLS = [OFFLINE_URL, '/manifest.json'];

// Install: precarica la shell e non aspetta la chiusura delle schede aperte.
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches
      .open(CACHE_VERSION)
      .then((cache) => cache.addAll(PRECACHE_URLS))
      .then(() => self.skipWaiting())
  );
});

// Activate: elimina le cache di versioni precedenti e prende il controllo
// delle pagine gia' aperte.
self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((key) => key.startsWith(CACHE_PREFIX) && key !== CACHE_VERSION)
            .map((key) => caches.delete(key))
        )
      )
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const { request } = event;

  // Solo GET: POST/PUT (es. admin) passano diretti alla rete.
  if (request.method !== 'GET') return;

  const url = new URL(request.url);
  // Cross-origin (API su un altro host, tile delle mappe): non intercettare.
  if (url.origin !== self.location.origin) return;
  // API same-origin: i dati non si mettono in cache da qui.
  if (url.pathname.startsWith('/api/')) return;

  if (request.mode === 'navigate') {
    event.respondWith(networkFirstNavigation(request));
    return;
  }

  if (url.pathname.startsWith('/_expo/')) {
    event.respondWith(cacheFirstAsset(request));
    return;
  }

  event.respondWith(networkFirstWithCacheFallback(request));
});

// Navigazione: la rete vince sempre. `cache: 'no-cache'` obbliga a rivalidare
// l'HTML con il server (ETag), cosi' dopo un deploy non si apre la versione
// precedente rimasta nella cache HTTP. Se la rete manca, si mostra la pagina
// offline precaricata.
async function networkFirstNavigation(request) {
  try {
    return await fetch(request, { cache: 'no-cache' });
  } catch {
    const offline = await caches.match(OFFLINE_URL);
    return offline || Response.error();
  }
}

// Asset con hash nel nome: una volta scaricati non cambiano mai.
async function cacheFirstAsset(request) {
  const cached = await caches.match(request);
  if (cached) return cached;

  const response = await fetch(request);
  if (response.ok) {
    const cache = await caches.open(CACHE_VERSION);
    await cache.put(request, response.clone());
  }
  return response;
}

// Altri GET same-origin: rete, e solo come ultima risorsa la cache.
// Le risposte HTML non si copiano in cache: l'HTML vive di navigazioni
// network-first e non deve mai essere servito da una copia vecchia.
async function networkFirstWithCacheFallback(request) {
  try {
    const response = await fetch(request);
    const contentType = response.headers.get('content-type') || '';
    if (response.ok && !contentType.includes('text/html')) {
      const cache = await caches.open(CACHE_VERSION);
      await cache.put(request, response.clone());
    }
    return response;
  } catch {
    const cached = await caches.match(request);
    return cached || Response.error();
  }
}

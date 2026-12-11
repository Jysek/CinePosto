// Server statico minimale per l'export web di Expo (`npx expo export --platform web`).
//
// Perché non `npx serve`: è una dipendenza in più da scaricare a ogni verifica,
// mentre Node è già richiesto da Expo. In più qui il fallback SPA è esplicito:
// se un percorso non esiste (deep link di react-navigation su web) rispondiamo
// con `index.html`, come farebbe un host reale.
//
// Overlay `deploy/web`: manifest PWA, service worker, icone, pagina offline e
// immagine social non fanno parte dell'export (in produzione li serve FastAPI o
// Caddy). Qui si servono sopra l'export, così Playwright prova gli stessi file.
// La cartella si ricava risalendo da ROOT: con `app/dist` diventa `deploy/web`.
//
// Uso: node scripts/serve-web.mjs <cartella-export> [porta]

import { createServer } from 'node:http';
import { createReadStream, existsSync, statSync } from 'node:fs';
import { createGzip } from 'node:zlib';
import { extname, join, normalize, resolve, sep } from 'node:path';

const [, , dirArg, portArg] = process.argv;
if (!dirArg) {
  console.error('Uso: node scripts/serve-web.mjs <cartella-export> [porta]');
  process.exit(1);
}

const ROOT = resolve(dirArg);
const PORT = Number(portArg || process.env.PORT || 3000);
const OVERLAY_ROOT = resolve(ROOT, '..', '..', 'deploy', 'web');
const HAS_OVERLAY = existsSync(OVERLAY_ROOT);

if (!existsSync(join(ROOT, 'index.html'))) {
  console.error(`Nessun index.html in ${ROOT}: manca l'export web?`);
  process.exit(1);
}

// Tipi serviti dall'export di Expo e dall'overlay PWA.
const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
  '.ttf': 'font/ttf',
  '.otf': 'font/otf',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
  '.map': 'application/json; charset=utf-8',
};

// Formati testuali: gli asset binari (immagini, font già compressi) restano
// come sono. La produzione li serve compressi (GZipMiddleware/Caddy), quindi
// il server di prova fa lo stesso: altrimenti Lighthouse misura un trasporto
// che nessun utente riceve.
const COMPRESSIBLE = new Set(['.html', '.js', '.mjs', '.css', '.json', '.svg', '.map', '.ttf', '.otf', '.woff']);

// True solo se il percorso risolto resta dentro la root: evita il path traversal.
// Vale per entrambe le root (export e overlay).
const isInsideRoot = (root, target) => target === root || target.startsWith(root + sep);

// File richiesto dentro `root`, o null se il percorso esce dalla root o non esiste.
// Se il percorso è una cartella si prova il suo `index.html`.
const fileInRoot = (root, urlPath) => {
  const candidate = resolve(join(root, normalize(urlPath)));
  if (!isInsideRoot(root, candidate) || !existsSync(candidate)) return null;
  if (statSync(candidate).isDirectory()) {
    const index = join(candidate, 'index.html');
    return existsSync(index) ? index : null;
  }
  return candidate;
};

const server = createServer((req, res) => {
  const urlPath = decodeURIComponent((req.url || '/').split('?')[0]);

  // L'overlay ha la precedenza: è lui che porta manifest, service worker, icone,
  // pagina offline e immagine social. Se il file non è lì, si usa l'export.
  let file = HAS_OVERLAY ? fileInRoot(OVERLAY_ROOT, urlPath) : null;
  if (!file) file = fileInRoot(ROOT, urlPath);
  // Fallback SPA: qualunque rotta sconosciuta torna index.html.
  if (!file) file = join(ROOT, 'index.html');

  const ext = extname(file).toLowerCase();
  const acceptsGzip = /\bgzip\b/.test(req.headers['accept-encoding'] || '');
  const compress = acceptsGzip && COMPRESSIBLE.has(ext);
  const headers = {
    'Content-Type': MIME[ext] || 'application/octet-stream',
    'Cache-Control': 'no-store',
    Vary: 'Accept-Encoding',
  };
  if (compress) headers['Content-Encoding'] = 'gzip';

  res.writeHead(200, headers);
  if (compress) createReadStream(file).pipe(createGzip()).pipe(res);
  else createReadStream(file).pipe(res);
});

server.listen(PORT, () => {
  console.log(`Export web su http://localhost:${PORT} (da ${ROOT})`);
  if (HAS_OVERLAY) console.log(`Overlay PWA da ${OVERLAY_ROOT}`);
  console.log('Ctrl+C per fermare.');
});

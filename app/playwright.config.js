// Configurazione Playwright per lo smoke E2E dell'export web di CinePosto.
//
// Serve solo il web statico prodotto da `npx expo export --platform web`
// (cartella `app/dist`) tramite `scripts/serve-web.mjs`, senza backend: le
// risposte dell'API sono intercettate dallo spec e servite da
// `e2e/fixtures/api.json`. Due project coprono il telefono (390x844) e il
// desktop (1280x800) dalla stessa suite.
const { defineConfig } = require('@playwright/test');

const BASE_URL = 'http://localhost:3100';

module.exports = defineConfig({
  testDir: './e2e',
  timeout: 30000,
  retries: process.env.CI ? 1 : 0,
  reporter: 'list',
  use: {
    baseURL: BASE_URL,
  },
  projects: [
    {
      name: 'mobile',
      use: { viewport: { width: 390, height: 844 } },
    },
    {
      name: 'desktop',
      use: { viewport: { width: 1280, height: 800 } },
    },
  ],
  webServer: {
    // Un solo server: `cwd` e' la cartella della config (`app/`), quindi
    // `dist` e' `app/dist` e `../scripts/serve-web.mjs` e' lo script del repo.
    command: 'node ../scripts/serve-web.mjs dist 3100',
    url: BASE_URL,
    reuseExistingServer: !process.env.CI,
    timeout: 120000,
  },
});

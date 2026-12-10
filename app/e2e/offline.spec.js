// E2E offline: con la rete assente una pagina gia' visitata mostra il messaggio
// "Sei offline", non la schermata bianca del browser.
//
// Il server statico di Playwright (`scripts/serve-web.mjs`) serve l'export con
// l'overlay `deploy/web`, ma NON e' FastAPI: la registrazione del service worker
// che il backend inietta nella home qui non c'e', quindi la aggiunge
// `page.addInitScript`. Su localhost il contesto e' sicuro, quindi la
// registrazione e' lecita.
const { test, expect } = require('@playwright/test');

test('la home ricaricata offline mostra il messaggio e non una pagina bianca', async ({
  page,
  context,
}) => {
  await page.addInitScript(() => {
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.register('/sw.js').catch(() => {});
    }
  });

  await page.goto('/');

  // Il service worker si installa e precarica /offline.html.
  await page.waitForFunction(() => navigator.serviceWorker.ready.then(() => true));

  // Ricarica online: la pagina passa cosi' sotto il controllo del service
  // worker (skipWaiting + clients.claim possono bastare, ma il reload rende
  // esplicito il passaggio e regge anche tra browser).
  await page.reload();
  await page.waitForFunction(() => Boolean(navigator.serviceWorker.controller));

  await context.setOffline(true);
  await page.reload();

  // La navigazione offline non deve arrivare al browser: la serve il SW dalla
  // cache con la pagina di emergenza.
  await expect(page.getByText('Sei offline')).toBeVisible();
  const bodyText = await page.locator('body').innerText();
  expect(bodyText.trim().length).toBeGreaterThan(0);
});

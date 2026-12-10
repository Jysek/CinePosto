// Titolo della pagina: il server inietta <title>, description e og:* per ogni
// rotta (backend/app/services/seo_service.py). React Navigation, di default,
// sovrascrive <title> con il nome della rotta («FilmsHome»): questo test serve
// un titolo marcatore al posto di quello dell'export e dimostra che l'app lo
// lascia intatto dopo il mount.
//
// Il server statico di Playwright non ha il backend, quindi il marcatore fa le
// veci del titolo che FastAPI inietta a runtime in produzione.
const { test, expect } = require('@playwright/test');

// Lo splash tiene spenta la navigazione per ~2,2 s: attesa massima generosa.
const ATTESA_MOUNT = 20000;
// Assestamento dopo il mount: se l'override fosse attivo, scriverebbe qui.
const ASSESTAMENTO = 500;
const TITOLO_SERVER = 'Prova Titolo - CinePosto';
// Le tre rotte pubbliche del linking di App.js: home, film e sala.
const ROTTE = ['/', '/film/2', '/cinema/postmodernissimo'];

test.beforeEach(async ({ page }) => {
  await page.route('**/*', async (route) => {
    if (route.request().resourceType() !== 'document') {
      await route.continue();
      return;
    }
    const response = await route.fetch();
    const html = await response.text();
    const conTitolo = html.replace(
      /<title>[^<]*<\/title>/,
      `<title>${TITOLO_SERVER}</title>`
    );
    if (conTitolo === html) {
      throw new Error('index.html senza <title>: impossibile provare la conservazione');
    }
    await route.fulfill({ response, body: conTitolo });
  });
});

for (const rotta of ROTTE) {
  test(`${rotta} conserva il titolo della pagina dopo il mount`, async ({ page }) => {
    await page.goto(rotta);

    // La tab bar esiste solo quando NavigationContainer è montato: da lì in poi
    // un eventuale override del titolo è già scattato.
    await expect(page.getByText('Località', { exact: true }).first()).toBeVisible({
      timeout: ATTESA_MOUNT,
    });
    await page.waitForTimeout(ASSESTAMENTO);

    expect(await page.title()).toBe(TITOLO_SERVER);
  });
}

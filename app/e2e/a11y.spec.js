// Accessibilità dell'export web: axe dopo il render dei dati (fixture
// deterministiche, non rete di produzione) e controlli che axe non copre
// (target tattili, focus da tastiera). Gira su mobile e desktop.
const { test, expect } = require('@playwright/test');
const axePath = require.resolve('axe-core/axe.min.js');
const fixture = require('./fixtures/api.json');

const ATTESA_RENDER = 20000;
// MapLibre arriva dal CDN e crea i marker dopo la mappa: stessa attesa dello
// smoke, cosi' un CDN lento non viene scambiato per un target mancante.
const ATTESA_MAPPA = 15000;

// Stessa risposta del contratto API usata dallo smoke: niente rete reale.
function corpoFixture(pathname) {
  if (pathname.endsWith('/cinema')) return fixture.cinemas;
  if (pathname.endsWith('/showings')) return fixture.showings;
  if (pathname.endsWith('/dataset')) return fixture.dataset;
  const filmMatch = pathname.match(/\/film\/(\d+)$/);
  if (filmMatch) {
    const id = Number(filmMatch[1]);
    const film = fixture.showings.map((s) => s.film).find((f) => f && f.id === id);
    if (!film) return null;
    const showings = fixture.showings
      .filter((s) => s.film && s.film.id === id)
      .map(({ film: nested, ...rest }) => rest);
    return { ...film, showings };
  }
  return null;
}

async function intercettaApi(page) {
  await page.route('**/api/v1/**', async (route) => {
    const { pathname } = new URL(route.request().url());
    const body = corpoFixture(pathname);
    if (body === null) {
      await route.fulfill({ status: 404, body: 'endpoint non previsto' });
      return;
    }
    await route.fulfill({
      status: 200,
      headers: {
        'content-type': 'application/json',
        'access-control-allow-origin': '*',
      },
      body: JSON.stringify(body),
    });
  });
}

async function scegliPerugia(page) {
  const invito = page.getByTestId('home-city-invite-button');
  if ((await invito.count()) > 0) await invito.click();
  else await page.getByTestId('home-city-chip').click();
  await page.getByTestId('city-picker-search').fill('Perugia');
  await page
    .locator('[data-testid="city-picker-row"]')
    .filter({ hasText: 'Perugia' })
    .first()
    .click();
  await expect(page.locator('[data-testid^="movie-card-"]').first()).toBeVisible({
    timeout: ATTESA_RENDER,
  });
}

async function violazioniGravi(page) {
  await page.addScriptTag({ path: axePath });
  return page.evaluate(async () => {
    const result = await window.axe.run(document, {
      runOnly: {
        type: 'tag',
        values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'],
      },
    });
    return result.violations
      .filter((v) => v.impact === 'serious' || v.impact === 'critical')
      .map((v) => ({
        id: v.id,
        impact: v.impact,
        help: v.help,
        nodes: v.nodes.map((n) => ({
          target: n.target.join(' '),
          html: n.html,
          summary: n.failureSummary,
        })),
      }));
  });
}

test.beforeEach(async ({ page }) => {
  await intercettaApi(page);
  await page.goto('/');
});

test('Home: axe non trova violazioni gravi dopo i dati', async ({ page }) => {
  await scegliPerugia(page);
  expect(await violazioniGravi(page)).toEqual([]);
});

test('Dettaglio film: axe non trova violazioni gravi dopo i dati', async ({ page }) => {
  await scegliPerugia(page);
  await page.locator('[data-testid^="movie-card-"]').first().click();
  await expect(page.getByTestId('share-film')).toBeVisible({ timeout: ATTESA_RENDER });

  expect(await violazioniGravi(page)).toEqual([]);
});

test('Località: axe non trova violazioni gravi dopo i dati', async ({ page }) => {
  await scegliPerugia(page);
  await page.getByText('Località', { exact: true }).click();
  await expect(page.locator('[data-testid^="cinema-row-"]').first()).toBeVisible({
    timeout: ATTESA_RENDER,
  });

  expect(await violazioniGravi(page)).toEqual([]);
});

test('i target interattivi rispettano la soglia del progetto', async ({ page }, testInfo) => {
  await scegliPerugia(page);
  const soglia = testInfo.project.name === 'mobile' ? 44 : 24;

  const misure = await page
    .locator('a, button, input, [role="button"], [role="link"], [role="tab"]')
    .evaluateAll((elements) =>
      elements
        .map((element) => {
          const rect = element.getBoundingClientRect();
          const style = window.getComputedStyle(element);
          return {
            label:
              element.getAttribute('aria-label') ||
              element.textContent?.trim().slice(0, 40) ||
              element.tagName,
            width: Math.round(rect.width),
            height: Math.round(rect.height),
            visible:
              rect.width > 0 &&
              rect.height > 0 &&
              style.visibility !== 'hidden' &&
              style.display !== 'none' &&
              Number(style.opacity) > 0,
          };
        })
        .filter((item) => item.visible)
    );

  const piccoli = misure.filter((m) => m.width < soglia || m.height < soglia);
  expect(piccoli).toEqual([]);
});

test('il focus da tastiera è visibile sul web', async ({ page }, testInfo) => {
  test.skip(testInfo.project.name !== 'desktop', 'Controllo del focus solo su desktop');
  await scegliPerugia(page);

  let trovato = false;
  for (let i = 0; i < 12 && !trovato; i += 1) {
    await page.keyboard.press('Tab');
    trovato = await page.evaluate(() => {
      const active = document.activeElement;
      if (!active || active === document.body) return false;
      const style = window.getComputedStyle(active);
      return (
        style.outlineStyle !== 'none' &&
        parseFloat(style.outlineWidth) >= 2 &&
        style.outlineColor !== 'rgba(0, 0, 0, 0)'
      );
    });
  }

  expect(trovato).toBe(true);
});

test('Mappa: i marker rispettano la soglia dei target dentro l iframe', async ({ page }, testInfo) => {
  // La mappa vive in un iframe: i marker sono elementi DOM creati da MapLibre,
  // quindi si misurano direttamente, senza fidarsi dei soli valori nel template.
  test.setTimeout(ATTESA_RENDER + ATTESA_MAPPA + 10000);

  await scegliPerugia(page);
  await page.getByText('Località', { exact: true }).click();
  await expect(page.locator('[data-testid^="cinema-row-"]').first()).toBeVisible({
    timeout: ATTESA_RENDER,
  });
  await expect(page.locator('iframe[title="Mappa dei cinema"]')).toBeAttached();

  const mappa = page.frameLocator('iframe[title="Mappa dei cinema"]');
  const marker = mappa.locator('.cinema-marker');
  const pronta = await marker
    .first()
    .waitFor({ state: 'attached', timeout: ATTESA_MAPPA })
    .then(() => true)
    .catch(() => false);
  test.skip(!pronta, 'MapLibre non e partito: i marker della mappa non sono misurabili');

  // Si misura la larghezza di contenuto (come il marker nominale del brief):
  // il bordo decorativo di 3 px non deve poter mascherare un marker da 40 px.
  const misure = await marker.evaluateAll((elements) =>
    elements.map((element) => {
      const style = window.getComputedStyle(element);
      return {
        label: element.getAttribute('aria-label') || 'marker',
        width: Math.round(parseFloat(style.width)),
        height: Math.round(parseFloat(style.height)),
      };
    })
  );

  const soglia = testInfo.project.name === 'mobile' ? 44 : 24;
  const piccoli = misure.filter((m) => m.width < soglia || m.height < soglia);
  expect(piccoli).toEqual([]);
});

test('la pagina dichiara la lingua italiana per screen reader e indicizzazione', async ({ page }) => {
  // L'HTML esportato dichiara `lang` e l'app lo conferma al mount: se una delle
  // due strade torna a `en`, uno screen reader pronuncia l'italiano con le
  // regole inglesi e i motori leggono la pagina nella lingua sbagliata.
  await expect(page.getByText('Località', { exact: true }).first()).toBeVisible({
    timeout: ATTESA_RENDER,
  });
  expect(await page.evaluate(() => document.documentElement.lang)).toBe('it');
});

test('la pagina ha un solo main landmark e un titolo leggibile', async ({ page }) => {
  await scegliPerugia(page);
  await expect(page.locator('main')).toHaveCount(1);
  await expect(page).toHaveTitle(/CinePosto/i);
  // Il footer legale è raggiungibile e i suoi link hanno un nome.
  const privacy = page.getByTestId('app-footer-films').getByTestId('footer-link-privacy');
  await privacy.scrollIntoViewIfNeeded();
  await expect(privacy).toBeVisible();
});

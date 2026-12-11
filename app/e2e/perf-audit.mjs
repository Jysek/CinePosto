// Misura LCP della Home con dati su 4G simulato (Playwright + CDP).
// Uso: node e2e/perf-audit.mjs <label>
import { chromium } from '@playwright/test';

const label = process.argv[2] || 'before';
const browser = await chromium.launch({
  executablePath: `${process.env.LOCALAPPDATA}\\ms-playwright\\chromium-1255\\chrome-win64\\chrome.exe`,
});
const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
await context.addInitScript(() => {
  window.__lcp = 0;
  window.__fcp = 0;
  new PerformanceObserver((list) => {
    for (const entry of list.getEntries()) {
      if (entry.name === 'first-contentful-paint') window.__fcp = entry.startTime;
    }
  }).observe({ type: 'paint', buffered: true });
  new PerformanceObserver((list) => {
    const entries = list.getEntries();
    const last = entries[entries.length - 1];
    if (!last) return;
    window.__lcp = last.startTime;
    const element = last.element;
    window.__lcpElement = element
      ? {
          tag: element.tagName,
          src: element.currentSrc || element.src || null,
          text: (element.textContent || '').trim().slice(0, 120),
        }
      : null;
  }).observe({ type: 'largest-contentful-paint', buffered: true });
});
const page = await context.newPage();

await page.goto('http://localhost:3000/');
const invite = page.getByTestId('home-city-invite-button');
if ((await invite.count()) > 0) {
  await invite.click();
} else {
  await page.getByTestId('home-city-chip').click();
}
await page.getByTestId('city-picker-search').fill('Perugia');
await page.locator('[data-testid="city-picker-row"]').filter({ hasText: 'Perugia' }).first().click();
await page.locator('[data-testid^="movie-card-"]').first().waitFor({ timeout: 30000 });

const cdp = await context.newCDPSession(page);
await cdp.send('Network.enable');
await cdp.send('Network.emulateNetworkConditions', {
  offline: false,
  latency: 150,
  downloadThroughput: Math.round((1.6 * 1024 * 1024) / 8),
  uploadThroughput: Math.round((750 * 1024) / 8),
});
await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });

const runs = [];
for (let i = 0; i < 2; i += 1) {
  await page.reload();
  await page.locator('[data-testid^="movie-card-"]').first().waitFor({ timeout: 60000 });
  await page.waitForTimeout(2500);
  const metrics = await page.evaluate(() => {
    const resources = performance.getEntriesByType('resource');
    const lcpSrc = window.__lcpElement?.src;
    const lcpResource = lcpSrc
      ? resources.find((r) => r.name === lcpSrc)
      : null;
    const images = resources
      .filter((r) => /\.(jpg|jpeg|png|webp)(\?|$)/i.test(r.name))
      .map((r) => ({
        name: r.name.slice(0, 120),
        start: Math.round(r.startTime),
        end: Math.round(r.responseEnd),
        duration: Math.round(r.duration),
        transfer: r.transferSize,
        decoded: r.decodedBodySize,
      }));
    return {
      lcp: Math.round(window.__lcp),
      lcpElement: window.__lcpElement,
      lcpResource: lcpResource
        ? {
            start: Math.round(lcpResource.startTime),
            end: Math.round(lcpResource.responseEnd),
            duration: Math.round(lcpResource.duration),
            transfer: lcpResource.transferSize,
            decoded: lcpResource.decodedBodySize,
          }
        : null,
      fcp: Math.round(window.__fcp),
      images,
      totalTransfer: Math.round(resources.reduce((sum, r) => sum + (r.transferSize || 0), 0)),
    };
  });
  runs.push(metrics);
}

const worstLcp = Math.max(...runs.map((r) => r.lcp));
const maxImage = Math.max(0, ...runs.flatMap((r) => r.images.map((i) => i.transfer)));
console.log(
  JSON.stringify(
    { label, worstLcp, maxImage, runs: runs.map((r) => ({ lcp: r.lcp, lcpElement: r.lcpElement, lcpResource: r.lcpResource, fcp: r.fcp, totalTransfer: r.totalTransfer, images: r.images.length })) },
    null,
    2
  )
);
await browser.close();

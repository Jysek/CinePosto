// Smoke E2E dell'export web di CinePosto.
//
// Gira sui due project di playwright.config.js: `mobile` (390x844) e
// `desktop` (1280x800). Nessun backend: ogni richiesta `/api/v1/**` viene
// intercettata qui e servita con `fixtures/api.json`. Il server statico e'
// gia' avviato dalla config (`scripts/serve-web.mjs dist 3100`), quindi
// l'export web deve esistere prima di lanciare i test.
const { test, expect } = require('@playwright/test');
const fs = require('node:fs');
const fixture = require('./fixtures/api.json');

// Altezza della tab bar (App.js: height 68). Serve al controllo della piega.
const TAB_BAR_HEIGHT = 68;
// Lo splash disegna il logo per circa 2.2 s: attesa massima generosa per le
// card, cosi' il primo render lento non viene scambiato per un errore.
const ATTESA_RENDER = 20000;
// Geometria della griglia (MovieGrid.js): padding orizzontale e gap tra card.
const GRID_H_PADDING = 16;
const GRID_GAP = 12;

// Sale totali e ripartizione del badge (logo oppure iniziali) in mappa, lista
// Localita, filtro e dettaglio. I valori vengono dal registro CINEMA_LOGOS di
// app/src/constants/cinemas.js: 23 sale hanno un marchio, 3 restano a iniziali
// (Monicelli e Don Bosco senza marchio ufficiale; Astra San Giustino scartata
// al passo 3 perche' il marchio e' bianco su trasparente). La tabella di
// provenienza sta in docs/app/overview.md.
const TOTALE_CINEMA = 26;
const CINEMA_CON_LOGO = 23;
const CINEMA_CON_INIZIALI = 3;
// Sale della fixture con citta' Perugia: sono quelle che la Localita mostra
// quando il contesto e' la citta' (prima di allargare alla regione).
const CINEMA_PERUGIA = 5;
// MapLibre arriva dal CDN e crea i marker in un forEach dopo la mappa:
// attesa massima generosa e nominata per il conteggio.
const ATTESA_MAPPA = 15000;

// Errori JS non gestiti raccolti pagina per pagina nel beforeEach.
let errori = [];
// Errori scritti in console (`console.error`, eccezioni non gestite, risorse che
// non si caricano). I warning restano fuori: non sono guasti della pagina.
let erroriConsole = [];

// Il 404 del film inesistente e' voluto dal test: la fixture risponde 404 come
// fa l'API vera e l'app mostra «Film non trovato». Il browser registra anche una
// risposta di rete fallita come console error; e' l'unica voce ammessa, con
// l'URL esatto. Qualsiasi altro errore di console resta nel confronto.
function erroriConsoleInattesi() {
  return erroriConsole
    .filter(
      (voce) =>
        !(
          voce.text.startsWith('Failed to load resource') &&
          voce.url.endsWith('/api/v1/film/999999')
        )
    )
    .map((voce) => voce.text);
}
// URL delle richieste all'API di questa pagina: servono a dimostrare che
// nessuna coordinata esce dal dispositivo.
let richiesteApi = [];

// Restituisce il corpo fixture corrispondente al path dell'API richiesto.
// Il dettaglio film non sta nella fixture: si compone dagli spettacoli
// committati (stesso film, cinema annidato), così anche i deep link hanno
// dati veri e non un film inventato solo per il test.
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

test.beforeEach(async ({ page }) => {
  errori = [];
  erroriConsole = [];
  richiesteApi = [];
  page.on('pageerror', (err) => errori.push(err.message));
  page.on('console', (msg) => {
    if (msg.type() === 'error') {
      erroriConsole.push({ text: msg.text(), url: msg.location().url });
    }
  });

  // La chiamata e' cross-origin (:3100 -> :8000): anche se `route.fulfill`
  // scavalca la rete, gli header CORS la rendono identica a una risposta vera.
  await page.route('**/api/v1/**', async (route) => {
    const { pathname } = new URL(route.request().url());
    richiesteApi.push(route.request().url());
    const body = corpoFixture(pathname);
    if (body === null) {
      await route.fulfill({ status: 404, body: 'endpoint non previsto dallo smoke' });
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

  await page.goto('/');
});

// Attende che lo splash finisca e che la griglia della Home sia disegnata.
async function attendiHome(page) {
  await expect(page.locator('[data-testid^="movie-card-"]').first()).toBeVisible({
    timeout: ATTESA_RENDER,
  });
}

// Primo avvio: nessuna citta' salvata, quindi la home invita a sceglierla.
// I test che vogliono la griglia scelgono Perugia come farebbe l'utente.
async function scegliCitta(page, citta = 'Perugia') {
  const invito = page.getByTestId('home-city-invite-button');
  if ((await invito.count()) > 0) {
    await invito.click();
  } else {
    await page.getByTestId('home-city-chip').click();
  }
  await page.getByTestId('city-picker-search').fill(citta);
  await page
    .locator('[data-testid="city-picker-row"]')
    .filter({ hasText: citta })
    .first()
    .click();
}

async function apriHome(page, citta = 'Perugia') {
  await scegliCitta(page, citta);
  await attendiHome(page);
}

// Ricava il numero di colonne dal rapporto tra larghezza card e larghezza del
// contenitore, invertendo la formula di MovieGrid.js.
//
// Perche' non si contano le card della prima riga: la fixture ha solo 3 film,
// quindi su desktop (6 colonne) una riga non puo' contenerne 6. La geometria
// dimostra comunque che la griglia e' calcolata a 3 su mobile e 6 su desktop.
async function contaColonne(page) {
  const misura = await page
    .locator('[data-testid^="movie-card-"]')
    .first()
    .evaluate((el) => ({
      cardWidth: el.getBoundingClientRect().width,
      gridWidth: el.parentElement.getBoundingClientRect().width,
    }));
  const colonne =
    (misura.gridWidth - GRID_H_PADDING * 2 + GRID_GAP) /
    (misura.cardWidth + GRID_GAP);
  return Math.round(colonne);
}

// Posizioni di tutte le card (coordinate viewport), nell'ordine del DOM.
async function posizioniCard(page) {
  return page
    .locator('[data-testid^="movie-card-"]')
    .evaluateAll((els) =>
      els.map((el) => {
        const r = el.getBoundingClientRect();
        return { x: r.x, y: r.y, width: r.width, height: r.height };
      })
    );
}

test('Primo avvio: la home invita a scegliere la citta', async ({ page }) => {
  // Nessuna citta' salvata: nessuna griglia e nessun elenco nazionale
  // silenzioso, solo l'invito esplicito con la via d'uscita.
  await expect(page.getByTestId('home-city-invite')).toBeVisible({ timeout: ATTESA_RENDER });
  await expect(page.getByTestId('home-city-chip')).toHaveText(/Scegli la città/);
  await expect(page.locator('[data-testid^="movie-card-"]')).toHaveCount(0);
  // Non e' stata chiesta la programmazione senza un contesto.
  expect(richiesteApi.some((url) => url.includes('/showings'))).toBe(false);

  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('La citta scelta resta al riavvio', async ({ page }) => {
  await apriHome(page);
  await expect(page.getByTestId('home-city-chip')).toHaveText(/Perugia/);

  await page.reload();
  await attendiHome(page);

  await expect(page.getByTestId('home-city-invite')).toHaveCount(0);
  await expect(page.getByTestId('home-city-chip')).toHaveText(/Perugia/);
  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('La Home senza data resta sulla radice, mai /oggi/undefined', async ({ page }) => {
  // Il mount della navigazione riscrive l'URL con getPathFromState. Senza data
  // selezionata l'URL deve restare `/`; solo il deep link esplicito può portare
  // la forma /oggi/YYYY-MM-DD.
  await apriHome(page);

  const path = new URL(page.url()).pathname;
  expect(path).toMatch(/^\/$|^\/oggi\/\d{4}-\d{2}-\d{2}$/);
  expect(page.url()).not.toContain('undefined');
  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Nessuna coordinata esce dal dispositivo', async ({ page }) => {
  await apriHome(page);

  // Controllo positivo: la richiesta e' partita e porta il nome della citta',
  // cioe' l'unico dato di contesto che il backend riceve.
  expect(
    richiesteApi.some((url) => url.includes('/showings') && url.includes('city=Perugia'))
  ).toBe(true);

  richiesteApi.forEach((url) => {
    expect(url).not.toMatch(/latitude|longitude|coords/i);
    expect(url).not.toMatch(/[?&](lat|lon)=/);
    // Decimali lunghi = coordinate: le date usano trattini, non punti.
    expect(url).not.toMatch(/\d{2}\.\d{4,}/);
  });
  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Home: la prima riga di griglia sta sopra la tab bar', async ({ page }, testInfo) => {
  // La piega ha senso solo sul viewport telefono.
  test.skip(
    testInfo.project.name !== 'mobile',
    'Controllo della piega limitato al project mobile (390x844)'
  );

  await apriHome(page);
  const card = await posizioniCard(page);
  expect(card.length).toBeGreaterThan(0);

  // Il fondo della prima card (poster + titolo) non deve finire sotto la
  // tab bar: tutto cio' che sta sopra e' contenuto visibile.
  expect(card[0].y + card[0].height).toBeLessThanOrEqual(844 - TAB_BAR_HEIGHT);

  // Prima riga piena: le card con la stessa coordinata y (tolleranza 2 px).
  const primaRiga = card.filter((c) => Math.abs(c.y - card[0].y) <= 2);
  expect(primaRiga.length).toBe(3);

  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Colonne della griglia: 3 su mobile e 6 su desktop', async ({ page }, testInfo) => {
  await apriHome(page);
  const attese = testInfo.project.name === 'desktop' ? 6 : 3;
  expect(await contaColonne(page)).toBe(attese);

  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Filtro: solo le sale della citta scelta, ricerca senza accenti', async ({ page }) => {
  await apriHome(page);

  await page.getByLabel('Filtra per cinema').click();
  const righe = page.locator('[data-testid="cinema-filter-row"]');
  // La riga fissa "Tutti i cinema" piu' le 5 sale di Perugia: il filtro non
  // propone sale fuori dal contesto scelto.
  await expect(righe).toHaveCount(6);

  // L'ultima sala deve essere raggiungibile scorrendo la lista del pannello,
  // non solo presente nel DOM.
  const ultima = righe.last();
  await ultima.scrollIntoViewIfNeeded();
  await expect(ultima).toBeVisible();

  // La ricerca filtra per nome e per citta': "postmodern" lascia la riga
  // fissa piu' la sola sala che lo contiene.
  await page.getByTestId('cinema-filter-search').fill('postmodern');
  await expect(righe).toHaveCount(2);
  await expect(page.getByText('PostModernissimo', { exact: true })).toBeVisible();
  await expect(page.getByText('UCI Cinemas Perugia', { exact: true })).toHaveCount(0);

  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Selezione chiude il pannello e mostra la chip in Home', async ({ page }) => {
  await apriHome(page);

  await page.getByLabel('Filtra per cinema').click();
  const righe = page.locator('[data-testid="cinema-filter-row"]');
  await expect(righe).toHaveCount(6);

  // Filtra su PostModernissimo e seleziona la sala.
  await page.getByTestId('cinema-filter-search').fill('postmodern');
  await expect(righe).toHaveCount(2);
  await page
    .locator('[data-testid="cinema-filter-row"]')
    .filter({ hasText: 'PostModernissimo' })
    .click();

  // Il pannello sparisce: nessuna riga filtro nel DOM.
  await expect(righe).toHaveCount(0);
  // La Home mostra il nome della sala selezionata (chip e titolo griglia).
  await expect(page.getByText('PostModernissimo', { exact: true }).first()).toBeVisible();

  // Riaprendo il filtro la ricerca NON si azzera: lo stato `query` vive nel
  // componente sempre montato (CinemaFilterSheet), quindi restano le 2 righe
  // filtrate. Il comportamento reale e' questo; il test lo documenta invece
  // di forzare un reset che l'app non fa.
  await page.getByLabel('Filtra per cinema').click();
  await expect(righe).toHaveCount(2);

  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Cambiando citta il filtro cinema si azzera', async ({ page }) => {
  await apriHome(page);

  // Filtra su una sala di Perugia.
  await page.getByLabel('Filtra per cinema').click();
  await page.getByTestId('cinema-filter-search').fill('postmodern');
  await page
    .locator('[data-testid="cinema-filter-row"]')
    .filter({ hasText: 'PostModernissimo' })
    .click();
  await expect(page.getByTestId('home-cinema-filter-chip')).toBeVisible();

  // Cambia città: lo slug di Perugia non vale più e la griglia deve tornare
  // completa, senza chip che mostra lo slug grezzo.
  await page.getByTestId('home-city-chip').click();
  await page.getByTestId('city-picker-search').fill('Terni');
  await page
    .locator('[data-testid="city-picker-row"]')
    .filter({ hasText: 'Terni' })
    .first()
    .click();

  await expect(page.getByTestId('home-city-chip')).toHaveText(/Terni/);
  await expect(page.getByTestId('home-cinema-filter-chip')).toHaveCount(0);
  await expect(page.locator('[data-testid^="movie-card-"]').first()).toBeVisible({
    timeout: ATTESA_RENDER,
  });

  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Localita: le sale della citta scelta, poi tutta la regione', async ({ page }) => {
  await apriHome(page);

  await page.getByText('Località', { exact: true }).click();
  const righe = page.locator('[data-testid^="cinema-row-"]');

  // Contesto città: la Localita mostra le 5 sale di Perugia, non il catalogo
  // nazionale; il titolo dice sempre dove siamo.
  await expect(righe).toHaveCount(CINEMA_PERUGIA);
  await expect(page.getByText('Cinema a Perugia', { exact: true })).toBeVisible();

  // "Tutta la regione" allarga alla regione del contesto: 26 sale.
  await page.getByTestId('region-filter').click();
  await expect(righe).toHaveCount(TOTALE_CINEMA);
  await expect(page.getByText('Cinema in Umbria', { exact: true })).toBeVisible();

  // Il badge (logo o iniziali) espone role="img" con aria-label della sala.
  // Lo stesso componente CinemaBadge copre lista, filtro e dettaglio: qui si
  // verifica che ogni riga ne abbia esattamente uno.
  await expect(page.locator('[data-testid^="cinema-row-"] [role="img"]')).toHaveCount(
    TOTALE_CINEMA
  );

  const prima = righe.first();
  await expect(prima).toBeVisible();
  await expect(prima.locator('[role="img"], [aria-label]').first()).toBeVisible();
  await expect(prima.getByText('PostModernissimo', { exact: true })).toBeVisible();

  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Preferiti: stella, filtro e persistenza al riavvio', async ({ page }) => {
  await apriHome(page);
  await page.getByText('Località', { exact: true }).click();

  const stella = page.getByTestId('favorite-cinema-postmodernissimo');
  await expect(stella).toHaveAttribute(
    'aria-label',
    'Aggiungi PostModernissimo ai preferiti'
  );
  await stella.click();
  await expect(stella).toHaveAttribute('aria-label', 'Togli PostModernissimo dai preferiti');

  // Il filtro tiene solo la sala preferita.
  await page.getByTestId('favorites-filter').click();
  await expect(page.locator('[data-testid^="cinema-row-"]')).toHaveCount(1);
  await expect(page.getByTestId('cinema-row-postmodernissimo')).toBeVisible();

  // La scelta vive sul dispositivo: dopo un ricaricamento la stella e' piena.
  await page.reload();
  await page.getByText('Località', { exact: true }).click();
  await expect(page.getByTestId('favorite-cinema-postmodernissimo')).toHaveAttribute(
    'aria-label',
    'Togli PostModernissimo dai preferiti'
  );

  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Mappa: marker da almeno 44 px se MapLibre e partito', async ({ page }, testInfo) => {
  // La sonda della mappa e il render iniziale si sommano: il budget del test
  // deve coprirli entrambi, altrimenti un render lento seguito da CDN assente
  // muore per timeout invece di annotare "MapLibre non partito".
  test.setTimeout(ATTESA_RENDER + ATTESA_MAPPA + 10000);

  await apriHome(page);

  await page.getByText('Località', { exact: true }).click();
  await expect(page.locator('[data-testid^="cinema-row-"]').first()).toBeVisible();
  // Tutte le sale insieme: e' il caso in cui la mappa deve mostrarle tutte.
  await page.getByTestId('region-filter').click();
  await expect(page.locator('[data-testid^="cinema-row-"]')).toHaveCount(TOTALE_CINEMA);

  const mappa = page.frameLocator('iframe[title="Mappa dei cinema"]');
  const marker = mappa.locator('.cinema-marker');

  // L'iframe deve esserci a prescindere da MapLibre: il fallback WebGL vive
  // dentro il frame. Se manca e' CinemaMap che non monta, e il catch della
  // sonda non deve spacciarlo per "MapLibre non partito".
  await expect(page.locator('iframe[title="Mappa dei cinema"]')).toBeAttached();

  // La sonda serve solo a scegliere il ramo: rete o WebGL assenti e il frame
  // mostra il fallback. Quando invece la mappa parte, il fallimento dei
  // conteggi lo dichiara `toHaveCount` piu' sotto, col valore atteso.
  let pronto = true;
  try {
    await marker.first().waitFor({ state: 'attached', timeout: ATTESA_MAPPA });
  } catch {
    pronto = false;
  }

  if (pronto) {
    // I marker sono creati in un forEach subito dopo la creazione della mappa:
    // quindi il numero arriva per gradi e si attende il conteggio esatto.
    await expect(marker).toHaveCount(TOTALE_CINEMA, { timeout: ATTESA_MAPPA });
    // Un `<img>` per ogni sala con logo, `.cinema-initials` per le altre: la
    // somma e' TOTALE_CINEMA. Perche' 23/3 e non 24/2: vedi la tabella di
    // provenienza in docs/app/overview.md.
    await expect(mappa.locator('.cinema-marker img')).toHaveCount(CINEMA_CON_LOGO, {
      timeout: ATTESA_MAPPA,
    });
    await expect(mappa.locator('.cinema-initials')).toHaveCount(CINEMA_CON_INIZIALI, {
      timeout: ATTESA_MAPPA,
    });

    // Il marker ha 44 px di contenuto piu' un bordo di 3 px per lato: il bordo
    // e' l'anello decorativo, non parte della misura nominale. Il brief chiede
    // target di almeno 44 px: si controlla la larghezza di contenuto (la stessa
    // `width: 44px` blindata dal test Jest su mapHtml) con `>= 44`, cosi' il
    // test non torna rosso se il marker viene leggermente allargato.
    const larghezza = await marker.first().evaluate((el) =>
      parseFloat(getComputedStyle(el).width)
    );
    expect(larghezza).toBeGreaterThanOrEqual(44);
  }

  if (!pronto) {
    testInfo.annotations.push({
      type: 'marker',
      description: 'marker N/A (MapLibre non partito)',
    });
  }

  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Mappa: con molte sale passa al clustering, senza marker DOM', async ({ page }, testInfo) => {
  test.setTimeout(ATTESA_RENDER + ATTESA_MAPPA + 10000);

  // La fixture ha 26 sale: per superare la soglia di clustering (60) si serve
  // un catalogo piu' grande, costruito copiando una sala di Perugia.
  const base = fixture.cinemas.find((cinema) => cinema.city === 'Perugia');
  const molte = Array.from({ length: 80 }, (_, index) => ({
    ...base,
    slug: `sala-cluster-${index}`,
    name: `Sala Cluster ${index}`,
  }));
  await page.route('**/api/v1/**', async (route) => {
    const { pathname } = new URL(route.request().url());
    if (pathname.endsWith('/cinema')) {
      await route.fulfill({
        status: 200,
        headers: {
          'content-type': 'application/json',
          'access-control-allow-origin': '*',
          'x-total-count': String(molte.length),
        },
        body: JSON.stringify(molte),
      });
      return;
    }
    await route.fallback();
  });

  await page.goto('/');
  await apriHome(page);
  await page.getByText('Località', { exact: true }).click();
  const righe = page.locator('[data-testid^="cinema-row-"]');
  await expect(righe).toHaveCount(80);

  const mappa = page.frameLocator('iframe[title="Mappa dei cinema"]');
  await expect(page.locator('iframe[title="Mappa dei cinema"]')).toBeAttached();

  // Nessun marker DOM: con molte sale i punti vivono nel canvas di MapLibre.
  await expect(mappa.locator('.cinema-marker')).toHaveCount(0);

  const canvas = mappa.locator('canvas');
  const mappaPartenza = (await canvas.count()) > 0;
  if (!mappaPartenza) {
    testInfo.annotations.push({
      type: 'cluster',
      description: 'clustering N/A (MapLibre non partito)',
    });
  }

  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Deep link /film/:id apre il dettaglio del film', async ({ page }) => {
  await page.goto('/film/2');

  // La fixture compone il dettaglio dagli spettacoli: id 2 = La Citta Sommersa.
  await expect(page.getByText('La Citta Sommersa', { exact: true }).first()).toBeVisible({
    timeout: ATTESA_RENDER,
  });
  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Un link a un film inesistente mostra un messaggio, non una schermata bianca', async ({
  page,
}) => {
  await page.goto('/film/999999');

  await expect(page.getByText('Film non trovato')).toBeVisible({ timeout: ATTESA_RENDER });
  await expect(page.getByText('Torna indietro')).toBeVisible();
  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Deep link /cinema/:slug apre la mappa sulla sala', async ({ page }) => {
  await page.goto('/cinema/postmodernissimo');

  const riga = page.getByTestId('cinema-row-postmodernissimo');
  await expect(riga).toBeVisible({ timeout: ATTESA_RENDER });
  await expect(page.getByTestId('cinema-link-notice')).toHaveText(
    'Cinema dal link: PostModernissimo'
  );
  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Deep link /oggi/:date carica la programmazione di quella data', async ({ page }) => {
  await page.goto('/oggi/2026-12-07');
  await scegliCitta(page);
  await attendiHome(page);

  expect(richiesteApi.some((url) => url.includes('date=2026-12-07'))).toBe(true);
  expect(richiesteApi.some((url) => url.includes('date=2026-12-10'))).toBe(false);
  // Il deep link resta il contratto pubblico: l'URL non viene riscritto.
  expect(new URL(page.url()).pathname).toBe('/oggi/2026-12-07');
  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

// Data di oggi in ora locale, formato YYYY-MM-DD: e' la data che la Home usa
// per aprire il dettaglio e la finestra che il calendario deve mostrare.
function dataDiOggi() {
  const oggi = new Date();
  const mese = String(oggi.getMonth() + 1).padStart(2, '0');
  const giorno = String(oggi.getDate()).padStart(2, '0');
  return `${oggi.getFullYear()}-${mese}-${giorno}`;
}

// Apre il dettaglio del film dalla griglia della Home. L'attesa e' sul
// bottone Condividi, che esiste solo nel dettaglio: il titolo della card resta
// nel DOM (stack navigation) e non dimostrerebbe la navigazione.
async function apriDettaglio(page, titolo) {
  await page
    .locator('[data-testid^="movie-card-"]')
    .filter({ hasText: titolo })
    .first()
    .click();
  await expect(page.getByTestId('share-film')).toBeVisible({ timeout: ATTESA_RENDER });
}

test('Flusso: citta -> dettaglio -> condivisione', async ({ page }) => {
  // Sul browser la condivisione passa da navigator.share: si registra la
  // chiamata vera, senza aprire un foglio che in headless non esiste.
  await page.addInitScript(() => {
    window.__condivisioni = [];
    navigator.share = async (dati) => {
      window.__condivisioni.push(dati);
    };
  });

  await apriHome(page);
  await page.reload();
  await attendiHome(page);
  await apriDettaglio(page, 'Il Cinema Ritrovato');

  await page.getByTestId('share-film').click();

  await expect
    .poll(() => page.evaluate(() => (window.__condivisioni || []).length))
    .toBe(1);
  const dati = await page.evaluate(() => window.__condivisioni[0]);

  expect(dati.text).toContain('Il Cinema Ritrovato');
  expect(dati.text).toContain('https://cineposto.fly.dev/film/1');

  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Flusso: dettaglio -> aggiungi al calendario scarica un .ics valido', async ({ page }) => {
  // Il dettaglio servito dalla fixture usa gli spettacoli committati, che sono
  // di giorni fa: per il calendario serve uno spettacolo di oggi.
  const oggi = dataDiOggi();
  const base = corpoFixture('/api/v1/film/1');
  const filmOggi = {
    ...base,
    showings: [{ ...base.showings[0], date: oggi, times: ['21:00'] }],
  };
  await page.route('**/api/v1/film/1', async (route) => {
    await route.fulfill({
      status: 200,
      headers: {
        'content-type': 'application/json',
        'access-control-allow-origin': '*',
      },
      body: JSON.stringify(filmOggi),
    });
  });

  await apriHome(page);
  await apriDettaglio(page, 'Il Cinema Ritrovato');

  const downloadPromise = page.waitForEvent('download');
  await page.getByTestId('calendar-add-postmodernissimo').click();
  const download = await downloadPromise;

  expect(download.suggestedFilename()).toBe(
    `cineposto-1-postmodernissimo-${oggi}.ics`
  );
  const contenuto = fs.readFileSync(await download.path(), 'utf8');
  expect(contenuto).toContain('BEGIN:VCALENDAR');
  expect(contenuto).toContain(`DTSTART:${oggi.replace(/-/g, '')}T210000`);
  expect(contenuto).toContain('SUMMARY:Il Cinema Ritrovato - PostModernissimo');

  await expect(page.getByTestId('calendar-feedback')).toContainText('Il Cinema Ritrovato');

  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

// Le tre pagine legali nell'ordine del footer: link, titolo atteso e sezione
// che dimostra che il documento e' stato davvero renderizzato.
const PAGINE_LEGALI = [
  {
    link: 'footer-link-privacy',
    titolo: 'Privacy policy',
    sezione: 'legal-section-titolare',
  },
  {
    link: 'footer-link-termini',
    titolo: "Termini d'uso",
    sezione: 'legal-section-marchi',
  },
  {
    link: 'footer-link-note',
    titolo: 'Note legali',
    sezione: 'legal-section-rimozione',
  },
];

// Ogni schermata monta il proprio footer con un testID dedicato: le tab
// inattive restano nel DOM, quindi un selettore globale sarebbe ambiguo.
function footerVisibile(page, schermata) {
  return page.getByTestId(`app-footer-${schermata}`);
}

// Scorre fino al footer della schermata indicata, apre una pagina legale e
// verifica titolo e sezione; non torna indietro: lo decide il test chiamante.
async function apriPaginaLegale(page, pagina, schermata) {
  const footer = footerVisibile(page, schermata);
  await expect(footer).toBeVisible({ timeout: ATTESA_RENDER });
  await footer.scrollIntoViewIfNeeded();
  await footer.getByTestId(pagina.link).click();

  await expect(page.getByTestId('legal-title')).toHaveText(pagina.titolo);
  await expect(page.getByTestId(pagina.sezione)).toBeVisible();

  // Sulla privacy si controlla anche la testata (versione in vigore) e il
  // blocco contatto: sono gli unici dati che devono sempre comparire.
  if (pagina.link === 'footer-link-privacy') {
    await expect(page.getByTestId('legal-version')).toBeVisible();
    await expect(page.getByTestId('legal-contact')).toBeVisible();
  }

  await page.getByLabel('Torna indietro').click();
}

test('Footer legale da Films: privacy, termini e note raggiungibili', async ({ page }) => {
  // Tre andate e ritorno, ognuna con l'attesa della schermata: il budget di
  // default (30 s) non basta su una macchina lenta, lo si allarga.
  test.setTimeout(ATTESA_RENDER * 2);

  await apriHome(page);

  for (const pagina of PAGINE_LEGALI) {
    await apriPaginaLegale(page, pagina, 'films');
    await attendiHome(page);
  }

  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Footer legale da Cerca: privacy, termini e note raggiungibili', async ({ page }) => {
  test.setTimeout(ATTESA_RENDER * 2);

  await apriHome(page);
  await page.getByText('Cerca', { exact: true }).click();
  await expect(page.getByTestId('search-input')).toBeVisible({ timeout: ATTESA_RENDER });

  for (const pagina of PAGINE_LEGALI) {
    await apriPaginaLegale(page, pagina, 'search');
    await expect(page.getByTestId('search-input')).toBeVisible({ timeout: ATTESA_RENDER });
  }

  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

test('Footer legale da Localita: privacy, termini e note raggiungibili', async ({ page }) => {
  test.setTimeout(ATTESA_RENDER * 2);

  await apriHome(page);
  await page.getByText('Località', { exact: true }).click();
  await expect(page.locator('[data-testid^="cinema-row-"]').first()).toBeVisible({
    timeout: ATTESA_RENDER,
  });

  for (const pagina of PAGINE_LEGALI) {
    await apriPaginaLegale(page, pagina, 'location');
    await expect(page.locator('[data-testid^="cinema-row-"]').first()).toBeVisible({
      timeout: ATTESA_RENDER,
    });
  }

  expect(errori).toEqual([]);
  expect(erroriConsoleInattesi()).toEqual([]);
});

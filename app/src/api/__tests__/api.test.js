// Test del client HTTP: le liste paginano da sole leggendo X-Total-Count, cosi'
// la schermata riceve sempre la lista completa senza saperlo; inoltre nessuna
// richiesta porta coordinate: la posizione si risolve sul dispositivo.
import AsyncStorage from '@react-native-async-storage/async-storage';
import {
  addFavoriteCinema,
  getCinemaBySlug,
  getCinemaShowings,
  getCinemas,
  getDatasetInfo,
  getFavoriteCinemas,
  getFilmById,
  getFilmsToday,
  getShowings,
  getShowingsToday,
  removeFavoriteCinema,
  searchFilms,
  toggleFavoriteCinema,
} from '../api';
import { API_BASE } from '../../constants/config';

// Righe finte con id progressivo: l'indice nell'array coincide col numero.
const makeRows = (start, count) =>
  Array.from({ length: count }, (_, i) => ({ film: { id: `film-${start + i}` } }));

// Risposta finta con header X-Total-Count; null/assente per il caso "manca".
const okResponse = (body, totalCount) => ({
  ok: true,
  json: async () => body,
  headers: {
    get: (name) => (name === 'X-Total-Count' ? totalCount : null),
  },
});

beforeEach(async () => {
  global.fetch = jest.fn();
  await AsyncStorage.clear();
});

test('scarica tutte le pagine e restituisce la lista completa', async () => {
  global.fetch
    .mockResolvedValueOnce(okResponse(makeRows(0, 500), '900'))
    .mockResolvedValueOnce(okResponse(makeRows(500, 400), '900'));

  const showings = await getShowings();

  expect(showings).toHaveLength(900);
  expect(showings[850].film.id).toBe('film-850');
  expect(global.fetch).toHaveBeenCalledTimes(2);
  expect(global.fetch.mock.calls[0][0]).toBe(`${API_BASE}/showings`);
  expect(global.fetch.mock.calls[1][0]).toContain('offset=500');
});

test('con X-Total-Count assente tiene la sola prima pagina', async () => {
  global.fetch.mockResolvedValueOnce(okResponse(makeRows(0, 3), null));

  const showings = await getShowings({ date: '2026-12-10' });

  expect(showings).toEqual(makeRows(0, 3));
  expect(global.fetch).toHaveBeenCalledTimes(1);
});

test('con X-Total-Count non numerico tiene la sola prima pagina', async () => {
  global.fetch.mockResolvedValueOnce(okResponse(makeRows(0, 3), 'tanti'));

  const showings = await getShowings();

  expect(showings).toEqual(makeRows(0, 3));
  expect(global.fetch).toHaveBeenCalledTimes(1);
});

test('una pagina non ok fa fallire con il messaggio esistente', async () => {
  global.fetch
    .mockResolvedValueOnce(okResponse(makeRows(0, 2), '5'))
    .mockResolvedValueOnce({ ok: false, json: async () => [] });

  await expect(getShowings()).rejects.toThrow('Errore nel caricamento spettacoli');
});

test('la lista cinema pagina: 250 + 150 = 400 con offset 250', async () => {
  global.fetch
    .mockResolvedValueOnce(okResponse(makeRows(0, 250), '400'))
    .mockResolvedValueOnce(okResponse(makeRows(250, 150), '400'));

  const cinemas = await getCinemas();

  expect(cinemas).toHaveLength(400);
  expect(cinemas[399].film.id).toBe('film-399');
  expect(global.fetch).toHaveBeenCalledTimes(2);
  expect(global.fetch.mock.calls[0][0]).toBe(`${API_BASE}/cinema`);
  expect(global.fetch.mock.calls[1][0]).toContain('offset=250');
});

test('senza X-Total-Count la lista cinema tiene la prima pagina', async () => {
  global.fetch.mockResolvedValueOnce(okResponse(makeRows(0, 200), null));

  const cinemas = await getCinemas();

  expect(cinemas).toHaveLength(200);
  expect(global.fetch).toHaveBeenCalledTimes(1);
});

test('gli spettacoli si filtrano con città e regione, non con la posizione', async () => {
  global.fetch.mockResolvedValueOnce(okResponse([], null));

  await getShowings({ date: '2026-12-10', city: 'Perugia', region: 'Umbria' });

  const url = global.fetch.mock.calls[0][0];
  expect(url).toContain('city=Perugia');
  expect(url).toContain('region=Umbria');
  expect(url).not.toMatch(/lat|lon/i);
});

test('nessuna richiesta del client contiene coordinate', async () => {
  // Tutte le funzioni che parlano col backend, con filtri di contesto.
  global.fetch.mockResolvedValue(okResponse([], null));

  await getFilmsToday();
  await searchFilms('perugia');
  await getFilmById(42);
  await getCinemas();
  await getCinemaBySlug('postmodernissimo');
  await getCinemaShowings('postmodernissimo', '2026-12-10', '2026-12-11');
  await getShowingsToday();
  await getShowings({ date: '2026-12-10', city: 'Perugia' });
  await getShowings({ date_from: '2026-12-10', date_to: '2026-12-11', region: 'Umbria' });
  await getDatasetInfo();

  const urls = global.fetch.mock.calls.map(([url]) => url);
  expect(urls.length).toBe(10);
  urls.forEach((url) => {
    expect(url).not.toMatch(/latitude|longitude|coords/i);
    expect(url).not.toMatch(/[?&](lat|lon)=/);
    // Decimali lunghi = coordinate. Le date hanno trattini, non punti.
    expect(url).not.toMatch(/\d{2}\.\d{4,}/);
  });
});

test('un 404 del dettaglio film resta «Film non trovato»', async () => {
  global.fetch.mockResolvedValueOnce({ ok: false, status: 404 });
  await expect(getFilmById(999)).rejects.toThrow('Film non trovato');
});

test('un 500 del dettaglio film diventa un errore di rete, non un 404', async () => {
  global.fetch.mockResolvedValueOnce({ ok: false, status: 500 });
  await expect(getFilmById(42)).rejects.toThrow('Errore nel caricamento del film');
});

describe('preferiti cinema', () => {
  test('aggiunta e rimozione persistono nello storage dedicato', async () => {
    expect(await getFavoriteCinemas()).toEqual([]);

    await addFavoriteCinema('postmodernissimo');
    await addFavoriteCinema('uci-perugia');
    expect(await getFavoriteCinemas()).toEqual([
      'postmodernissimo',
      'uci-perugia',
    ]);

    await removeFavoriteCinema('postmodernissimo');
    expect(await getFavoriteCinemas()).toEqual(['uci-perugia']);
  });

  test('aggiungere due volte la stessa sala non crea doppioni', async () => {
    await addFavoriteCinema('cinema-zenith');
    const added = await addFavoriteCinema('cinema-zenith');

    expect(added).toBe(false);
    expect(await getFavoriteCinemas()).toEqual(['cinema-zenith']);
  });

  test('il toggle restituisce lo stato dopo il cambio', async () => {
    expect(await toggleFavoriteCinema('cinema-melies')).toBe(true);
    expect(await getFavoriteCinemas()).toEqual(['cinema-melies']);

    expect(await toggleFavoriteCinema('cinema-melies')).toBe(false);
    expect(await getFavoriteCinemas()).toEqual([]);
  });

  test('uno storage corrotto vale "nessun preferito"', async () => {
    await AsyncStorage.setItem('@cineposto_favorite_cinemas', '{rotto');
    expect(await getFavoriteCinemas()).toEqual([]);
  });
});

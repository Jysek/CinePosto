// Test del client HTTP: getShowings pagina da solo leggendo X-Total-Count,
// cosi' la schermata riceve sempre la lista completa senza saperlo.
import { getShowings } from '../api';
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

beforeEach(() => {
  global.fetch = jest.fn();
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

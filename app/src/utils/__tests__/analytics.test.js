// Comportamento di trackEvent: quattro eventi ammessi, payload ripulito e
// nessun errore quando l'analisi è spenta o il fornitore è rotto.
import {
  ALLOWED_PROP_KEYS,
  ANALYTICS_EVENTS,
  sanitizeProps,
  trackEvent,
} from '../analytics';

const makeSink = () => ({ track: jest.fn() });

afterEach(() => {
  delete globalThis.cinepostoAnalytics;
  jest.restoreAllMocks();
});

test('espone i quattro eventi del ciclo, congelati', () => {
  expect(Object.isFrozen(ANALYTICS_EVENTS)).toBe(true);
  expect(Object.values(ANALYTICS_EVENTS)).toEqual([
    'film_open',
    'buy_click',
    'share',
    'city_change',
  ]);
  expect(ALLOWED_PROP_KEYS).toEqual(['filmId', 'cinemaSlug', 'city', 'region']);
});

test('ogni evento ammesso arriva al sink con il nome giusto', () => {
  const sink = makeSink();
  globalThis.cinepostoAnalytics = sink;

  Object.values(ANALYTICS_EVENTS).forEach((name) => {
    expect(trackEvent(name, { filmId: 7 })).toBe(true);
    expect(sink.track).toHaveBeenLastCalledWith(name, { filmId: 7 });
  });

  expect(sink.track).toHaveBeenCalledTimes(4);
});

test('scarta le chiavi non ammesse e tiene solo i dati pubblici', () => {
  const sink = makeSink();
  globalThis.cinepostoAnalytics = sink;

  trackEvent('film_open', {
    filmId: 42,
    cinemaSlug: 'postmodernissimo',
    city: 'Perugia',
    region: 'Umbria',
    email: 'persona@example.com',
    ip: '192.168.1.1',
    name: 'Andrea',
  });

  expect(sink.track).toHaveBeenCalledWith('film_open', {
    filmId: 42,
    cinemaSlug: 'postmodernissimo',
    city: 'Perugia',
    region: 'Umbria',
  });
});

test('tiene solo stringhe e numeri non vuoti', () => {
  expect(
    sanitizeProps({
      filmId: ['42'],
      cinemaSlug: { slug: 'postmodernissimo' },
      city: '   ',
      region: '',
      extra: 'scartata',
    })
  ).toEqual({});

  expect(sanitizeProps({ filmId: 42, city: 'Perugia' })).toEqual({
    filmId: 42,
    city: 'Perugia',
  });
});

test('senza sink torna false e non lancia', () => {
  delete globalThis.cinepostoAnalytics;

  expect(() => trackEvent('share', { filmId: 1 })).not.toThrow();
  expect(trackEvent('share', { filmId: 1 })).toBe(false);
});

test('un sink che lancia torna false, avvisa e non propaga', () => {
  const warn = jest.spyOn(console, 'warn').mockImplementation(() => {});
  globalThis.cinepostoAnalytics = {
    track: jest.fn(() => {
      throw new Error('fornitore rotto');
    }),
  };

  expect(trackEvent('buy_click', { filmId: 1 })).toBe(false);
  expect(warn).toHaveBeenCalled();
});

test('un nome evento sconosciuto non chiama il sink', () => {
  const sink = makeSink();
  globalThis.cinepostoAnalytics = sink;

  expect(trackEvent('page_view', { filmId: 1 })).toBe(false);
  expect(sink.track).not.toHaveBeenCalled();
});

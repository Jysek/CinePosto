// Comportamento del contesto città: elenco del catalogo, filtro dell'API,
// centro della mappa e lettura dello scope salvato.
import {
  EMPTY_SCOPE,
  cinemasInScope,
  hasScope,
  listCities,
  parseScope,
  scopeCenter,
  scopeFilters,
  scopeLabel,
} from '../cities';

const CINEMAS = [
  { slug: 'postmodernissimo', city: 'Perugia', region: 'Umbria', lat: 43.1129, lon: 12.3933 },
  { slug: 'uci-perugia', city: 'Perugia', region: 'Umbria', lat: 43.1, lon: 12.4 },
  { slug: 'the-space-terni', city: 'Terni', region: 'Umbria', lat: 42.5636, lon: 12.6427 },
  { slug: 'cinema-roma', city: 'Roma', region: 'Lazio', lat: 41.9, lon: 12.5 },
  { slug: 'senza-citta', region: 'Umbria', lat: 43, lon: 12 },
];

describe('listCities', () => {
  test('raggruppa per città e conta le sale', () => {
    expect(listCities(CINEMAS)).toEqual([
      { city: 'Roma', region: 'Lazio', count: 1 },
      { city: 'Perugia', region: 'Umbria', count: 2 },
      { city: 'Terni', region: 'Umbria', count: 1 },
    ]);
  });

  test('ignora le sale senza città', () => {
    const cities = listCities(CINEMAS).map((entry) => entry.city);
    expect(cities).not.toContain('senza-citta');
  });

  test('con catalogo vuoto restituisce una lista vuota', () => {
    expect(listCities([])).toEqual([]);
    expect(listCities()).toEqual([]);
  });
});

describe('parseScope', () => {
  test('legge una città salvata', () => {
    expect(parseScope('{"city":"Perugia","region":"Umbria"}')).toEqual({
      city: 'Perugia',
      region: 'Umbria',
    });
  });

  test('legge una regione senza città', () => {
    expect(parseScope('{"city":null,"region":"Umbria"}')).toEqual({
      city: null,
      region: 'Umbria',
    });
  });

  test('un JSON rotto o una forma inattesa valgono "non scelta"', () => {
    expect(parseScope('{non json')).toEqual(EMPTY_SCOPE);
    expect(parseScope('null')).toEqual(EMPTY_SCOPE);
    expect(parseScope('[]')).toEqual(EMPTY_SCOPE);
    expect(parseScope('{"city":"","region":null}')).toEqual(EMPTY_SCOPE);
    expect(parseScope(null)).toEqual(EMPTY_SCOPE);
  });
});

describe('scopeFilters', () => {
  test('con una città manda solo la città', () => {
    expect(scopeFilters({ city: 'Perugia', region: 'Umbria' })).toEqual({
      city: 'Perugia',
    });
  });

  test('con una regione manda solo la regione', () => {
    expect(scopeFilters({ city: null, region: 'Umbria' })).toEqual({
      region: 'Umbria',
    });
  });

  test('senza scope non manda filtri', () => {
    expect(scopeFilters(EMPTY_SCOPE)).toEqual({});
  });

  test('non contiene mai coordinate', () => {
    const filters = scopeFilters({ city: 'Perugia', region: 'Umbria' });
    expect(Object.keys(filters).sort()).toEqual(['city']);
  });
});

describe('cinemasInScope', () => {
  test('con una città tiene solo le sale di quella città', () => {
    const scoped = cinemasInScope(CINEMAS, { city: 'Perugia', region: 'Umbria' });
    expect(scoped.map((cinema) => cinema.slug)).toEqual([
      'postmodernissimo',
      'uci-perugia',
    ]);
  });

  test('con una regione tiene tutte le sale della regione', () => {
    const scoped = cinemasInScope(CINEMAS, { city: null, region: 'Umbria' });
    expect(scoped.map((cinema) => cinema.slug)).toEqual([
      'postmodernissimo',
      'uci-perugia',
      'the-space-terni',
      'senza-citta',
    ]);
  });

  test('senza scope non restituisce sale', () => {
    expect(cinemasInScope(CINEMAS, EMPTY_SCOPE)).toEqual([]);
  });
});

describe('scopeCenter', () => {
  test('media le coordinate delle sale dell ambito', () => {
    const center = scopeCenter(cinemasInScope(CINEMAS, { city: 'Perugia', region: 'Umbria' }));
    expect(center.lat).toBeCloseTo(43.10645, 4);
    expect(center.lon).toBeCloseTo(12.39665, 4);
  });

  test('senza coordinate valide restituisce null', () => {
    expect(scopeCenter([])).toBeNull();
    expect(scopeCenter([{ slug: 'x' }])).toBeNull();
  });
});

describe('hasScope e scopeLabel', () => {
  test('lo scope esiste solo con città o regione', () => {
    expect(hasScope(EMPTY_SCOPE)).toBe(false);
    expect(hasScope({ city: 'Perugia', region: null })).toBe(true);
    expect(hasScope({ city: null, region: 'Umbria' })).toBe(true);
  });

  test('l etichetta nomina la città, o la regione quando è tutta la regione', () => {
    expect(scopeLabel({ city: 'Perugia', region: 'Umbria' })).toBe('Perugia');
    expect(scopeLabel({ city: null, region: 'Umbria' })).toBe('Umbria');
    expect(scopeLabel(EMPTY_SCOPE)).toBe('');
  });
});

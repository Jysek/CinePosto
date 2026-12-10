// La città più vicina si sceglie sul dispositivo: coordinate di Perugia e
// Terni, catalogo con le due città, e nessuna coordinata in uscita.
import { haversineKm, nearestCity } from '../nearestCity';

const CINEMAS = [
  { slug: 'postmodernissimo', city: 'Perugia', region: 'Umbria', lat: 43.1129, lon: 12.3933 },
  { slug: 'the-space-terni', city: 'Terni', region: 'Umbria', lat: 42.5636, lon: 12.6427 },
  { slug: 'senza-coordinate', city: 'Assisi', region: 'Umbria' },
];

describe('nearestCity', () => {
  test('con coordinate di Perugia sceglie Perugia', () => {
    const result = nearestCity(CINEMAS, { latitude: 43.1107, longitude: 12.3908 });
    expect(result.city).toBe('Perugia');
    expect(result.region).toBe('Umbria');
    expect(result.distanceKm).toBeLessThan(2);
  });

  test('con coordinate di Terni sceglie Terni', () => {
    const result = nearestCity(CINEMAS, { latitude: 42.5636, longitude: 12.6427 });
    expect(result.city).toBe('Terni');
    expect(result.distanceKm).toBeLessThan(0.001);
  });

  test('restituisce solo città, regione e distanza: nessuna coordinata', () => {
    const result = nearestCity(CINEMAS, { latitude: 43.1, longitude: 12.4 });
    expect(Object.keys(result).sort()).toEqual(['city', 'distanceKm', 'region']);
  });

  test('con coordinate non valide restituisce null', () => {
    expect(nearestCity(CINEMAS, null)).toBeNull();
    expect(nearestCity(CINEMAS, { latitude: 'x', longitude: 12 })).toBeNull();
  });

  test('ignora le sale senza coordinate', () => {
    const result = nearestCity(
      [{ slug: 'senza', city: 'Assisi', region: 'Umbria' }],
      { latitude: 43.1, longitude: 12.4 }
    );
    expect(result).toBeNull();
  });
});

describe('haversineKm', () => {
  test('la distanza tra Perugia e Terni è di circa 60 km', () => {
    const km = haversineKm(
      { latitude: 43.1129, longitude: 12.3933 },
      { latitude: 42.5636, longitude: 12.6427 }
    );
    expect(km).toBeGreaterThan(55);
    expect(km).toBeLessThan(65);
  });
});

// Test dell'HTML della mappa generato da buildMapHtml. Blindano la geometria
// compatta del ciclo (marker 36 px, iniziali 12 px, popup 10 px, offset 20)
// insieme ai vincoli del brief: fallback senza WebGL e MapLibre pinnato.
import buildMapHtml from '../mapHtml';

// Due cinema finti con la forma attesa da buildMapHtml: la stessa dei dati
// dell'API, senza logo (logoDataUri null) per esercitare il ramo delle iniziali.
const CINEMAS = [
  {
    slug: 'postmodernissimo',
    name: 'PostModernissimo',
    address: 'Via Del PostModernissimo 1, Perugia',
    color: '#e63946',
    logoDataUri: null,
    coords: { latitude: 43.105, longitude: 12.36 },
  },
  {
    slug: 'cinema-zenith',
    name: 'Cinema Zenith',
    address: 'Via Zenith 2, Perugia',
    color: '#1d3557',
    logoDataUri: null,
    coords: { latitude: 43.09, longitude: 12.4 },
  },
];

// Cinema con un logo: il marker deve produrre un <img> con il data URI.
const CINEMA_WITH_LOGO = {
  slug: 'cinema-esperia',
  name: 'Cinema Esperia',
  address: 'Via Esperia 3, Todi',
  color: '#2a9d8f',
  logoDataUri: 'data:image/png;base64,AAAA',
  coords: { latitude: 42.78, longitude: 12.4 },
};

describe('buildMapHtml', () => {
  const html = buildMapHtml(CINEMAS);

  test('disegna i marker a 36 px con le iniziali a 12 px', () => {
    expect(html).toContain('width: 36px');
    expect(html).toContain('font-size: 12px');
  });

  test('compatta il popup a 10 px e lo avvicina al marker con offset 20', () => {
    expect(html).toContain('padding: 10px');
    expect(html).toContain('offset: 20');
  });

  test('mantiene il fallback quando WebGL non e\' disponibile', () => {
    expect(html).toContain('Mappa non disponibile');
  });

  test('mantiene la versione pinnata di MapLibre', () => {
    expect(html).toContain('maplibre-gl@5.24.0');
  });

  test('un cinema con logo produce un <img> con il data URI', () => {
    const withLogo = buildMapHtml([CINEMA_WITH_LOGO]);
    // Il valore serializzato nei marker e' l'unica parte che dipende
    // dall'input: se `logo: c.logoDataUri` sparisse, il test cadrebbe. Le
    // stringhe del template (createElement, img.src) resterebbero vere comunque.
    expect(withLogo).toContain('"logo":"data:image/png;base64,AAAA"');
    expect(withLogo).not.toContain('"logo":null');
  });

  test('un cinema con logoDataUri null resta nel ramo delle iniziali', () => {
    const withoutLogo = buildMapHtml([CINEMAS[0]]);
    // Con logo null il marker serializza null e il codice sceglie .cinema-initials.
    expect(withoutLogo).toContain('"logo":null');
    expect(withoutLogo).not.toContain('data:image');
  });
});

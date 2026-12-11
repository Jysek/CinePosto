// Test dell'HTML della mappa generato da buildMapHtml. Blindano la geometria
// (marker 44 px, iniziali 13 px, popup 10 px, offset 20) insieme ai vincoli
// del brief: target tattili almeno 44 px, fallback senza WebGL e MapLibre
// pinnato.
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

  test('disegna i marker a 44 px con le iniziali a 13 px', () => {
    // Il selettore e' esplicito: un `width: 44px` generico esiste gia' nel
    // fallback senza WebGL e non dimostrerebbe la misura del marker.
    expect(html).toMatch(/\.cinema-marker \{\s*width: 44px;\s*height: 44px;/);
    expect(html).toContain('font-size: 13px');
  });

  test('tiene ogni target interattivo della mappa ad almeno 44 px di diametro', () => {
    // Cluster e punti del ramo GeoJSON vivono nel canvas: la loro unica
    // geometria verificabile è quella iniettata nell'HTML. Il raggio minimo
    // dei cluster e dei punti deve valere 22 px, cioè 44 px di diametro.
    expect(html).toContain('var CLUSTER_MIN_PX = 22;');
    expect(html).toContain('var POINT_RADIUS = 22;');

    const clustering = buildMapHtml(
      Array.from({ length: 120 }, (_, index) => ({
        ...CINEMAS[0],
        slug: `cinema-cluster-${index}`,
      }))
    );
    expect(clustering).toContain('var CLUSTER_MIN_PX = 22;');
    expect(clustering).toContain('var POINT_RADIUS = 22;');
  });

  test('usa lo stile scuro della mappa, coerente col tema', () => {
    expect(html).toContain('https://tiles.openfreemap.org/styles/dark');
    expect(html).not.toContain('styles/liberty');
  });

  test('compatta il popup a 10 px e lo avvicina al marker con offset 20', () => {
    expect(html).toContain('padding: 10px');
    expect(html).toContain('offset: 20');
  });

  test('mantiene il fallback quando WebGL non e\' disponibile', () => {
    expect(html).toContain('Mappa non disponibile');
    expect(html).toContain('.map-fallback-icon');
    expect(html).not.toContain('⚠');
  });

  test('le iniziali dei marker sono scure su fondo bianco', () => {
    expect(html).toContain('background: #ffffff');
    expect(html).toContain('color: #0B0B0D');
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

  test('con molte sale attiva il clustering nativo, senza nodi DOM', () => {
    const many = Array.from({ length: 120 }, (_, index) => ({
      ...CINEMAS[0],
      slug: `cinema-${index}`,
      name: `Cinema ${index}`,
      coords: { latitude: 43 + index * 0.01, longitude: 12 + index * 0.01 },
    }));

    const html = buildMapHtml(many);

    expect(html).toContain('CLUSTERED = true');
    expect(html).toContain('cluster: true');
    expect(html).toContain('addSource');
  });

  test('il conteggio dei cluster usa un font che OpenFreeMap ospita', () => {
    // MapLibre, quando il layer symbol non dichiara text-font, chiede
    // «Open Sans Regular», che lo stile OpenFreeMap `dark` non ospita: il
    // numero dentro i cluster non viene disegnato. Il layer deve quindi
    // dichiarare il font che quello stile serve, «Noto Sans Regular».
    const many = Array.from({ length: 120 }, (_, index) => ({
      ...CINEMAS[0],
      slug: `cinema-cluster-font-${index}`,
      coords: { latitude: 43 + index * 0.01, longitude: 12 + index * 0.01 },
    }));

    const clustering = buildMapHtml(many);
    const start = clustering.indexOf("id: 'cinema-cluster-count'");
    // Il blocco del layer finisce alla chiusura della chiamata addLayer: cosi'
    // il font non puo' arrivare da un altro layer symbol della mappa.
    const layer = clustering.slice(start, clustering.indexOf('});', start));

    expect(start).toBeGreaterThan(-1);
    expect(layer).toMatch(/'text-font':\s*\['Noto Sans Regular'\]/);
  });

  test('con poche sale resta sui marker DOM', () => {
    const html = buildMapHtml(CINEMAS);

    expect(html).toContain('CLUSTERED = false');
    expect(html).toContain('maplibregl.Marker');
  });

  test('centra la mappa sulla città scelta', () => {
    const html = buildMapHtml(CINEMAS, {
      center: { lat: 43.1129, lon: 12.3933 },
      zoom: 11,
    });

    expect(html).toContain('CENTER = [12.3933,43.1129]');
    expect(html).toContain('ZOOM = 11');
  });

  test('senza centro resta sull inquadratura dell Umbria', () => {
    const html = buildMapHtml(CINEMAS);

    expect(html).toContain('CENTER = [12.33,43.105]');
    expect(html).toContain('ZOOM = 10');
  });
});

// Variante web della mappa. Jest gira con la piattaforma ios e risolverebbe
// CinemaMap.js: qui si importa direttamente CinemaMap.web.js, lo stesso file
// che Metro sceglie nel bundle browser. Il test verifica che l'HTML della
// mappa finisca nell'iframe con il titolo accessibile, non un riquadro vuoto.
import React from 'react';
import { render, screen } from '@testing-library/react-native';
import CinemaMapWeb from '../CinemaMap.web';

const CINEMAS = [
  {
    slug: 'postmodernissimo',
    name: 'PostModernissimo',
    address: 'Via Del PostModernissimo 1, Perugia',
    color: '#E50914',
    logoDataUri: null,
    coords: { latitude: 43.105, longitude: 12.36 },
  },
];

// RNTL 14 non espone le query UNSAFE_byType: l'albero JSON contiene ancora il
// nodo host `iframe` creato da react-test-renderer.
function collectByType(node, type, found = []) {
  if (!node || typeof node === 'string') return found;
  if (node.type === type) found.push(node);
  (node.children || []).forEach((child) => collectByType(child, type, found));
  return found;
}

test('sul web rende un iframe con il titolo accessibile e i cinema dentro', async () => {
  await render(<CinemaMapWeb cinemas={CINEMAS} style={{ height: 240 }} />);

  const iframe = collectByType(screen.toJSON(), 'iframe')[0];
  expect(iframe.props.title).toBe('Mappa dei cinema');
  expect(iframe.props.srcDoc).toContain('PostModernissimo');
  expect(iframe.props.srcDoc).toContain('CLUSTERED = false');
});

test('sul web passa centro e zoom scelti all HTML della mappa', async () => {
  await render(
    <CinemaMapWeb
      cinemas={CINEMAS}
      style={{ height: 240 }}
      center={{ lat: 43.1129, lon: 12.3933 }}
      zoom={11}
    />
  );

  const iframe = collectByType(screen.toJSON(), 'iframe')[0];
  expect(iframe.props.srcDoc).toContain('CENTER = [12.3933,43.1129]');
  expect(iframe.props.srcDoc).toContain('ZOOM = 11');
});

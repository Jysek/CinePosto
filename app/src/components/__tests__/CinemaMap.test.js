// Mappa nativa: la WebView riceve l'HTML costruito da mapHtml e il canale
// postMessage è un confine di sicurezza. Qui si verifica cosa arriva alla
// WebView e che solo un messaggio `openMaps` con URL https apra l'app Maps.
// La WebView vera non esiste in Jest: il mock rende una View con le stesse
// prop, così `onMessage` resta chiamabile come farebbe il bridge nativo.
import React from 'react';
import { Linking } from 'react-native';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import CinemaMap from '../CinemaMap';

jest.mock('react-native-webview', () => {
  const ReactMock = require('react');
  const { View } = require('react-native');
  const WebView = (props) => ReactMock.createElement(View, props);
  return { WebView };
});

const CINEMAS = [
  {
    slug: 'postmodernissimo',
    name: 'PostModernissimo',
    address: 'Via Del PostModernissimo 1, Perugia',
    color: '#E50914',
    logoDataUri: null,
    coords: { latitude: 43.105, longitude: 12.36 },
  },
  {
    slug: 'cinema-zenith',
    name: 'Cinema Zenith',
    address: 'Via Zenith 2, Perugia',
    color: '#FFA500',
    logoDataUri: null,
    coords: { latitude: 43.09, longitude: 12.4 },
  },
];

const MAPS_URL = 'https://www.google.com/maps/search/?api=1&query=PostModernissimo';

let openURL;
let warn;

beforeEach(() => {
  // `Linking.openURL` è già un mock del preset React Native: `spyOn` può
  // restituire la stessa funzione tra un test e l'altro, quindi le chiamate
  // vanno azzerate esplicitamente.
  jest.clearAllMocks();
  openURL = jest.spyOn(Linking, 'openURL').mockResolvedValue(true);
  warn = jest.spyOn(console, 'warn').mockImplementation(() => {});
});

afterEach(() => {
  jest.restoreAllMocks();
});

async function mandaMessaggio(data) {
  await fireEvent(screen.getByLabelText('Mappa dei cinema'), 'message', {
    nativeEvent: { data },
  });
}

test('passa alla WebView l HTML dei cinema e l inquadratura scelta', async () => {
  await render(
    <CinemaMap
      cinemas={CINEMAS}
      style={{ height: 250 }}
      center={{ lat: 43.1129, lon: 12.3933 }}
      zoom={11}
    />
  );

  const mappa = screen.getByLabelText('Mappa dei cinema');
  expect(mappa.props.source.html).toContain('PostModernissimo');
  expect(mappa.props.source.html).toContain('CENTER = [12.3933,43.1129]');
  expect(mappa.props.source.html).toContain('ZOOM = 11');
  // La mappa non deve scorrere dentro la schermata: lo scroll resta alla lista.
  expect(mappa.props.scrollEnabled).toBe(false);
  expect(mappa.props.originWhitelist).toEqual(['*']);
});

test('un messaggio openMaps con URL https apre l app Maps', async () => {
  await render(<CinemaMap cinemas={CINEMAS} style={{ height: 250 }} />);

  await mandaMessaggio(JSON.stringify({ type: 'openMaps', url: MAPS_URL }));

  expect(openURL).toHaveBeenCalledWith(MAPS_URL);
  expect(warn).not.toHaveBeenCalled();
});

test('un URL non https non viene aperto', async () => {
  await render(<CinemaMap cinemas={CINEMAS} style={{ height: 250 }} />);

  await mandaMessaggio(JSON.stringify({ type: 'openMaps', url: 'http://maps.google.com' }));

  expect(openURL).not.toHaveBeenCalled();
  expect(warn).toHaveBeenCalledWith(
    'URL non apribile dal messaggio della mappa:',
    'string'
  );
});

test('un messaggio che non è JSON viene ignorato senza aprire nulla', async () => {
  await render(<CinemaMap cinemas={CINEMAS} style={{ height: 250 }} />);

  await mandaMessaggio('non-json');

  expect(openURL).not.toHaveBeenCalled();
  expect(warn).toHaveBeenCalledWith(
    'Messaggio non JSON dalla mappa:',
    'non-json',
    expect.any(String)
  );
});

test('un tipo di messaggio sconosciuto non apre nulla', async () => {
  await render(<CinemaMap cinemas={CINEMAS} style={{ height: 250 }} />);

  await mandaMessaggio(JSON.stringify({ type: 'altro', url: MAPS_URL }));

  expect(openURL).not.toHaveBeenCalled();
  expect(warn).toHaveBeenCalledWith('Messaggio sconosciuto dalla mappa:', 'altro');
});

test('se non c è un app per le mappe l errore è registrato e non propagato', async () => {
  openURL.mockRejectedValue(new Error('nessuna app'));
  await render(<CinemaMap cinemas={CINEMAS} style={{ height: 250 }} />);

  await mandaMessaggio(JSON.stringify({ type: 'openMaps', url: MAPS_URL }));

  await waitFor(() =>
    expect(warn).toHaveBeenCalledWith(
      'Apertura Google Maps fallita:',
      MAPS_URL,
      'nessuna app'
    )
  );
});

// Home con città già scelta in memoria: il cambio città dal selettore deve
// emettere un solo evento `city_change`, con la città e la regione scelte.
// API, posizione e selettore sono mock minimi: il test riguarda l'evento.
// Gli altri test coprono i quattro stati della schermata (caricamento, vuoto,
// errore, offline) e la card film con la sua etichetta accessibile.
import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import FilmsTab from '../FilmsTab';
import { CityProvider, CITY_STORAGE_KEY } from '../../context/CityContext';
import { getCinemas, getDatasetInfo, getShowings } from '../../api/api';
import { getToday } from '../../utils/dates';

jest.mock('../../api/api', () => ({
  getDatasetInfo: jest.fn(),
  getShowings: jest.fn(),
  getCinemas: jest.fn(),
}));

jest.mock('expo-location', () => ({
  requestForegroundPermissionsAsync: jest.fn(),
  getCurrentPositionAsync: jest.fn(),
  Accuracy: { Balanced: 3 },
}));

// Il bottom sheet vero è già coperto dal suo test: qui serve solo il suo
// effetto, cioè una scelta che arriva a FilmsTab.
jest.mock('../../components/CityPickerSheet', () => {
  const ReactMock = require('react');
  const { Text, TouchableOpacity } = require('react-native');
  const MockCityPickerSheet = ({ onSelect }) => {
    return ReactMock.createElement(
      TouchableOpacity,
      {
        testID: 'mock-city-select',
        onPress: () => onSelect({ city: 'Terni', region: 'Umbria' }),
      },
      ReactMock.createElement(Text, null, 'Scegli Terni')
    );
  };
  return { __esModule: true, default: MockCityPickerSheet };
});

const sink = { track: jest.fn() };

const SHOWING = {
  film: {
    id: 7,
    title: 'Il cinema ritrovato',
    poster_url: 'https://example.com/poster.jpg',
    genres: 'Documentario',
  },
  cinema: {
    slug: 'postmodernissimo',
    name: 'PostModernissimo',
    city: 'Perugia',
    region: 'Umbria',
  },
  display_title: null,
};

beforeEach(async () => {
  jest.clearAllMocks();
  await AsyncStorage.clear();
  await AsyncStorage.setItem(
    CITY_STORAGE_KEY,
    JSON.stringify({ city: 'Perugia', region: 'Umbria' })
  );

  getCinemas.mockResolvedValue([
    {
      slug: 'postmodernissimo',
      name: 'PostModernissimo',
      city: 'Perugia',
      region: 'Umbria',
    },
    {
      slug: 'the-space-terni',
      name: 'The Space Terni',
      city: 'Terni',
      region: 'Umbria',
    },
  ]);
  getDatasetInfo.mockResolvedValue({ is_stale: false });
  getShowings.mockResolvedValue([]);

  sink.track.mockClear();
  globalThis.cinepostoAnalytics = sink;
});

afterEach(() => {
  delete globalThis.cinepostoAnalytics;
});

async function renderHome() {
  const navigation = { navigate: jest.fn() };
  await render(
    <CityProvider>
      <FilmsTab navigation={navigation} route={{ params: {} }} />
    </CityProvider>
  );
  return navigation;
}

test('il cambio città emette city_change con città e regione', async () => {
  await renderHome();

  await waitFor(() => expect(screen.getByTestId('home-city-chip')).toBeTruthy());

  await fireEvent.press(screen.getByTestId('mock-city-select'));

  await waitFor(() =>
    expect(sink.track).toHaveBeenCalledWith('city_change', {
      city: 'Terni',
      region: 'Umbria',
    })
  );
});

test('senza spettacoli la home mostra lo stato vuoto, non un errore', async () => {
  await renderHome();

  await waitFor(() => expect(screen.getByTestId('home-empty')).toBeTruthy());
  expect(screen.getByText('Nessun film in questa data')).toBeTruthy();
  expect(screen.getByText(/Non risultano spettacoli a Perugia/)).toBeTruthy();
});

test('con un errore di rete la home mostra Riprova e Cambia città', async () => {
  getShowings.mockRejectedValueOnce(new Error('Server non raggiungibile'));
  getShowings.mockResolvedValueOnce([]);

  await renderHome();

  await waitFor(() => expect(screen.getByTestId('home-error')).toBeTruthy());
  expect(screen.getByText('Server non raggiungibile')).toBeTruthy();
  expect(screen.getByText('Riprova')).toBeTruthy();
  expect(screen.getByText(/Cambia città \(Perugia\)/)).toBeTruthy();

  await fireEvent.press(screen.getByLabelText('Riprova'));

  // La seconda chiamata riesce: l'errore lascia il posto allo stato vuoto.
  await waitFor(() => expect(screen.getByTestId('home-empty')).toBeTruthy());
  expect(getShowings).toHaveBeenCalledTimes(2);
});

test('la card film ha un’etichetta accessibile e apre il dettaglio', async () => {
  getShowings.mockResolvedValue([SHOWING]);
  const navigation = await renderHome();

  await waitFor(() => expect(screen.getByTestId('movie-grid')).toBeTruthy());
  // In Jest onLayout non scatta da solo: si simula la misura reale della
  // griglia (telefono a 390 px) per far comparire le card.
  await fireEvent.layout(screen.getByTestId('movie-grid'), { width: 390, height: 400 });

  const card = await waitFor(() => screen.getByTestId('movie-card-7'));
  // Il nome accessibile è composto dal testo visibile: nessun
  // `accessibilityLabel` separato da tenere in sincrono con il titolo.
  expect(card).toHaveAccessibleName('Il cinema ritrovato');
  await fireEvent.press(card);

  expect(navigation.navigate).toHaveBeenCalledWith('MovieDetail', {
    id: 7,
    date: getToday(),
  });
});

test('offline la home avvisa in cima senza nascondere i dati', async () => {
  const originalNavigator = globalThis.navigator;
  Object.defineProperty(globalThis, 'navigator', {
    configurable: true,
    value: { onLine: false },
  });

  try {
    await renderHome();

    await waitFor(() => expect(screen.getByTestId('offline-notice')).toBeTruthy());
    expect(screen.getByText(/Sei offline/)).toBeTruthy();
    expect(screen.getByText('Nessun film in questa data')).toBeTruthy();
  } finally {
    Object.defineProperty(globalThis, 'navigator', {
      configurable: true,
      value: originalNavigator,
    });
  }
});

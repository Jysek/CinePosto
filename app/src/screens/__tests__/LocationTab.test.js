// La schermata Località con i preferiti: stella per sala, persistenza locale
// e filtro "solo preferiti" che vale insieme per mappa ed elenco. Il catalogo
// e la città arrivano da CityContext, come nell'app vera.
import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import * as Location from 'expo-location';
import LocationTab from '../LocationTab';
import { CityProvider } from '../../context/CityContext';
import {
  getCinemas,
  getFavoriteCinemas,
  toggleFavoriteCinema,
} from '../../api/api';

jest.mock('../../api/api', () => ({
  getCinemas: jest.fn(),
  getFavoriteCinemas: jest.fn(),
  toggleFavoriteCinema: jest.fn(),
}));

jest.mock('expo-location', () => ({
  requestForegroundPermissionsAsync: jest.fn(),
  getCurrentPositionAsync: jest.fn(),
  Accuracy: { Balanced: 3 },
}));

// La mappa è un WebView/iframe: nei test Jest non serve renderizzarla.
jest.mock('../../components/CinemaMap', () => () => null);

const CINEMAS = [
  { slug: 'cinema-a', name: 'Cinema A', address: 'Via A 1', city: 'Perugia', region: 'Umbria', lat: 43.1, lon: 12.4 },
  { slug: 'cinema-b', name: 'Cinema B', address: 'Via B 2', city: 'Perugia', region: 'Umbria', lat: 43.12, lon: 12.42 },
  { slug: 'cinema-c', name: 'Cinema C', address: 'Via C 3', city: 'Terni', region: 'Umbria', lat: 42.5, lon: 12.6 },
];

const mountLocation = (navigation = { navigate: jest.fn() }) =>
  render(
    <CityProvider>
      <LocationTab navigation={navigation} />
    </CityProvider>
  );

beforeEach(async () => {
  jest.clearAllMocks();
  await AsyncStorage.clear();
  await AsyncStorage.setItem(
    '@cineposto_city',
    JSON.stringify({ city: 'Perugia', region: 'Umbria' })
  );
  getCinemas.mockResolvedValue(CINEMAS);
  getFavoriteCinemas.mockResolvedValue([]);
  Location.requestForegroundPermissionsAsync.mockResolvedValue({ granted: false });
});

describe('LocationTab', () => {
  test('mostra una stella per ogni sala, vuota se non è preferita', async () => {
    getFavoriteCinemas.mockResolvedValue(['cinema-b']);
    await mountLocation();

    await waitFor(() => expect(screen.getByTestId('cinema-row-cinema-a')).toBeTruthy());

    expect(screen.getByTestId('favorite-cinema-cinema-a').props.accessibilityState).toEqual({
      selected: false,
    });
    expect(screen.getByTestId('favorite-cinema-cinema-b').props.accessibilityState).toEqual({
      selected: true,
    });
  });

  test('toccare la stella salva il preferito e aggiorna la riga', async () => {
    toggleFavoriteCinema.mockResolvedValue(true);
    await mountLocation();
    await waitFor(() => expect(screen.getByTestId('cinema-row-cinema-a')).toBeTruthy());

    await fireEvent.press(screen.getByTestId('favorite-cinema-cinema-a'));

    await waitFor(() => expect(toggleFavoriteCinema).toHaveBeenCalledWith('cinema-a'));
    await waitFor(() =>
      expect(screen.getByTestId('favorite-cinema-cinema-a').props.accessibilityState).toEqual({
        selected: true,
      })
    );
  });

  test('il filtro mostra solo i preferiti', async () => {
    getFavoriteCinemas.mockResolvedValue(['cinema-b']);
    await mountLocation();
    await waitFor(() => expect(screen.getByTestId('cinema-row-cinema-a')).toBeTruthy());

    await fireEvent.press(screen.getByTestId('favorites-filter'));

    await waitFor(() => expect(screen.queryByTestId('cinema-row-cinema-a')).toBeNull());
    expect(screen.getByTestId('cinema-row-cinema-b')).toBeTruthy();
  });

  test('senza preferiti il filtro lo dice invece di mostrare una lista vuota', async () => {
    await mountLocation();
    await waitFor(() => expect(screen.getByTestId('cinema-row-cinema-a')).toBeTruthy());

    await fireEvent.press(screen.getByTestId('favorites-filter'));

    await waitFor(() => expect(screen.getByTestId('location-empty')).toBeTruthy());
    expect(screen.getByText('Nessun cinema preferito')).toBeVisible();
    expect(
      screen.getByText('Tocca la stella accanto a una sala per ritrovarla qui.')
    ).toBeVisible();
  });

  test('la mappa e la lista restano nella città scelta', async () => {
    await mountLocation();
    await waitFor(() => expect(screen.getByTestId('cinema-row-cinema-a')).toBeTruthy());

    expect(screen.getByText('Cinema a Perugia')).toBeVisible();
    expect(screen.queryByTestId('cinema-row-cinema-c')).toBeNull();
  });

  test('"Tutta la regione" allarga l elenco a tutte le sale della regione', async () => {
    await mountLocation();
    await waitFor(() => expect(screen.getByTestId('cinema-row-cinema-a')).toBeTruthy());

    await fireEvent.press(screen.getByTestId('region-filter'));

    await waitFor(() => expect(screen.getByTestId('cinema-row-cinema-c')).toBeTruthy());
    expect(screen.getByText('Cinema in Umbria')).toBeVisible();
  });

  test('senza città scelta il pannello non dichiara un perimetro regionale', async () => {
    await AsyncStorage.clear();
    await mountLocation();

    await waitFor(() => expect(screen.getByTestId('location-empty-scope')).toBeTruthy());
    expect(screen.getByText('Cinema in Italia')).toBeVisible();
    expect(screen.queryByText('Cinema in Umbria')).toBeNull();
  });

  test('un errore del catalogo mostra Riprova e richiama il caricamento', async () => {
    getCinemas.mockRejectedValue(new Error('Errore nel caricamento cinema'));
    await mountLocation();

    await waitFor(() => expect(screen.getByTestId('location-error')).toBeTruthy());
    expect(screen.getByText('Errore di connessione')).toBeVisible();

    await fireEvent.press(screen.getByLabelText('Riprova'));
    await waitFor(() => expect(getCinemas.mock.calls.length).toBeGreaterThan(1));
  });

  test('offline mostra l’avviso senza nascondere la mappa e l’elenco', async () => {
    const original = globalThis.navigator;
    Object.defineProperty(globalThis, 'navigator', {
      configurable: true,
      value: { onLine: false },
    });

    await mountLocation();
    await waitFor(() => expect(screen.getByTestId('offline-notice')).toBeTruthy());
    expect(screen.getByTestId('cinema-row-cinema-a')).toBeTruthy();

    Object.defineProperty(globalThis, 'navigator', {
      configurable: true,
      value: original,
    });
  });

  test('il footer legale è montato anche in Località e apre la rotta Legal', async () => {
    const navigation = { navigate: jest.fn() };
    await mountLocation(navigation);
    await waitFor(() => expect(screen.getByTestId('cinema-row-cinema-a')).toBeTruthy());

    expect(screen.getByTestId('app-footer-location')).toBeTruthy();

    await fireEvent.press(screen.getByTestId('footer-link-privacy'));

    expect(navigation.navigate).toHaveBeenCalledWith('Legal', { section: 'privacy' });
  });
});

// Home con città già scelta in memoria: il cambio città dal selettore deve
// emettere un solo evento `city_change`, con la città e la regione scelte.
// API, posizione e selettore sono mock minimi: il test riguarda l'evento.
import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import FilmsTab from '../FilmsTab';
import { CityProvider, CITY_STORAGE_KEY } from '../../context/CityContext';
import { getCinemas, getDatasetInfo, getShowings } from '../../api/api';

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

beforeEach(async () => {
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

test('il cambio città emette city_change con città e regione', async () => {
  await render(
    <CityProvider>
      <FilmsTab navigation={{ navigate: jest.fn() }} route={{ params: {} }} />
    </CityProvider>
  );

  await waitFor(() => expect(screen.getByTestId('home-city-chip')).toBeTruthy());

  await fireEvent.press(screen.getByTestId('mock-city-select'));

  await waitFor(() =>
    expect(sink.track).toHaveBeenCalledWith('city_change', {
      city: 'Terni',
      region: 'Umbria',
    })
  );
});

// Il contesto città ricorda la scelta, non richiede il permesso due volte e
// risolve la città più vicina senza mai far uscire le coordinate.
import React from 'react';
import { act, render, waitFor } from '@testing-library/react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import * as Location from 'expo-location';
import {
  CITY_STORAGE_KEY,
  CityProvider,
  LOCATION_ASKED_KEY,
  useCity,
} from '../CityContext';
import { getCinemas } from '../../api/api';

jest.mock('../../api/api', () => ({
  getCinemas: jest.fn(),
}));

jest.mock('expo-location', () => ({
  requestForegroundPermissionsAsync: jest.fn(),
  getCurrentPositionAsync: jest.fn(),
  Accuracy: { Balanced: 3 },
}));

const CATALOG = [
  { slug: 'postmodernissimo', city: 'Perugia', region: 'Umbria', lat: 43.1129, lon: 12.3933 },
  { slug: 'the-space-terni', city: 'Terni', region: 'Umbria', lat: 42.5636, lon: 12.6427 },
];

// Sonda che espone l'ultimo valore del contesto. Il valore si aggiorna a ogni
// render, quindi il test legge sempre lo stato vero del provider.
async function mountCity() {
  const holder = { current: null };
  function Probe() {
    holder.current = useCity();
    return null;
  }
  const view = await render(
    <CityProvider>
      <Probe />
    </CityProvider>
  );
  return { result: holder, unmount: view.unmount, view };
}

beforeEach(async () => {
  jest.clearAllMocks();
  await AsyncStorage.clear();
  getCinemas.mockResolvedValue(CATALOG);
  Location.requestForegroundPermissionsAsync.mockResolvedValue({ granted: false });
});

describe('CityProvider', () => {
  test('rilegge la città salvata e non chiede la posizione', async () => {
    await AsyncStorage.setItem(
      CITY_STORAGE_KEY,
      JSON.stringify({ city: 'Perugia', region: 'Umbria' })
    );

    const { result } = await mountCity();

    await waitFor(() => expect(result.current.ready).toBe(true));
    expect(result.current.scope).toEqual({ city: 'Perugia', region: 'Umbria' });
    expect(result.current.cities.map((entry) => entry.city)).toEqual([
      'Perugia',
      'Terni',
    ]);
    expect(Location.requestForegroundPermissionsAsync).not.toHaveBeenCalled();
  });

  test('salva la città scelta nello storage dedicato', async () => {
    const { result } = await mountCity();
    await waitFor(() => expect(result.current.ready).toBe(true));

    await act(async () => {
      await result.current.chooseCity('Terni', 'Umbria');
    });

    expect(result.current.scope).toEqual({ city: 'Terni', region: 'Umbria' });
    expect(await AsyncStorage.getItem(CITY_STORAGE_KEY)).toBe(
      JSON.stringify({ city: 'Terni', region: 'Umbria' })
    );
  });

  test('salva la regione quando si guarda tutta la regione', async () => {
    const { result } = await mountCity();
    await waitFor(() => expect(result.current.ready).toBe(true));

    await act(async () => {
      await result.current.chooseRegion('Umbria');
    });

    expect(result.current.scope).toEqual({ city: null, region: 'Umbria' });
    expect(await AsyncStorage.getItem(CITY_STORAGE_KEY)).toBe(
      JSON.stringify({ city: null, region: 'Umbria' })
    );
  });

  test('permesso negato: resta senza città e non lo richiede al riavvio', async () => {
    const first = await mountCity();
    await waitFor(() => expect(first.result.current.ready).toBe(true));
    await waitFor(async () =>
      expect(await AsyncStorage.getItem(LOCATION_ASKED_KEY)).toBe('true')
    );

    expect(first.result.current.scope).toEqual({ city: null, region: null });
    await first.unmount();

    jest.clearAllMocks();
    getCinemas.mockResolvedValue(CATALOG);
    const second = await mountCity();
    await waitFor(() => expect(second.result.current.ready).toBe(true));

    expect(second.result.current.scope).toEqual({ city: null, region: null });
    expect(Location.requestForegroundPermissionsAsync).not.toHaveBeenCalled();
  });

  test('con il permesso sceglie la città più vicina alle coordinate', async () => {
    Location.requestForegroundPermissionsAsync.mockResolvedValue({ granted: true });
    Location.getCurrentPositionAsync.mockResolvedValue({
      coords: { latitude: 43.1107, longitude: 12.3908 },
    });

    const { result } = await mountCity();
    await waitFor(() => expect(result.current.scope.city).toBe('Perugia'));

    expect(result.current.ready).toBe(true);
    expect(result.current.scope).toEqual({ city: 'Perugia', region: 'Umbria' });
    expect(await AsyncStorage.getItem(CITY_STORAGE_KEY)).toBe(
      JSON.stringify({ city: 'Perugia', region: 'Umbria' })
    );
    // Le coordinate non finiscono mai nello storage del contesto.
    expect(await AsyncStorage.getItem(CITY_STORAGE_KEY)).not.toContain('latitude');
  });

  test('una scelta manuale durante la posizione non viene sovrascritta', async () => {
    let resolvePermission;
    Location.requestForegroundPermissionsAsync.mockReturnValue(
      new Promise((resolve) => {
        resolvePermission = resolve;
      })
    );
    Location.getCurrentPositionAsync.mockResolvedValue({
      coords: { latitude: 43.1107, longitude: 12.3908 },
    });

    const { result } = await mountCity();
    await waitFor(() =>
      expect(Location.requestForegroundPermissionsAsync).toHaveBeenCalled()
    );

    await act(async () => {
      await result.current.chooseCity('Terni', 'Umbria');
    });

    await act(async () => {
      resolvePermission({ granted: true });
    });
    await waitFor(() => expect(result.current.scope.city).toBe('Terni'));

    expect(result.current.ready).toBe(true);
    expect(result.current.scope).toEqual({ city: 'Terni', region: 'Umbria' });
    expect(await AsyncStorage.getItem(CITY_STORAGE_KEY)).toBe(
      JSON.stringify({ city: 'Terni', region: 'Umbria' })
    );
  });

  // Il permesso può restare concesso ma la posizione non arrivare mai (GPS
  // spento o prompt del sistema ignorato): oltre il limite l'app deve
  // arrendersi, non restare in attesa per sempre.
  describe('timeout della posizione', () => {
    afterEach(() => {
      jest.useRealTimers();
    });

    test('la posizione che non risponde scade e libera locating senza sollevare', async () => {
      jest.useFakeTimers();
      // Preferenza già salvata: disattiva il tentativo automatico del primo
      // avvio, così il test chiama `locate()` una volta sola.
      await AsyncStorage.setItem(LOCATION_ASKED_KEY, 'true');
      Location.requestForegroundPermissionsAsync.mockResolvedValue({ granted: true });
      Location.getCurrentPositionAsync.mockReturnValue(new Promise(() => {}));

      const { result } = await mountCity();
      await waitFor(() => expect(result.current.ready).toBe(true));
      expect(result.current.locating).toBe(false);

      let pending;
      await act(async () => {
        pending = result.current.locate();
      });
      expect(result.current.locating).toBe(true);

      let outcome;
      await act(async () => {
        jest.advanceTimersByTime(10000);
        // Se `locate()` sollevasse, l'await qui fallirebbe il test.
        outcome = await pending;
      });

      expect(outcome).toMatchObject({ ok: false, reason: 'timeout' });
      expect(result.current.locating).toBe(false);
      expect(await AsyncStorage.getItem(CITY_STORAGE_KEY)).toBeNull();
    });

    test('il primo avvio senza risposta salva la preferenza e resta senza città', async () => {
      jest.useFakeTimers();
      Location.requestForegroundPermissionsAsync.mockResolvedValue({ granted: true });
      Location.getCurrentPositionAsync.mockReturnValue(new Promise(() => {}));

      const { result } = await mountCity();
      await waitFor(() => expect(Location.getCurrentPositionAsync).toHaveBeenCalled());
      expect(result.current.locating).toBe(true);

      await act(async () => {
        jest.advanceTimersByTime(10000);
      });

      await waitFor(async () =>
        expect(await AsyncStorage.getItem(LOCATION_ASKED_KEY)).toBe('true')
      );
      expect(result.current.scope).toEqual({ city: null, region: null });
      expect(result.current.locating).toBe(false);
      expect(await AsyncStorage.getItem(CITY_STORAGE_KEY)).toBeNull();
    });
  });

  test('un errore di posizione non solleva e non blocca l app', async () => {
    Location.requestForegroundPermissionsAsync.mockRejectedValue(
      new Error('servizio posizione spento')
    );

    const { result } = await mountCity();
    await waitFor(() => expect(result.current.ready).toBe(true));
    await waitFor(async () =>
      expect(await AsyncStorage.getItem(LOCATION_ASKED_KEY)).toBe('true')
    );

    expect(result.current.scope).toEqual({ city: null, region: null });
  });

  test('il catalogo non disponibile si può ricaricare', async () => {
    getCinemas.mockRejectedValueOnce(new Error('rete assente'));
    const { result } = await mountCity();
    await waitFor(() => expect(result.current.catalogStatus).toBe('error'));

    await act(async () => {
      await result.current.refreshCatalog();
    });

    expect(result.current.catalogStatus).toBe('ready');
    expect(result.current.catalog).toHaveLength(2);
  });
});

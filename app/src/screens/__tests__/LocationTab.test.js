// La schermata Località con i preferiti: stella per sala, persistenza locale
// e filtro "solo preferiti" che vale insieme per mappa ed elenco.
import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import LocationTab from '../LocationTab';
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

// La mappa è un WebView/iframe: nei test Jest non serve renderizzarla.
jest.mock('../../components/CinemaMap', () => () => null);

const CINEMAS = [
  { slug: 'cinema-a', name: 'Cinema A', address: 'Via A 1', city: 'Perugia', lat: 43.1, lon: 12.4 },
  { slug: 'cinema-b', name: 'Cinema B', address: 'Via B 2', city: 'Terni', lat: 42.5, lon: 12.6 },
];

beforeEach(() => {
  jest.clearAllMocks();
  getCinemas.mockResolvedValue(CINEMAS);
  getFavoriteCinemas.mockResolvedValue([]);
});

describe('LocationTab', () => {
  test('mostra una stella per ogni sala, vuota se non è preferita', async () => {
    getFavoriteCinemas.mockResolvedValue(['cinema-b']);
    await render(<LocationTab />);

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
    await render(<LocationTab />);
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
    await render(<LocationTab />);
    await waitFor(() => expect(screen.getByTestId('cinema-row-cinema-a')).toBeTruthy());

    await fireEvent.press(screen.getByTestId('favorites-filter'));

    await waitFor(() => expect(screen.queryByTestId('cinema-row-cinema-a')).toBeNull());
    expect(screen.getByTestId('cinema-row-cinema-b')).toBeTruthy();
  });

  test('senza preferiti il filtro lo dice invece di mostrare una lista vuota', async () => {
    await render(<LocationTab />);
    await waitFor(() => expect(screen.getByTestId('cinema-row-cinema-a')).toBeTruthy());

    await fireEvent.press(screen.getByTestId('favorites-filter'));

    await waitFor(() =>
      expect(
        screen.getByText('Nessun cinema preferito. Tocca la stella accanto a una sala.')
      ).toBeVisible()
    );
  });
});

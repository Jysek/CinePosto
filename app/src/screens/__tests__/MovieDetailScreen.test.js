// Dettaglio film con il contesto città (decisione D3): la città scelta si
// legge sempre sotto «Orari per data», anche su una data senza spettacoli,
// e le sale fuori città non compaiono tra gli orari.
import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import MovieDetailScreen from '../MovieDetailScreen';
import { getFilmById } from '../../api/api';
import { formatShortDate, getNext7Days, getToday } from '../../utils/dates';

jest.mock('../../api/api', () => ({
  getFilmById: jest.fn(),
}));

jest.mock('../../context/CityContext', () => ({
  useCity: () => ({ scope: { city: 'Perugia', region: 'Umbria' } }),
}));

const FILM = {
  id: 42,
  title: 'Film di prova',
  showings: [
    {
      date: getToday(),
      cinema: {
        slug: 'postmodernissimo',
        name: 'PostModernissimo',
        city: 'Perugia',
        region: 'Umbria',
      },
      times: ['20:30'],
    },
    {
      date: getToday(),
      cinema: {
        slug: 'the-space-terni',
        name: 'The Space Terni',
        city: 'Terni',
        region: 'Umbria',
      },
      times: ['21:00'],
    },
  ],
};

describe('MovieDetailScreen', () => {
  test('mostra la città del contesto e nasconde le sale fuori città', async () => {
    getFilmById.mockResolvedValue(FILM);

    await render(
      <MovieDetailScreen
        route={{ params: { id: 42 } }}
        navigation={{ goBack: jest.fn() }}
      />
    );

    await waitFor(() => expect(screen.getByTestId('movie-scope-label')).toBeTruthy());

    expect(screen.getByText('Orari a Perugia')).toBeVisible();
    expect(screen.getByText('PostModernissimo')).toBeVisible();
    expect(screen.queryByText('The Space Terni')).toBeNull();

    // La riga resta anche quando la data scelta non ha spettacoli.
    await fireEvent.press(screen.getByText(formatShortDate(getNext7Days()[1])));

    expect(screen.getByText('Orari a Perugia')).toBeVisible();
    expect(
      screen.getByText('Nessuna sala a Perugia per questo film, in questa data.')
    ).toBeVisible();
  });
});

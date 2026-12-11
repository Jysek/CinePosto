// Dettaglio film con il contesto città (decisione D3): la città scelta si
// legge sempre sotto «Orari per data», anche su una data senza spettacoli,
// e le sale fuori città non compaiono tra gli orari.
// Da privacy 1.2 gli eventi di misura (film_open, share, buy_click) usano il
// modulo analytics vero: qui si installa un sink finto per verificarli.
import React from 'react';
import { Linking } from 'react-native';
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

// La condivisione aprirebbe il foglio di sistema: qui interessa solo l'evento.
jest.mock('../../utils/share', () => ({
  shareFilm: jest.fn().mockResolvedValue({ shared: true, copied: false }),
}));

const BUY_URL = 'https://postmodernissimo.example/biglietti';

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
      buy_url: BUY_URL,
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

const sink = { track: jest.fn() };

beforeEach(() => {
  sink.track.mockClear();
  getFilmById.mockClear();
  globalThis.cinepostoAnalytics = sink;
  // Il click di acquisto esce dall'app: nei test l'URL non si apre davvero.
  jest.spyOn(Linking, 'openURL').mockResolvedValue(true);
});

afterEach(() => {
  delete globalThis.cinepostoAnalytics;
  jest.restoreAllMocks();
});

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

  test('misura l apertura del film una sola volta per id', async () => {
    getFilmById.mockResolvedValue(FILM);

    await render(
      <MovieDetailScreen
        route={{ params: { id: 42 } }}
        navigation={{ goBack: jest.fn() }}
      />
    );

    await waitFor(() => expect(screen.getByTestId('movie-scope-label')).toBeTruthy());

    const aperture = sink.track.mock.calls.filter(([name]) => name === 'film_open');
    expect(aperture).toEqual([['film_open', { filmId: 42 }]]);
  });

  test('misura la condivisione prima di aprire il foglio di sistema', async () => {
    getFilmById.mockResolvedValue(FILM);

    await render(
      <MovieDetailScreen
        route={{ params: { id: 42 } }}
        navigation={{ goBack: jest.fn() }}
      />
    );

    await waitFor(() => expect(screen.getByTestId('share-film')).toBeTruthy());
    await fireEvent.press(screen.getByTestId('share-film'));

    expect(sink.track).toHaveBeenCalledWith('share', { filmId: 42 });
  });

  test("misura il click di acquisto e apre l'URL della sala", async () => {
    getFilmById.mockResolvedValue(FILM);

    await render(
      <MovieDetailScreen
        route={{ params: { id: 42 } }}
        navigation={{ goBack: jest.fn() }}
      />
    );

    await waitFor(() =>
      expect(screen.getByTestId('buy-time-postmodernissimo-20:30')).toBeTruthy()
    );

    await fireEvent.press(screen.getByTestId('buy-time-postmodernissimo-20:30'));

    expect(sink.track).toHaveBeenCalledWith('buy_click', {
      filmId: 42,
      cinemaSlug: 'postmodernissimo',
    });
    expect(Linking.openURL).toHaveBeenCalledWith(BUY_URL);

    // Anche «Vai al sito →» passa dalla stessa funzione di acquisto.
    sink.track.mockClear();
    await fireEvent.press(screen.getByTestId('buy-cinema-postmodernissimo'));

    expect(sink.track).toHaveBeenCalledWith('buy_click', {
      filmId: 42,
      cinemaSlug: 'postmodernissimo',
    });
    expect(Linking.openURL).toHaveBeenCalledTimes(2);
  });

  test('le tre azioni principali sono presenti e sopra la piega', async () => {
    getFilmById.mockResolvedValue(FILM);

    await render(
      <MovieDetailScreen
        route={{ params: { id: 42 } }}
        navigation={{ goBack: jest.fn() }}
      />
    );

    await waitFor(() => expect(screen.getByTestId('share-film')).toBeTruthy());

    expect(screen.getByTestId('detail-primary-action')).toBeTruthy();
    expect(screen.getByTestId('detail-calendar-action')).toBeTruthy();
    expect(screen.getByLabelText('Acquista biglietti')).toBeTruthy();
    expect(screen.getByLabelText('Condividi questo film')).toBeTruthy();
    expect(screen.getByLabelText('Aggiungi al calendario')).toBeTruthy();
  });

  test('un 404 mostra «Film non trovato» con la via d’uscita', async () => {
    getFilmById.mockRejectedValueOnce(new Error('Film non trovato'));
    const goBack = jest.fn();

    await render(
      <MovieDetailScreen route={{ params: { id: 999 } }} navigation={{ goBack }} />
    );

    await waitFor(() => expect(screen.getByTestId('movie-not-found')).toBeTruthy());
    expect(screen.getByText('Film non trovato')).toBeVisible();

    await fireEvent.press(screen.getByLabelText('Torna indietro'));
    expect(goBack).toHaveBeenCalled();
  });

  test('un errore di rete mostra Riprova e richiama il caricamento', async () => {
    getFilmById
      .mockRejectedValueOnce(new Error('Errore nel caricamento del film'))
      .mockResolvedValueOnce(FILM);

    await render(
      <MovieDetailScreen
        route={{ params: { id: 42 } }}
        navigation={{ goBack: jest.fn() }}
      />
    );

    await waitFor(() => expect(screen.getByTestId('movie-error')).toBeTruthy());
    expect(screen.getByText('Errore di connessione')).toBeVisible();

    await fireEvent.press(screen.getByLabelText('Riprova'));

    await waitFor(() => expect(screen.getByTestId('movie-scope-label')).toBeTruthy());
    expect(getFilmById).toHaveBeenCalledTimes(2);
  });

  test('offline mostra l’avviso con Riprova che ricarica il film', async () => {
    getFilmById.mockResolvedValue(FILM);
    const original = globalThis.navigator;
    Object.defineProperty(globalThis, 'navigator', {
      configurable: true,
      value: { onLine: false },
    });

    await render(
      <MovieDetailScreen
        route={{ params: { id: 42 } }}
        navigation={{ goBack: jest.fn() }}
      />
    );

    await waitFor(() => expect(screen.getByTestId('offline-notice')).toBeTruthy());
    expect(screen.getByText('Riprova')).toBeVisible();

    await fireEvent.press(screen.getByText('Riprova'));

    await waitFor(() => expect(getFilmById).toHaveBeenCalledTimes(2));
    await waitFor(() => expect(screen.getByTestId('movie-scope-label')).toBeTruthy());

    Object.defineProperty(globalThis, 'navigator', {
      configurable: true,
      value: original,
    });
  });

  test('il dettaglio film espone il footer legale e apre la rotta Legal', async () => {
    getFilmById.mockResolvedValue(FILM);
    const navigate = jest.fn();

    await render(
      <MovieDetailScreen
        route={{ params: { id: 42 } }}
        navigation={{ goBack: jest.fn(), navigate }}
      />
    );

    await waitFor(() => expect(screen.getByTestId('movie-scope-label')).toBeTruthy());

    expect(screen.getByTestId('app-footer-detail')).toBeTruthy();

    await fireEvent.press(screen.getByTestId('footer-link-note'));

    expect(navigate).toHaveBeenCalledWith('Legal', { section: 'note' });
  });
});

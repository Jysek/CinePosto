// Schermata Cerca: debounce di 300 ms, annullamento delle risposte superate,
// risultati arricchiti con le sale e i quattro stati (suggerimento, vuoto,
// errore, offline). L'API è mockata come negli altri test di schermata.
import React from 'react';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import SearchTab from '../SearchTab';
import { getShowings, searchFilms } from '../../api/api';
import { getNext7Days } from '../../utils/dates';

jest.mock('../../api/api', () => ({
  searchFilms: jest.fn(),
  getShowings: jest.fn(),
}));

const FILM = {
  id: 1,
  title: 'Il cinema ritrovato',
  runtime_minutes: 112,
  poster_url: null,
};

const FILM_B = {
  id: 2,
  title: 'La città sommersa',
  runtime_minutes: null,
  poster_url: null,
};

const ATTESA_RICERCA = { timeout: 3000 };

async function renderSearch() {
  const navigation = { navigate: jest.fn() };
  await render(<SearchTab navigation={navigation} />);
  return navigation;
}

function deferred() {
  let resolve;
  const promise = new Promise((res) => {
    resolve = res;
  });
  return { promise, resolve };
}

beforeEach(() => {
  jest.clearAllMocks();
  // L'errore di rete previsto dal test non deve sporcare l'output.
  jest.spyOn(console, 'warn').mockImplementation(() => {});
  getShowings.mockResolvedValue([]);
});

afterEach(() => {
  jest.restoreAllMocks();
});

test('all avvio chiede almeno due lettere e non interroga il server', async () => {
  await renderSearch();

  expect(screen.getByTestId('search-empty-hint')).toBeTruthy();
  expect(screen.getByText('Scrivi almeno due lettere del titolo.')).toBeTruthy();
  expect(searchFilms).not.toHaveBeenCalled();
  expect(getShowings).not.toHaveBeenCalled();
});

test('il footer legale è montato anche in Cerca e apre la rotta Legal', async () => {
  const navigation = await renderSearch();

  expect(screen.getByTestId('app-footer-search')).toBeTruthy();

  await fireEvent.press(screen.getByTestId('footer-link-termini'));

  expect(navigation.navigate).toHaveBeenCalledWith('Legal', { section: 'termini' });
});

test('con una sola lettera non parte nessuna ricerca', async () => {
  await renderSearch();

  await fireEvent.changeText(screen.getByTestId('search-input'), 'b');

  // Oltre il debounce: se la soglia delle due lettere sparisse, la richiesta
  // partirebbe proprio qui.
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 400));
  });

  expect(searchFilms).not.toHaveBeenCalled();
  expect(screen.getByTestId('search-empty-hint')).toBeTruthy();
});

test('dal secondo carattere cerca e mostra titolo, durata e sale', async () => {
  searchFilms.mockResolvedValue([FILM]);
  getShowings.mockResolvedValue([
    { film: { id: 1 }, cinema: { name: 'PostModernissimo' } },
    { film: { id: 1 }, cinema: { name: 'Cinema Zenith' } },
  ]);
  const navigation = await renderSearch();

  await fireEvent.changeText(screen.getByTestId('search-input'), 'il');

  await waitFor(
    () => expect(screen.getByText('Il cinema ritrovato')).toBeTruthy(),
    ATTESA_RICERCA
  );

  expect(searchFilms).toHaveBeenCalledWith('il');
  const settimana = getNext7Days();
  expect(getShowings).toHaveBeenCalledWith({
    date_from: settimana[0],
    date_to: settimana[settimana.length - 1],
  });
  expect(screen.getByText('112 min')).toBeTruthy();
  expect(screen.getByText('PostModernissimo · Cinema Zenith')).toBeTruthy();

  await fireEvent.press(screen.getByLabelText('Apri Il cinema ritrovato'));
  expect(navigation.navigate).toHaveBeenCalledWith('MovieDetail', { id: 1 });
});

test('una ricerca senza risultati dice che non c è niente', async () => {
  searchFilms.mockResolvedValue([]);
  await renderSearch();

  await fireEvent.changeText(screen.getByTestId('search-input'), 'zz');

  await waitFor(() => expect(screen.getByTestId('search-empty')).toBeTruthy(), ATTESA_RICERCA);
  expect(screen.getByText('Nessun film trovato')).toBeTruthy();
  expect(screen.queryByTestId('search-empty-hint')).toBeNull();
});

test('un errore mostra il messaggio e Riprova rilancia la ricerca', async () => {
  searchFilms.mockRejectedValueOnce(new Error('rete')).mockResolvedValueOnce([]);
  await renderSearch();

  await fireEvent.changeText(screen.getByTestId('search-input'), 'ba');

  await waitFor(() => expect(screen.getByTestId('search-error')).toBeTruthy(), ATTESA_RICERCA);
  expect(screen.getByText('Ricerca non disponibile')).toBeTruthy();
  expect(
    screen.getByText('Non riesco a cercare ora. Controlla la connessione e riprova.')
  ).toBeTruthy();

  await fireEvent.press(screen.getByLabelText('Riprova'));

  await waitFor(() => expect(searchFilms).toHaveBeenCalledTimes(2), ATTESA_RICERCA);
  await waitFor(() => expect(screen.getByTestId('search-empty')).toBeTruthy(), ATTESA_RICERCA);
});

test('la X pulisce la query e riporta al suggerimento', async () => {
  searchFilms.mockResolvedValue([FILM]);
  await renderSearch();

  await fireEvent.changeText(screen.getByTestId('search-input'), 'il');
  await waitFor(
    () => expect(screen.getByText('Il cinema ritrovato')).toBeTruthy(),
    ATTESA_RICERCA
  );

  await fireEvent.press(screen.getByTestId('search-clear'));

  expect(screen.getByTestId('search-input').props.value).toBe('');
  expect(screen.getByTestId('search-empty-hint')).toBeTruthy();
  expect(screen.queryByText('Il cinema ritrovato')).toBeNull();
});

test('offline avvisa in cima senza nascondere il campo di ricerca', async () => {
  const original = globalThis.navigator;
  Object.defineProperty(globalThis, 'navigator', {
    configurable: true,
    value: { onLine: false },
  });

  try {
    await renderSearch();

    await waitFor(() => expect(screen.getByTestId('offline-notice')).toBeTruthy());
    expect(screen.getByTestId('search-input')).toBeTruthy();
  } finally {
    Object.defineProperty(globalThis, 'navigator', {
      configurable: true,
      value: original,
    });
  }
});

test('la risposta di una ricerca superata non sostituisce i risultati nuovi', async () => {
  const prima = deferred();
  searchFilms.mockImplementation((text) =>
    text === 'aa' ? prima.promise : Promise.resolve([FILM_B])
  );
  await renderSearch();
  const input = screen.getByTestId('search-input');

  await fireEvent.changeText(input, 'aa');
  await waitFor(() => expect(searchFilms).toHaveBeenCalledWith('aa'), ATTESA_RICERCA);

  await fireEvent.changeText(input, 'bb');
  await waitFor(() => expect(screen.getByText('La città sommersa')).toBeTruthy(), ATTESA_RICERCA);

  // La prima richiesta arriva solo ora: è vecchia e va ignorata.
  await act(async () => {
    prima.resolve([FILM]);
  });

  expect(screen.getByText('La città sommersa')).toBeTruthy();
  expect(screen.queryByText('Il cinema ritrovato')).toBeNull();
});

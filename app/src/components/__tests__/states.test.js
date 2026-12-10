import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react-native';
import Skeleton from '../Skeleton';
import EmptyState from '../EmptyState';
import ErrorState from '../ErrorState';
import OfflineNotice from '../OfflineNotice';

// Ogni test descrive ciò che l'utente vede o fa: il caricamento si annuncia,
// il vuoto spiega, l'errore offre il rimedio, l'offline avvisa senza sparire.

test('Skeleton si annuncia come caricamento in corso', async () => {
  await render(<Skeleton variant="grid" count={2} />);
  expect(screen.getByLabelText('Caricamento in corso')).toBeTruthy();
});

test('EmptyState mostra titolo, messaggio e l’azione richiesta', async () => {
  const onAction = jest.fn();
  await render(
    <EmptyState
      title="Nessun film trovato"
      message="Prova un altro titolo o cambia data."
      actionLabel="Cambia data"
      onAction={onAction}
    />
  );

  expect(screen.getByText('Nessun film trovato')).toBeTruthy();
  expect(screen.getByText('Prova un altro titolo o cambia data.')).toBeTruthy();
  fireEvent.press(screen.getByLabelText('Cambia data'));
  expect(onAction).toHaveBeenCalled();
});

test('ErrorState mostra il messaggio e chiama Riprova', async () => {
  const onRetry = jest.fn();
  await render(
    <ErrorState
      title="Errore di connessione"
      message="Il server non risponde."
      onRetry={onRetry}
    />
  );

  expect(screen.getByText('Errore di connessione')).toBeTruthy();
  expect(screen.getByText('Il server non risponde.')).toBeTruthy();
  fireEvent.press(screen.getByLabelText('Riprova'));
  expect(onRetry).toHaveBeenCalled();
});

test('ErrorState offre anche la via d’uscita secondaria', async () => {
  const onSecondary = jest.fn();
  await render(
    <ErrorState
      title="Errore"
      message="Riprova più tardi."
      onRetry={() => {}}
      secondaryLabel="Torna indietro"
      onSecondary={onSecondary}
    />
  );

  fireEvent.press(screen.getByLabelText('Torna indietro'));
  expect(onSecondary).toHaveBeenCalled();
});

test('OfflineNotice avvisa e permette di riprovare', async () => {
  const onRetry = jest.fn();
  await render(<OfflineNotice onRetry={onRetry} />);

  expect(screen.getByText(/Sei offline/)).toBeTruthy();
  fireEvent.press(screen.getByLabelText('Riprova la connessione'));
  expect(onRetry).toHaveBeenCalled();
});

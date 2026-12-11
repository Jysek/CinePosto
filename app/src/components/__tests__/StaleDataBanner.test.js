// Avviso di programmazione non aggiornata: deve dire quando è stato fatto
// l'ultimo scraping e offrire il refresh solo quando esiste un rimedio.
// Ogni test descrive quello che l'utente vede o tocca.
import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react-native';
import StaleDataBanner from '../StaleDataBanner';
import { formatDateTime } from '../../utils/dates';

const ULTIMO_SCRAPING = '2026-09-25T07:47:22+00:00';

test('mostra il titolo e la data dell ultimo aggiornamento', async () => {
  await render(<StaleDataBanner latestScrapedAt={ULTIMO_SCRAPING} />);

  expect(screen.getByText('Programmazione non aggiornata')).toBeTruthy();
  // La data passa da `formatDateTime`: se il banner smettesse di ricevere
  // `latestScrapedAt`, qui comparirebbe «Nessun dato disponibile.».
  expect(
    screen.getByText(`Ultimo aggiornamento: ${formatDateTime(ULTIMO_SCRAPING)}`)
  ).toBeTruthy();
});

test('senza data dice che non ci sono dati invece di mostrare un vuoto', async () => {
  await render(<StaleDataBanner />);

  expect(screen.getByText('Nessun dato disponibile.')).toBeTruthy();
  expect(screen.queryByText(/Ultimo aggiornamento/)).toBeNull();
});

test('senza onRetry non mostra un bottone che non farebbe nulla', async () => {
  await render(<StaleDataBanner latestScrapedAt={ULTIMO_SCRAPING} />);

  expect(screen.queryByLabelText('Riprova a caricare la programmazione')).toBeNull();
  expect(screen.queryByText('Riprova')).toBeNull();
});

test('con onRetry il bottone Ricarica chiede il refresh una volta', async () => {
  const onRetry = jest.fn();
  await render(<StaleDataBanner latestScrapedAt={ULTIMO_SCRAPING} onRetry={onRetry} />);

  await fireEvent.press(screen.getByLabelText('Riprova a caricare la programmazione'));

  expect(onRetry).toHaveBeenCalledTimes(1);
});

test('il banner è annunciato come avviso', async () => {
  await render(<StaleDataBanner latestScrapedAt={ULTIMO_SCRAPING} />);

  // RNTL espone getByRole solo per gli elementi dichiarati accessibili: qui
  // interessa il ruolo che il container passa alla piattaforma per l'annuncio.
  expect(screen.toJSON().props.accessibilityRole).toBe('alert');
});

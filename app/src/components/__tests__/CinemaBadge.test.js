import React from 'react';
import { StyleSheet } from 'react-native';
import { render, screen } from '@testing-library/react-native';
import CinemaBadge from '../CinemaBadge';

// Il badge deve mostrare il logo quando la sala lo ha, altrimenti le iniziali
// nel colore della sala. Ogni test descrive cio' che l'utente vede. RNTL 14
// rende in modo asincrono: ogni render va atteso prima delle query.

test('un cinema con logo rende un Image', async () => {
  await render(<CinemaBadge slug="uci-perugia" name="UCI Perugia" />);

  const badge = screen.getByLabelText('UCI Perugia');
  // `source` e `resizeMode` appartengono solo al ramo Image, non al badge View.
  expect(badge.props.source).toBeTruthy();
  expect(badge.props.resizeMode).toBe('cover');
});

// `cinemaInitials` prende la prima lettera delle prime due parole del nome:
// "Cinema Mario Monicelli" produce "CM". (In passato "Nuovo Cinema Melies"
// dava "NC", non "NM".)
test('un cinema senza logo mostra le iniziali nel testo', async () => {
  await render(<CinemaBadge slug="cinema-monicelli" name="Cinema Mario Monicelli" />);

  expect(screen.getByText('CM')).toBeTruthy();
});

test('un accessibilityLabel custom prevale sul nome', async () => {
  await render(
    <CinemaBadge
      slug="cinema-monicelli"
      name="Cinema Mario Monicelli"
      accessibilityLabel="Sala di prova"
    />
  );

  expect(screen.getByLabelText('Sala di prova')).toBeTruthy();
});

test('la prop size cambia le dimensioni del badge', async () => {
  await render(
    <CinemaBadge slug="cinema-monicelli" name="Cinema Mario Monicelli" size={48} />
  );

  const badge = screen.getByLabelText('Cinema Mario Monicelli');
  const flat = StyleSheet.flatten(badge.props.style);
  expect(flat.width).toBe(48);
  expect(flat.height).toBe(48);
});

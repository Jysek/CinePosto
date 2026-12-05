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
// "Nuovo Cinema Melies" produce "NC" (non "NM"), quindi il test lo verifica.
test('un cinema senza logo mostra le iniziali nel testo', async () => {
  await render(<CinemaBadge slug="cinema-melies" name="Nuovo Cinema Melies" />);

  expect(screen.getByText('NC')).toBeTruthy();
});

test('un accessibilityLabel custom prevale sul nome', async () => {
  await render(
    <CinemaBadge
      slug="cinema-melies"
      name="Nuovo Cinema Melies"
      accessibilityLabel="Sala di prova"
    />
  );

  expect(screen.getByLabelText('Sala di prova')).toBeTruthy();
});

test('la prop size cambia le dimensioni del badge', async () => {
  await render(
    <CinemaBadge slug="cinema-melies" name="Nuovo Cinema Melies" size={48} />
  );

  const badge = screen.getByLabelText('Nuovo Cinema Melies');
  const flat = StyleSheet.flatten(badge.props.style);
  expect(flat.width).toBe(48);
  expect(flat.height).toBe(48);
});

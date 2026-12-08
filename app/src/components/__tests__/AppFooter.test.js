import React from 'react';
import { Linking } from 'react-native';
import { render, screen, fireEvent } from '@testing-library/react-native';
import AppFooter from '../AppFooter';
import { EMAIL_CONTATTO } from '../../constants/legal';

// Il footer e' l'unico accesso ai testi legali da ogni pagina: deve mostrare
// i tre link e il contatto pubblico, e ogni tap deve scatenare l'azione
// dichiarata. RNTL 14 rende in modo asincrono: ogni render va atteso.

afterEach(() => {
  // Ripristina Linking.openURL dopo ogni test, cosi' lo spy non resta attivo.
  jest.restoreAllMocks();
});

test('mostra i tre link legali e ognuno apre la sezione corrispondente', async () => {
  const onOpenLegal = jest.fn();
  await render(<AppFooter onOpenLegal={onOpenLegal} />);

  expect(screen.getByTestId('footer-link-privacy')).toBeTruthy();
  expect(screen.getByTestId('footer-link-termini')).toBeTruthy();
  expect(screen.getByTestId('footer-link-note')).toBeTruthy();
  expect(screen.getByText('Privacy')).toBeTruthy();
  expect(screen.getByText('Termini')).toBeTruthy();
  expect(screen.getByText('Note legali')).toBeTruthy();

  await fireEvent.press(screen.getByTestId('footer-link-privacy'));
  expect(onOpenLegal).toHaveBeenLastCalledWith('privacy');

  await fireEvent.press(screen.getByTestId('footer-link-termini'));
  expect(onOpenLegal).toHaveBeenLastCalledWith('termini');

  await fireEvent.press(screen.getByTestId('footer-link-note'));
  expect(onOpenLegal).toHaveBeenLastCalledWith('note');

  expect(onOpenLegal).toHaveBeenCalledTimes(3);
});

test('mostra il contatto pubblico e il tap apre il client di posta', async () => {
  const openURL = jest.spyOn(Linking, 'openURL').mockResolvedValue();

  await render(<AppFooter onOpenLegal={jest.fn()} />);

  expect(screen.getByTestId('footer-contact')).toBeTruthy();
  const contatto = screen.getByText(`Contatto: ${EMAIL_CONTATTO}`);

  await fireEvent.press(contatto);

  expect(openURL).toHaveBeenCalledTimes(1);
  expect(openURL).toHaveBeenCalledWith(`mailto:${EMAIL_CONTATTO}`);
  expect(`mailto:${EMAIL_CONTATTO}`).toBe('mailto:cineposto@protonmail.com');
});

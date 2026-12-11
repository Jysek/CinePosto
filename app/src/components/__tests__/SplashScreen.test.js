// Splash d'avvio: mostra il logo e deve avvisare la shell quando l'animazione
// è finita, così la Home prende il posto dello splash. Sul web il componente
// non viene montato (App.js parte direttamente dalla schermata vera), quindi
// il test copre il ramo nativo, l'unico usato in produzione su telefono.
import React from 'react';
import { act, render, screen } from '@testing-library/react-native';
import SplashScreen from '../SplashScreen';

// Raccoglie i nodi dell'albero JSON per tipo: RNTL 14 non espone più le query
// UNSAFE_byType sull'oggetto `screen`.
function collectByType(node, type, found = []) {
  if (!node || typeof node === 'string') return found;
  if (node.type === type) found.push(node);
  (node.children || []).forEach((child) => collectByType(child, type, found));
  return found;
}

beforeEach(() => {
  jest.useFakeTimers();
});

afterEach(() => {
  jest.useRealTimers();
});

test('mostra il logo e non chiude lo splash prima della fine', async () => {
  const onAnimationEnd = jest.fn();
  await render(<SplashScreen onAnimationEnd={onAnimationEnd} />);

  const logo = collectByType(screen.toJSON(), 'Image')[0];
  expect(logo.props.source.testUri).toContain('logo.webp');
  expect(onAnimationEnd).not.toHaveBeenCalled();
});

test('alla fine dell animazione avvisa la shell una sola volta', async () => {
  const onAnimationEnd = jest.fn();
  await render(<SplashScreen onAnimationEnd={onAnimationEnd} />);

  await act(async () => {
    jest.advanceTimersByTime(10000);
  });

  expect(onAnimationEnd).toHaveBeenCalledTimes(1);
});

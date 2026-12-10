import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react-native';
import { Linking, StyleSheet } from 'react-native';
import SwipeableHero, {
  heroHeight,
  HERO_MAX_HEIGHT,
  HERO_PHONE_HEIGHT,
  POSTER_HEIGHT,
  POSTER_WIDTH,
} from '../SwipeableHero';

const MOVIE = {
  id: 1,
  title: 'Film uno',
  poster_url: 'https://example.com/poster.jpg',
  genres: 'Dramma, Commedia',
  cinemaNames: ['PostModernissimo'],
};

test('l’hero è al massimo 420 px e vale 320 px sul telefono', () => {
  expect(heroHeight(390, 844)).toBe(HERO_PHONE_HEIGHT);
  expect(heroHeight(390, 2000)).toBe(HERO_PHONE_HEIGHT);
  expect(heroHeight(1280, 1200)).toBe(HERO_MAX_HEIGHT);
  expect(heroHeight(1280, 800)).toBeLessThanOrEqual(HERO_MAX_HEIGHT);
});

test('mostra poster nitido, titolo, metadati e le due azioni', async () => {
  await render(<SwipeableHero movies={[MOVIE]} onPress={jest.fn()} />);

  expect(screen.getByText('Film uno')).toBeTruthy();
  expect(screen.getByText('AL CINEMA ORA')).toBeTruthy();
  expect(screen.getByText('Dramma · Commedia')).toBeTruthy();
  expect(screen.getByText('PostModernissimo')).toBeTruthy();
  expect(screen.getByText('Orari')).toBeTruthy();
  expect(screen.getByText('Trailer')).toBeTruthy();

  const poster = screen.getByTestId('hero-poster');
  const style = StyleSheet.flatten(poster.props.style);
  expect(style.width).toBe(POSTER_WIDTH);
  expect(style.height).toBe(POSTER_HEIGHT);

  const slide = screen.getByTestId('hero-slide-1');
  expect(StyleSheet.flatten(slide.props.style).height).toBeLessThanOrEqual(HERO_MAX_HEIGHT);
});

test('«Orari» chiama l’apertura del film con etichetta accessibile', async () => {
  const onPress = jest.fn();
  await render(<SwipeableHero movies={[MOVIE]} onPress={onPress} />);

  const button = screen.getByLabelText('Orari di Film uno');
  expect(button.props.accessibilityRole).toBe('button');
  expect(StyleSheet.flatten(button.props.style).minHeight).toBeGreaterThanOrEqual(44);

  await fireEvent.press(button);
  expect(onPress).toHaveBeenCalledWith(MOVIE);
});

test('«Trailer» apre la ricerca senza colori fuori palette', async () => {
  const openURL = jest.spyOn(Linking, 'openURL').mockResolvedValue(true);
  await render(<SwipeableHero movies={[MOVIE]} onPress={jest.fn()} />);

  await fireEvent.press(screen.getByLabelText('Trailer di Film uno'));

  expect(openURL).toHaveBeenCalledWith(
    'https://www.youtube.com/results?search_query=Film%20uno%20trailer'
  );
  openURL.mockRestore();
});

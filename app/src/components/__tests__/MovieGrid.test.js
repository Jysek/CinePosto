import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react-native';
import { StyleSheet } from 'react-native';
import MovieGrid from '../MovieGrid';
import Colors from '../../constants/colors';

// La griglia misura il contenitore con onLayout: nei test l'evento va simulato.
const MOVIES = [
  { id: 1, title: 'Film uno', poster_url: 'https://example.com/1.jpg' },
  { id: 2, title: 'Film due', poster_url: 'https://example.com/2.jpg' },
  { id: 3, title: 'Film tre', poster_url: 'https://example.com/3.jpg' },
  { id: 4, title: 'Film quattro', poster_url: 'https://example.com/4.jpg' },
];

async function layout(width) {
  await fireEvent.layout(screen.getByTestId('movie-grid'), { width, height: 400 });
}

test('a 390 px la griglia mostra 2 colonne', async () => {
  await render(<MovieGrid movies={MOVIES} onMoviePress={jest.fn()} />);
  await layout(390);

  const width = StyleSheet.flatten(screen.getByTestId('movie-card-1').props.style).width;
  expect(width).toBe(173); // (390 - 16*2 - 12) / 2
  expect(screen.getByTestId('movie-card-3')).toBeTruthy();
});

test('da 480 px la griglia mostra 3 colonne', async () => {
  await render(<MovieGrid movies={MOVIES} onMoviePress={jest.fn()} />);
  await layout(480);

  const width = StyleSheet.flatten(screen.getByTestId('movie-card-1').props.style).width;
  expect(width).toBeCloseTo(141.33, 1); // (480 - 16*2 - 12*2) / 3
});

test('il titolo della card è leggibile (>= 13 px) e su due righe', async () => {
  await render(<MovieGrid movies={MOVIES} onMoviePress={jest.fn()} />);
  await layout(390);

  const title = screen.getByText('Film due');
  const style = StyleSheet.flatten(title.props.style);
  expect(style.fontSize).toBeGreaterThanOrEqual(13);
  expect(title.props.numberOfLines).toBe(2);
});

test('la card è un bottone con l’etichetta del film e apre il dettaglio', async () => {
  const onMoviePress = jest.fn();
  await render(<MovieGrid movies={MOVIES} onMoviePress={onMoviePress} />);
  await layout(390);

  const card = screen.getByLabelText('Film uno');
  expect(card.props.accessibilityRole).toBe('button');
  await fireEvent.press(card);

  expect(onMoviePress).toHaveBeenCalledWith(MOVIES[0]);
});

test('con il filtro cinema la card mostra il titolo pubblicato dalla sala', async () => {
  const movies = [{ ...MOVIES[0], displayTitle: 'Titolo della sala' }];
  await render(<MovieGrid movies={movies} onMoviePress={jest.fn()} />);
  await layout(390);

  expect(screen.getByText('Titolo della sala')).toBeTruthy();
  expect(screen.getByLabelText('Titolo della sala')).toBeTruthy();
});

test('il vuoto non renderizza una griglia', async () => {
  await render(<MovieGrid movies={[]} onMoviePress={jest.fn()} />);
  expect(screen.queryByTestId('movie-grid')).toBeNull();
});

test('il segnaposto ha lo stesso fondo delle card, senza bordi', async () => {
  const movies = [{ id: 9, title: 'Senza poster' }];
  await render(<MovieGrid movies={movies} onMoviePress={jest.fn()} />);
  await layout(390);

  // Il titolo compare due volte: dentro il segnaposto e sotto la card.
  const placeholderText = screen.getAllByText('Senza poster')[0];
  const style = StyleSheet.flatten(placeholderText.parent.props.style);
  expect(style.backgroundColor).toBe(Colors.card);
  expect(style.borderWidth).toBeUndefined();
});

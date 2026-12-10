import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import PosterImage from '../PosterImage';

const STYLE = { width: 100, height: 150 };

test('un poster verticale resta una sola immagine in cover', async () => {
  await render(<PosterImage uri="https://example.com/vertical.jpg" style={STYLE} />);

  const image = screen.getByTestId('poster-image');
  expect(image.props.resizeMode).toBe('cover');

  await fireEvent(image, 'load', {
    nativeEvent: { source: { width: 400, height: 600 } },
  });

  expect(screen.queryByTestId('poster-image-background')).toBeNull();
  expect(screen.queryByTestId('poster-image-foreground')).toBeNull();
});

test('un poster panoramico resta intero sopra il fondale sfocato', async () => {
  await render(<PosterImage uri="https://example.com/orizzontale.jpg" style={STYLE} />);

  await fireEvent(screen.getByTestId('poster-image'), 'load', {
    nativeEvent: { source: { width: 640, height: 360 } },
  });

  const background = await waitFor(() => screen.getByTestId('poster-image-background'));
  const foreground = screen.getByTestId('poster-image-foreground');
  expect(background.props.resizeMode).toBe('cover');
  expect(background.props.blurRadius).toBe(14);
  expect(foreground.props.resizeMode).toBe('contain');
});

test('sul web le dimensioni arrivano dall’elemento immagine', async () => {
  // react-native-web passa l'evento DOM: target.naturalWidth/naturalHeight.
  await render(<PosterImage uri="https://example.com/orizzontale.jpg" style={STYLE} />);

  await fireEvent(screen.getByTestId('poster-image'), 'load', {
    nativeEvent: { target: { naturalWidth: 640, naturalHeight: 360 } },
  });

  await waitFor(() => expect(screen.getByTestId('poster-image-foreground')).toBeTruthy());
});

test('se le dimensioni non arrivano resta il rendering normale', async () => {
  await render(<PosterImage uri="https://example.com/ignota.jpg" style={STYLE} />);

  // Nessun evento di load: il poster resta nel riquadro 2:3.
  expect(screen.queryByTestId('poster-image-foreground')).toBeNull();
  expect(screen.getByTestId('poster-image').props.resizeMode).toBe('cover');
});

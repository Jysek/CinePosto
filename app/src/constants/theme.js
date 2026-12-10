// Scala unica di spazi, raggi, tipografia e movimento.
// Le schermate usano questi token invece di numeri sparsi: la direzione
// (docs/app/design.md) dice che fuori da questa scala non si inventa nulla.
export const SPACE = Object.freeze({
  xxs: 2,
  xs: 4,
  sm: 8,
  md: 12,
  lg: 16,
  xl: 24,
  xxl: 32,
  xxxl: 48,
});

export const RADIUS = Object.freeze({
  poster: 10,
  card: 12,
  button: 10,
  chip: 999,
  sheet: 20,
});

// Dimensioni del testo. `display` è riservato al titolo del film nel dettaglio
// e al titolo della hero; il corpo non scende mai sotto 12.
export const TYPE = Object.freeze({
  display: 34,
  title: 26,
  heading: 20,
  body: 15,
  label: 13,
  caption: 12,
  micro: 11,
});

export const LEADING = Object.freeze({
  display: 38,
  title: 30,
  heading: 24,
  body: 22,
  label: 18,
  caption: 16,
});

// Target tattili: 44 pt su mobile, 24 px su web. Il componente decide quale
// applicare; la scala è la stessa per tutti.
export const TOUCH = Object.freeze({
  mobile: 44,
  web: 24,
});

// Movimento: solo feedback (pressione, hover, focus, apertura pannello). Le
// schermate non hanno entrate animate.
export const MOTION = Object.freeze({
  fast: 120,
  base: 180,
});

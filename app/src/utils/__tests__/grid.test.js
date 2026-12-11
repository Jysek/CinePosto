import { gridColumns, MIN_COLUMNS, MAX_COLUMNS } from '../grid';

// Verifica la regola delle colonne rispetto alla formula di riferimento:
// Math.max(3, Math.min(6, Math.floor(width / 160))). Ogni test descrive il
// comportamento visibile (quante colonne) a una data larghezza.

test('390 px mostra 3 colonne', () => {
  expect(gridColumns(390)).toBe(3);
});

test('1280 px mostra 6 colonne', () => {
  expect(gridColumns(1280)).toBe(6);
});

test('appena sotto la soglia dei 480 px resta a 3 colonne', () => {
  // floor(479 / 160) = 2, ma il minimo e' 3.
  expect(gridColumns(479)).toBe(3);
});

test('alla soglia dei 480 px si passa a 3 colonne piene', () => {
  // floor(480 / 160) = 3: prima larghezza che regge 3 card da 160 px.
  expect(gridColumns(480)).toBe(3);
});

test('appena sotto la soglia dei 960 px resta a 5 colonne', () => {
  // floor(959 / 160) = 5: non ancora 6 card.
  expect(gridColumns(959)).toBe(5);
});

test('alla soglia dei 960 px si passa a 6 colonne', () => {
  // floor(960 / 160) = 6, il massimo consentito.
  expect(gridColumns(960)).toBe(6);
});

test('larghezza enorme non supera il massimo di 6 colonne', () => {
  expect(gridColumns(5000)).toBe(MAX_COLUMNS);
});

test('larghezza zero torna al minimo senza NaN', () => {
  expect(gridColumns(0)).toBe(MIN_COLUMNS);
});

test('larghezza negativa torna al minimo senza NaN', () => {
  expect(gridColumns(-100)).toBe(MIN_COLUMNS);
});

test('larghezza undefined torna al minimo senza NaN', () => {
  expect(gridColumns(undefined)).toBe(MIN_COLUMNS);
  expect(Number.isNaN(gridColumns(undefined))).toBe(false);
});

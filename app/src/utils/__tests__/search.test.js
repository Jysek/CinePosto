import { normalizeText, matchesQuery } from '../search';

// La ricerca deve ignorare accenti e maiuscole: l'utente digita senza accento
// e trova il testo accentato. Ogni test descrive il comportamento percepito.

test('normalizeText toglie accenti e maiuscole', () => {
  expect(normalizeText('Citta\u0300')).toBe('citta');
  expect(normalizeText('MELIES')).toBe('melies');
});

test('melies trova Méliès', () => {
  expect(matchesQuery('M\u00e9li\u00e8s', 'melies')).toBe(true);
});

test('citta trova Città', () => {
  expect(matchesQuery('Citt\u00e0', 'citta')).toBe(true);
});

test('query vuota trova tutto', () => {
  expect(matchesQuery('Qualsiasi cosa', '')).toBe(true);
  expect(matchesQuery('Qualsiasi cosa', '   ')).toBe(true);
});

test('query senza corrispondenza e falsa', () => {
  expect(matchesQuery('M\u00e9li\u00e8s', 'zenith')).toBe(false);
});

test('la ricerca e per sottostringa, non per prefisso', () => {
  expect(matchesQuery('Cinema Zenith Terni', 'zenith')).toBe(true);
});

test('testo mancante non fa esplodere la ricerca', () => {
  expect(normalizeText(undefined)).toBe('');
  expect(matchesQuery(undefined, 'melies')).toBe(false);
});

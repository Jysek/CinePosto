import Colors from '../colors';

// Calcolo WCAG 2.2: luminanza relativa e rapporto di contrasto.
// Il test è la prova che i numeri in docs/app/design.md non sono stimati:
// se una coppia scende sotto la soglia, questo file diventa rosso.
function channel(value) {
  const c = value / 255;
  return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
}

function luminance(hex) {
  const raw = hex.replace('#', '');
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(raw.slice(i, i + 2), 16));
  return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b);
}

function contrast(a, b) {
  const [light, dark] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (light + 0.05) / (dark + 0.05);
}

const BACKGROUNDS = [Colors.background, Colors.surface, Colors.card];

test('il testo principale supera AAA su tutti i fondi', () => {
  for (const background of BACKGROUNDS) {
    expect(contrast(Colors.white, background)).toBeGreaterThanOrEqual(7);
  }
});

test('il testo secondario supera AA su tutti i fondi', () => {
  for (const background of BACKGROUNDS) {
    expect(contrast(Colors.lightGray, background)).toBeGreaterThanOrEqual(4.5);
  }
});

test('il testo attenuato supera AA su tutti i fondi', () => {
  for (const background of BACKGROUNDS) {
    expect(contrast(Colors.gray, background)).toBeGreaterThanOrEqual(4.5);
  }
});

test('il rosso da testo supera AA su tutti i fondi', () => {
  for (const background of BACKGROUNDS) {
    expect(contrast(Colors.primaryText, background)).toBeGreaterThanOrEqual(4.5);
  }
});

test('il bianco sui bottoni rossi supera AA', () => {
  expect(contrast(Colors.white, Colors.primary)).toBeGreaterThanOrEqual(4.5);
});

test('il testo scuro sul bottone invertito supera AA', () => {
  expect(contrast(Colors.dark, Colors.white)).toBeGreaterThanOrEqual(4.5);
});

test('il rosso del marchio resta un elemento non testuale distinguibile', () => {
  // 3:1 è la soglia WCAG per icone, bordi e indicatori di stato.
  expect(contrast(Colors.primary, Colors.background)).toBeGreaterThanOrEqual(3);
});

test('il focus è visibile sul fondo', () => {
  expect(contrast(Colors.focus, Colors.background)).toBeGreaterThanOrEqual(3);
});

test('tutti i colori sono valori CSS validi', () => {
  for (const value of Object.values(Colors)) {
    expect(value).toMatch(/^(#[0-9a-fA-F]{6}|rgba\([^)]+\))$/);
  }
});

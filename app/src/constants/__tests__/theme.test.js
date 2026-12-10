import { SPACE, RADIUS, TYPE, LEADING, TOUCH, MOTION } from '../theme';

test('la scala degli spazi è crescente e senza buchi negativi', () => {
  const values = Object.values(SPACE);
  for (let i = 0; i < values.length; i += 1) {
    expect(values[i]).toBeGreaterThan(0);
    if (i > 0) expect(values[i]).toBeGreaterThan(values[i - 1]);
  }
});

test('i raggi restano dentro la forma dichiarata', () => {
  expect(RADIUS.poster).toBeGreaterThan(0);
  expect(RADIUS.card).toBeGreaterThanOrEqual(RADIUS.poster);
  expect(RADIUS.chip).toBeGreaterThan(RADIUS.card);
  expect(RADIUS.sheet).toBeGreaterThanOrEqual(RADIUS.card);
});

test('la tipografia scende dal display al micro senza inversioni', () => {
  const sizes = [TYPE.display, TYPE.title, TYPE.heading, TYPE.body, TYPE.label, TYPE.caption];
  for (let i = 1; i < sizes.length; i += 1) {
    expect(sizes[i]).toBeLessThan(sizes[i - 1]);
  }
  expect(TYPE.micro).toBeLessThanOrEqual(TYPE.caption);
  expect(TYPE.caption).toBeGreaterThanOrEqual(12);
});

test('l’interlinea cresce al crescere del testo', () => {
  expect(LEADING.display).toBeGreaterThan(TYPE.display);
  expect(LEADING.title).toBeGreaterThan(TYPE.title);
  expect(LEADING.body).toBeGreaterThan(TYPE.body);
});

test('i target tattili rispettano 44 pt mobile e 24 px web', () => {
  expect(TOUCH.mobile).toBeGreaterThanOrEqual(44);
  expect(TOUCH.web).toBeGreaterThanOrEqual(24);
});

test('il movimento è breve e positivo', () => {
  expect(MOTION.fast).toBeGreaterThan(0);
  expect(MOTION.base).toBeGreaterThan(MOTION.fast);
  expect(MOTION.base).toBeLessThanOrEqual(250);
});

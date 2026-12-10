// La condivisione produce un testo con il titolo e un link web assoluto,
// apribile da chi lo riceve.
import { WEB_BASE, buildShareMessage, filmWebUrl } from '../share';

describe('filmWebUrl', () => {
  test('costruisce un URL assoluto con il film', () => {
    expect(filmWebUrl(42)).toBe(`${WEB_BASE}/film/42`);
    expect(filmWebUrl(42)).toMatch(/^https:\/\//);
  });

  test('senza id non produce un link rotto', () => {
    expect(filmWebUrl(undefined)).toBe(WEB_BASE);
    expect(filmWebUrl(null)).toBe(WEB_BASE);
    expect(filmWebUrl(42)).not.toContain('undefined');
  });
});

describe('buildShareMessage', () => {
  test('contiene titolo e URL assoluto del film', () => {
    const message = buildShareMessage({ id: 42, title: 'Io Capitano' });

    expect(message).toContain('Io Capitano');
    expect(message).toContain(`${WEB_BASE}/film/42`);
    expect(message).toMatch(/https:\/\/[^\s]+/);
  });

  test('con un titolo mancante resta un messaggio leggibile', () => {
    const message = buildShareMessage({ id: 7 });
    expect(message).toContain('Film al cinema');
    expect(message).toContain('/film/7');
  });
});

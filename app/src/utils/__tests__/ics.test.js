// Il .ics deve essere un calendario vero: intestazioni, evento con titolo,
// inizio e fine, escape dei caratteri speciali e righe non troppo lunghe.
import { buildIcs, icsDateTime, icsFileName } from '../ics';

const FILM = { id: 42, title: 'Io Capitano', runtime_minutes: 122 };
const CINEMA = {
  slug: 'postmodernissimo',
  name: 'PostModernissimo',
  address: 'Via del Carmine 4, Perugia',
};
const NOW = Date.UTC(2026, 11, 10, 8, 0, 0);

const build = (overrides = {}) =>
  buildIcs({
    film: FILM,
    cinema: CINEMA,
    date: '2026-12-10',
    time: '21:00',
    now: NOW,
    ...overrides,
  });

describe('buildIcs', () => {
  test('contiene le intestazioni del calendario e l evento con titolo', () => {
    const ics = build();

    expect(ics).toContain('BEGIN:VCALENDAR');
    expect(ics).toContain('END:VCALENDAR');
    expect(ics).toContain('DTSTART:20261210T210000');
    expect(ics).toContain('DTEND:20261210T230200');
    expect(ics).toContain('SUMMARY:Io Capitano - PostModernissimo');
    expect(ics).toContain('LOCATION:PostModernissimo\\, Via del Carmine 4\\, Perugia');
    expect(ics).toContain('DTSTAMP:20261210T080000Z');
  });

  test('senza durata usa due ore di ripiego', () => {
    const ics = build({ film: { id: 42, title: 'Io Capitano' } });
    expect(ics).toContain('DTEND:20261210T230000');
  });

  test('escape di virgole, punti e virgola e a capo', () => {
    const ics = build({
      film: { id: 1, title: 'Film, bello; davvero' },
      cinema: { slug: 'x', name: 'Sala A', address: 'Via Uno; 2' },
    });

    expect(ics).toContain('SUMMARY:Film\\, bello\\; davvero - Sala A');
    expect(ics).toContain('Via Uno\\; 2');
    expect(ics).not.toContain('SUMMARY:Film, bello');
  });

  test('nessuna riga supera i 75 caratteri', () => {
    const ics = build({
      film: {
        id: 1,
        title: 'Un titolo molto lungo che deve essere piegato dal formato iCalendar perché supera il limite',
      },
    });

    ics.split('\r\n').forEach((line) => {
      expect(line.length).toBeLessThanOrEqual(75);
    });
  });

  test('uno spettacolo a cavallo della mezzanotte finisce il giorno dopo', () => {
    const ics = build({ date: '2026-12-31', time: '23:30' });
    expect(ics).toContain('DTSTART:20261231T233000');
    expect(ics).toContain('DTEND:20270101T013200');
  });

  test('data o orario non validi fanno fallire invece di sbagliare evento', () => {
    expect(() => build({ date: '10/12/2026' })).toThrow();
    expect(() => build({ time: '25:00' })).toThrow();
    expect(() => build({ time: '' })).toThrow();
  });

  test('senza film o cinema non costruisce un evento vuoto', () => {
    expect(() => build({ film: null })).toThrow();
    expect(() => build({ cinema: {} })).toThrow();
  });
});

describe('icsDateTime', () => {
  test('legge data e orario in forma locale', () => {
    expect(icsDateTime('2026-12-10', '09:05')).toEqual({
      stamp: '20261210',
      hours: 9,
      minutes: 5,
    });
  });
});

describe('icsFileName', () => {
  test('lo stesso evento produce sempre lo stesso nome file', () => {
    expect(icsFileName(FILM, CINEMA, '2026-12-10')).toBe(
      'cineposto-42-postmodernissimo-2026-12-10.ics'
    );
  });
});

// Comportamento del caricamento del font delle icone all'avvio dell'app:
// sul web si registra il subset sotto la famiglia «Ionicons» prima del primo
// render, così il pacchetto icone non scarica il TTF completo; su nativo il
// subset web non viene toccato.
import { getPathFromState, getStateFromPath } from '@react-navigation/native';
import { linking, loadIconFontForWeb } from '../../../App';

test('sul web registra il subset Ionicons sotto la famiglia del pacchetto', () => {
  const loadFonts = jest.fn(() => Promise.resolve());

  loadIconFontForWeb('web', loadFonts, 'subset-asset');

  expect(loadFonts).toHaveBeenCalledWith({ Ionicons: 'subset-asset' });
});

test('su nativo non registra il subset web', () => {
  const loadFonts = jest.fn();

  const result = loadIconFontForWeb('ios', loadFonts, 'subset-asset');

  expect(loadFonts).not.toHaveBeenCalled();
  expect(result).toBeUndefined();
});

// La Home vive in uno stack dentro la tab Films: queste due funzioni sono le
// stesse che React Navigation usa per sincronizzare URL e stato. Il caso che
// conta è la data assente: non deve mai finire nell'URL come `undefined`.
function statoFilms(nome, params) {
  return {
    routes: [
      {
        name: 'Films',
        state: {
          routes: [params ? { name: nome, params } : { name: nome }],
        },
      },
    ],
  };
}

describe('linking della Home', () => {
  test('senza data produce la radice, mai oggi/undefined', () => {
    const path = getPathFromState(statoFilms('FilmsHome'), linking.config);

    expect(path).toBe('/');
    expect(path).not.toContain('undefined');
  });

  test('con una data produce il deep link oggi/YYYY-MM-DD', () => {
    const path = getPathFromState(
      statoFilms('FilmsDate', { date: '2026-12-07' }),
      linking.config
    );

    expect(path).toBe('/oggi/2026-12-07');
  });

  test('il deep link /oggi/:date apre la Home con quella data', () => {
    const parsed = getStateFromPath('/oggi/2026-12-07', linking.config);
    const films = parsed.routes.find((route) => route.name === 'Films');

    expect(films.state.routes[0].name).toBe('FilmsDate');
    expect(films.state.routes[0].params).toEqual({ date: '2026-12-07' });
  });

  test('la radice apre la Home senza data', () => {
    const parsed = getStateFromPath('/', linking.config);
    const films = parsed.routes.find((route) => route.name === 'Films');

    expect(films.state.routes[0].name).toBe('FilmsHome');
    expect(films.state.routes[0].params).toBeUndefined();
  });
});

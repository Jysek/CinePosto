// Comportamento del caricamento del font delle icone all'avvio dell'app:
// sul web si registra il subset sotto la famiglia «Ionicons» prima del primo
// render, così il pacchetto icone non scarica il TTF completo; su nativo il
// subset web non viene toccato.
import { loadIconFontForWeb } from '../../../App';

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

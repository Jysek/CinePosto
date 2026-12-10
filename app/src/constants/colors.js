// Palette dell'app — tema scuro cinematografico "true-black flat".
// La direzione è scritta in docs/app/design.md: elevazione per luminosità,
// niente bordi o ombre sulle card, il rosso del marchio riservato a stato e
// dati. I testi secondari non usano mai un grigio sotto la soglia AA.
//
// Ogni coppia testo/sfondo qui sotto ha il rapporto calcolato in design.md.
// Se cambi un valore, `__tests__/colors.test.js` diventa rosso: è voluto.
const Colors = {
  // Fondi: tre gradini di luminosità, nessun bordo necessario.
  background: '#0B0B0D',
  surface: '#151518',
  card: '#202024',
  border: '#2A2A2F',
  overlay: 'rgba(0, 0, 0, 0.66)',

  // Testi.
  white: '#FFFFFF',
  lightGray: '#B9B9B7',
  gray: '#949494',

  // Accento: il rosso del marchio riempie i bottoni, la sua variante chiara
  // vive come testo e link sul fondo scuro.
  primary: '#E50914',
  primaryText: '#FF5A5F',
  dark: '#0B0B0D',

  // Stati e focus.
  focus: '#FFFFFF',
  skeleton: '#242428',
  success: '#7BD88F',
};

export default Colors;

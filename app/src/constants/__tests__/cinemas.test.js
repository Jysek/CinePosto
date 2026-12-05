import fs from 'fs';
import path from 'path';
import { CINEMA_LOGOS, cinemaColor } from '../cinemas';

// Verifica del registro dei loghi. I PNG si leggono da disco: il transformer
// degli asset di Jest restituisce solo un identificativo, non i byte, quindi
// dimensione e peso vanno misurati sul file reale.

// Le 15 sale che il passo 3 ha tenuto (marchio leggibile a 36 px).
const EXPECTED_LOGO_SLUGS = [
  'cinema-esperia',
  'cinema-nido-dell-aquila',
  'cinema-melies',
  'sant-angelo-cinematografo',
  'nuovo-cinema-carpine',
  'multisala-politeama-clarici',
  'multisala-supercinema-clarici',
  'cinema-astra-gubbio',
  'cinema-caporali',
  'cinema-sala-frau',
  'cinema-sala-pegasus',
  'politeama-lucioli',
  'multisala-corso',
  'cinema-ed-lewis',
  'cinema-ridotto-assisi',
];

// Le 3 sale rimaste a iniziali: due senza marchio ufficiale, una con marchio
// solo bianco (invisibile su tela bianca).
const SLUGS_WITHOUT_LOGO = [
  'cinema-teatro-astra-san-giustino',
  'cinema-monicelli',
  'cinema-don-bosco',
];

// 8 sale storiche già mappate (le due The Space condividono un file ma sono due
// slug) più le 15 nuove: il totale reale dei loghi nel registro.
const EXPECTED_LOGO_COUNT = 23;

// I 12 file distinti in `assets/loghi/`; più slug ne condividono uno.
const LOGO_FILES = [
  'esperia.png',
  'nido-dell-aquila.png',
  'cinegatti.png',
  'clarici.png',
  'astra-gubbio.png',
  'caporali.png',
  'sala-frau.png',
  'sala-pegasus.png',
  'politeama-lucioli.png',
  'cinetuscia.png',
  'montonein.png',
  '16noni.png',
];

// Vincoli del brief: 256×256 e non oltre 80 KB.
const LOGO_SIZE_PX = 256;
const MAX_LOGO_BYTES = 81920;

// Struttura PNG: 8 byte di firma, poi il chunk IHDR. Larghezza e altezza sono
// due interi a 32 bit big-endian agli offset 16 e 20.
const PNG_SIGNATURE = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
const IHDR_WIDTH_OFFSET = 16;
const IHDR_HEIGHT_OFFSET = 20;

function logoPath(file) {
  return path.join(__dirname, '../../../assets/loghi', file);
}

// Sorgente del registro: slug -> costante `*_LOGO`. Il transformer degli asset
// fa valere 1 a ogni immagine, quindi la sola presenza della chiave non dice
// quale file sia agganciato; l'associazione si legge dal codice.
const PRESENTATION_SOURCE = fs.readFileSync(path.join(__dirname, '../cinemas.js'), 'utf8');

function logoConstantFor(slug) {
  const match = PRESENTATION_SOURCE.match(
    new RegExp(`'${slug}':\\s*\\{ logo: ([A-Z0-9_]+)`)
  );
  return match ? match[1] : null;
}

function readPngSize(filePath) {
  const buffer = fs.readFileSync(filePath);
  return {
    signature: buffer.subarray(0, PNG_SIGNATURE.length).equals(PNG_SIGNATURE),
    width: buffer.readUInt32BE(IHDR_WIDTH_OFFSET),
    height: buffer.readUInt32BE(IHDR_HEIGHT_OFFSET),
  };
}

describe('registro dei loghi dei cinema', () => {
  test('le 15 sale attese hanno un logo', () => {
    for (const slug of EXPECTED_LOGO_SLUGS) {
      expect(CINEMA_LOGOS[slug]).toBeTruthy();
    }
  });

  test('le 3 sale senza marchio restano a iniziali', () => {
    for (const slug of SLUGS_WITHOUT_LOGO) {
      expect(CINEMA_LOGOS[slug]).toBeUndefined();
    }
  });

  test('il registro conta 23 slug con logo (8 storiche + 15 nuove)', () => {
    expect(Object.keys(CINEMA_LOGOS)).toHaveLength(EXPECTED_LOGO_COUNT);
  });

  test('le sale dello stesso circuito puntano alla stessa costante logo', () => {
    // Cinegatti copre tre sale, Clarici due: se una riga cambiasse costante
    // (per esempio un file scambiato) la sala mostrerebbe il marchio sbagliato.
    for (const slug of ['cinema-melies', 'sant-angelo-cinematografo', 'nuovo-cinema-carpine']) {
      expect(logoConstantFor(slug)).toBe('CINEGATTI_LOGO');
    }
    for (const slug of ['multisala-politeama-clarici', 'multisala-supercinema-clarici']) {
      expect(logoConstantFor(slug)).toBe('CLARICI_LOGO');
    }
    // Marchi diversi restano distinti: nessuna svista che li unifica.
    expect(logoConstantFor('cinema-esperia')).toBe('ESPERIA_LOGO');
    expect(logoConstantFor('cinema-ridotto-assisi')).toBe('SEDICI_NONI_LOGO');
  });
});

describe('file dei loghi in assets/loghi', () => {
  test.each(LOGO_FILES)('%s esiste, e\' 256x256 e al massimo 80 KB', (file) => {
    const filePath = logoPath(file);
    expect(fs.existsSync(filePath)).toBe(true);
    expect(fs.statSync(filePath).size).toBeLessThanOrEqual(MAX_LOGO_BYTES);

    const size = readPngSize(filePath);
    expect(size.signature).toBe(true);
    expect(size.width).toBe(LOGO_SIZE_PX);
    expect(size.height).toBe(LOGO_SIZE_PX);
  });
});

describe('cinemaColor senza color mappato', () => {
  // Palette storica di ripiego: se cambia, cambia anche qui.
  const FALLBACK_COLORS = ['#1E90FF', '#FFA500', '#E50914'];

  test('una sala senza color mappato prende un colore della palette', () => {
    // `cinema-esperia` non ha `color` in CINEMA_PRESENTATION: se gliene si
    // mappasse uno, il colore uscirebbe dalla palette e il test cadrebbe.
    const colore = cinemaColor('cinema-esperia');
    expect(FALLBACK_COLORS).toContain(colore.toUpperCase());
    expect(cinemaColor('cinema-esperia')).toBe(colore);
  });
});

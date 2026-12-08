// Test dei contenuti legali: i tre documenti non sono vuoti, versione e data
// sono dichiarate, il contatto e' un'email e la copia d'archivio in docs/legal/
// resta allineata ai valori che mostra l'app.
import fs from 'fs';
import path from 'path';
import {
  PRIVACY_SECTIONS,
  TERMS_SECTIONS,
  LEGAL_NOTES_SECTIONS,
  PRIVACY_VERSION,
  TERMS_VERSION,
  LEGAL_LAST_UPDATED,
  TITOLARE,
  TITOLARE_CITTA,
  EMAIL_CONTATTO,
} from '../legal';

// I dieci punti minimi del brief GDPR, nell'ordine in cui la privacy policy li
// racconta: il test li fissa in sequenza per accorgersi di un punto sparito.
const PRIVACY_IDS_ATTESI = [
  'titolare',
  'dati',
  'basi-giuridiche',
  'destinatari',
  'trasferimenti',
  'conservazione',
  'diritti',
  'profilazione',
  'minori',
  'versione',
];

test('la privacy policy copre i dieci punti del brief', () => {
  expect(PRIVACY_SECTIONS.map((sezione) => sezione.id)).toEqual(PRIVACY_IDS_ATTESI);
});

test('nessuna sezione dei tre documenti e vuota', () => {
  const documenti = [PRIVACY_SECTIONS, TERMS_SECTIONS, LEGAL_NOTES_SECTIONS];

  for (const sezioni of documenti) {
    expect(sezioni.length).toBeGreaterThan(0);

    for (const sezione of sezioni) {
      expect(typeof sezione.title).toBe('string');
      expect(sezione.title.trim().length).toBeGreaterThan(0);
      expect(Array.isArray(sezione.paragraphs)).toBe(true);
      expect(sezione.paragraphs.length).toBeGreaterThan(0);

      for (const paragrafo of sezione.paragraphs) {
        expect(typeof paragrafo).toBe('string');
        expect(paragrafo.trim().length).toBeGreaterThan(0);
      }
    }
  }
});

test('versione e data sono dichiarate nel formato atteso', () => {
  expect(PRIVACY_VERSION).toMatch(/^\d+\.\d+$/);
  expect(TERMS_VERSION).toMatch(/^\d+\.\d+$/);
  expect(LEGAL_LAST_UPDATED).toMatch(/^\d{4}-\d{2}-\d{2}$/);
  expect(TITOLARE.trim().length).toBeGreaterThan(0);
});

test('la privacy policy identifica il titolare con nome e città', () => {
  const sezioneTitolare = PRIVACY_SECTIONS.find((sezione) => sezione.id === 'titolare');

  expect(sezioneTitolare.paragraphs[0]).toContain(TITOLARE);
  expect(sezioneTitolare.paragraphs[0]).toContain(TITOLARE_CITTA);
});

test('il contatto e un indirizzo email vero, non il segnaposto', () => {
  expect(EMAIL_CONTATTO).not.toBe('da-definire');
  expect(EMAIL_CONTATTO).toMatch(/^[^\s@]+@[^\s@]+\.[^\s@]+$/);
});

// La copia d'archivio in docs/legal/ deve dichiarare la stessa versione che
// mostra l'app: se cambia un testo si aggiornano entrambi nello stesso commit.
test("la copia d'archivio dichiara la stessa versione dell'app", () => {
  // Il file sta in app/src/constants/__tests__: quattro livelli sopra c'e' la
  // radice del repository, dove vivono docs/legal/.
  const radiceRepo = path.resolve(__dirname, '../../../..');
  const privacy = fs.readFileSync(
    path.join(radiceRepo, 'docs/legal/privacy-policy.md'),
    'utf8'
  );
  const termini = fs.readFileSync(
    path.join(radiceRepo, 'docs/legal/termini.md'),
    'utf8'
  );

  expect(privacy).toContain('PRIVACY_VERSION');
  expect(privacy).toContain(PRIVACY_VERSION);
  expect(termini).toContain('TERMS_VERSION');
  expect(termini).toContain(TERMS_VERSION);
});

// La copia d'archivio deve riportare lo stesso contatto mostrato dall'app: se
// cambia l'indirizzo si aggiornano i due documenti nello stesso commit.
test("la copia d'archivio riporta il contatto pubblicato dall'app", () => {
  const radiceRepo = path.resolve(__dirname, '../../../..');
  const privacy = fs.readFileSync(
    path.join(radiceRepo, 'docs/legal/privacy-policy.md'),
    'utf8'
  );
  const note = fs.readFileSync(
    path.join(radiceRepo, 'docs/legal/note-legali.md'),
    'utf8'
  );

  expect(privacy).toContain(EMAIL_CONTATTO);
  expect(note).toContain(EMAIL_CONTATTO);
});

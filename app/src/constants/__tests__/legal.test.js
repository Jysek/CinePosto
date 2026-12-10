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
import { formatLegalDate } from '../../screens/LegalScreen';

// La copia d'archivio vive nella radice del repository: da qui quattro livelli
// sopra (__tests__ -> constants -> src -> app -> radice).
const RADICE_REPO = path.resolve(__dirname, '../../../..');

const leggiDocumento = (nome) =>
  fs.readFileSync(path.join(RADICE_REPO, 'docs/legal', nome), 'utf8');

// Tutto il testo visibile di un documento, per cercare frasi che non devono
// esistere (funzioni assenti, retention inventata).
const testoUnito = (sezioni) =>
  sezioni
    .flatMap((sezione) => [sezione.title, ...sezione.paragraphs])
    .join(' ');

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

// La copia d'archivio in docs/legal/ deve dichiarare la stessa versione e la
// stessa data che mostra l'app. La data attesa si deriva dall'ISO, non si
// scrive a mano: un cambio di LEGAL_LAST_UPDATED senza le copie fa fallire.
test("le tre copie d'archivio dichiarano versione e data dell'app", () => {
  const dataAttesa = formatLegalDate(LEGAL_LAST_UPDATED);
  const documenti = [
    ['privacy-policy.md', PRIVACY_VERSION],
    ['termini.md', TERMS_VERSION],
    ['note-legali.md', PRIVACY_VERSION],
  ];

  for (const [nome, versione] of documenti) {
    // L'intestazione (prime righe) è la parte che lega la copia alla fonte:
    // il corpo può citare la versione solo in alcuni documenti.
    const intestazione = leggiDocumento(nome).split(/\r?\n/).slice(0, 5).join('\n');
    const versioneAttesa = versione.replace('.', '\\.');

    expect(intestazione).toContain(dataAttesa);
    expect(intestazione).toMatch(
      new RegExp(`(?:^|[^\\d.])${versioneAttesa}(?:[^\\d.]|$)`)
    );
  }
});

// Privacy 1.1 (2026-12-10): l'app legge la posizione con il permesso, tiene
// città e preferiti in memoria locale e invia all'API solo il nome dello scope. Il
// test fissa le voci nel testo dell'app e nella copia d'archivio: se uno dei
// tre paragrafi sparisce, diventa rosso.
test('la privacy dichiara posizione, memoria locale e città inviata all API', () => {
  const sezioneDati = PRIVACY_SECTIONS.find((sezione) => sezione.id === 'dati');
  const testi = [testoUnito([sezioneDati]), leggiDocumento('privacy-policy.md')];

  for (const testo of testi) {
    expect(testo).toContain('al primo avvio');
    expect(testo).toContain('Usa la mia posizione');
    expect(testo).not.toContain('solo se scegli');
    expect(testo).toContain('coordinate');
    expect(testo).toContain('restano sul dispositivo');
    expect(testo).toContain('preferiti');
    expect(testo).toContain('memoria locale');
    expect(testo).toContain('localStorage');
    expect(testo).toContain('nome della città o della regione');
    expect(testo).toContain('filtro della programmazione');
    expect(testo).toContain('nessuna coordinata');
  }
});

// Privacy 1.2 (2026-12-10): l'analisi è implementata nel codice ma resta spenta
// finché il backend non inietta un fornitore. Il test fissa che la policy dica
// la verità in entrambe le copie: nessuna misura attiva, nessun cookie oggi.
test("la privacy dichiara che oggi non c'e' alcuna misura di analisi", () => {
  const testi = [testoUnito(PRIVACY_SECTIONS), leggiDocumento('privacy-policy.md')];

  for (const testo of testi) {
    expect(testo).toContain('non attiva alcuna misura di analisi');
    expect(testo).toContain('cookie');
    expect(testo).toContain('senza identificatori personali');
  }
});

// Regressione del referto 2026-12-08: la retention dichiarata deve essere
// quella reale del fornitore (Fly.io, 7 giorni), non un meccanismo nostro.
test('la retention dei log è quella del fornitore, non 30 giorni', () => {
  const privacy = testoUnito(PRIVACY_SECTIONS);

  expect(privacy).not.toMatch(/30 giorni/i);
  expect(privacy).toMatch(/7 giorni/i);
});

// Regressione del referto 2026-12-08: ogni host raggiunto dal dispositivo è
// nominato tra i destinatari (API, CDN della mappa, riquadri, locandine).
test('i destinatari nominano il CDN della mappa e gli host delle locandine', () => {
  const privacy = testoUnito(PRIVACY_SECTIONS);

  expect(privacy).toContain('Fly.io');
  expect(privacy).toContain('unpkg.com');
  expect(privacy).toContain('image.tmdb.org');
  expect(privacy).toContain('storage.googleapis.com');
  expect(privacy).toContain('OpenFreeMap');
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

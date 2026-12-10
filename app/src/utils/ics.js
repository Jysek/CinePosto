// Costruzione del file .ics di un singolo spettacolo (decisione A5: un file
// reale, non un link a un servizio). La parte pura si può testare senza
// dispositivo; il salvataggio usa il foglio di condivisione su telefono e un
// download sul web.
import { filmWebUrl } from './share';

const CRLF = '\r\n';
const LINE_LIMIT = 75;
const FOLD_CONTINUATION = ' ';
const PRODUCT_ID = '-//CinePosto//Programmazione cinema//IT';
const UID_DOMAIN = 'cineposto.fly.dev';
// Durata di ripiego quando il film non dichiara i minuti: un evento di due ore
// è meglio di un DTEND mancante, che alcuni calendari rifiutano.
const DEFAULT_DURATION_MINUTES = 120;
const MINUTES_PER_DAY = 24 * 60;
const DATE_PATTERN = /^(\d{4})-(\d{2})-(\d{2})$/;
const TIME_PATTERN = /^(\d{2}):(\d{2})$/;

// Escape RFC 5545: barra rovesciata, punto e virgola, virgola e a capo.
export function escapeIcsText(value) {
  return String(value ?? '')
    .replace(/\\/g, '\\\\')
    .replace(/;/g, '\\;')
    .replace(/,/g, '\\,')
    .replace(/\r?\n/g, '\\n');
}

// Piega le righe oltre 75 caratteri, come chiede il formato: il seguito di
// una riga lunga comincia con uno spazio.
function foldLine(line) {
  if (line.length <= LINE_LIMIT) return line;
  const parts = [line.slice(0, LINE_LIMIT)];
  let rest = line.slice(LINE_LIMIT);
  while (rest.length > 0) {
    parts.push(FOLD_CONTINUATION + rest.slice(0, LINE_LIMIT - 1));
    rest = rest.slice(LINE_LIMIT - 1);
  }
  return parts.join(CRLF);
}

// Data e ora locali nel formato "floating" di iCalendar (senza Z): il cinema
// è in Italia e l'utente è in Italia, quindi l'ora del foglio è quella giusta
// anche quando il telefono è in un altro fuso. Lancia su input non valido:
// meglio un errore rumoroso che un evento alla data sbagliata.
export function icsDateTime(date, time) {
  const dateMatch = String(date || '').match(DATE_PATTERN);
  const timeMatch = String(time || '').match(TIME_PATTERN);
  if (!dateMatch || !timeMatch) {
    throw new Error('Data o orario dello spettacolo non validi');
  }
  const [, year, month, day] = dateMatch;
  const [, hours, minutes] = timeMatch;
  if (Number(hours) > 23 || Number(minutes) > 59) {
    throw new Error('Orario dello spettacolo non valido');
  }
  return { stamp: `${year}${month}${day}`, hours: Number(hours), minutes: Number(minutes) };
}

// Aggiunge i minuti della durata e torna al formato AAAAMMDDTHHMMSS.
function endStamp(start, durationMinutes) {
  const total =
    start.hours * 60 + start.minutes + (Number.isFinite(durationMinutes)
      ? Math.max(1, durationMinutes)
      : DEFAULT_DURATION_MINUTES);
  const days = Math.floor(total / MINUTES_PER_DAY);
  const minutesInDay = total - days * MINUTES_PER_DAY;
  const hours = String(Math.floor(minutesInDay / 60)).padStart(2, '0');
  const minutes = String(minutesInDay % 60).padStart(2, '0');
  if (days === 0) return `${start.stamp}T${hours}${minutes}00`;
  // Spettacolo a cavallo della mezzanotte: il giorno dopo, data calcolata in
  // UTC sul solo stamp per non dipendere dal fuso del dispositivo.
  const base = new Date(
    Number(start.stamp.slice(0, 4)),
    Number(start.stamp.slice(4, 6)) - 1,
    Number(start.stamp.slice(6, 8))
  );
  base.setDate(base.getDate() + days);
  const y = base.getFullYear();
  const m = String(base.getMonth() + 1).padStart(2, '0');
  const d = String(base.getDate()).padStart(2, '0');
  return `${y}${m}${d}T${hours}${minutes}00`;
}

// DTSTAMP in UTC, come da formato.
function utcStamp(now) {
  const iso = new Date(now).toISOString(); // 2026-12-10T08:00:00.000Z
  return `${iso.slice(0, 4)}${iso.slice(5, 7)}${iso.slice(8, 10)}T${iso.slice(11, 13)}${iso.slice(14, 16)}${iso.slice(17, 19)}Z`;
}

// Evento per uno spettacolo scelto: titolo, sala, indirizzo e link al film.
export function buildIcs({ film, cinema, date, time, now = Date.now() }) {
  if (!film || !film.title) throw new Error('Film mancante per il calendario');
  if (!cinema || !cinema.name) throw new Error('Cinema mancante per il calendario');

  const start = icsDateTime(date, time);
  const dtStart = `${start.stamp}T${String(start.hours).padStart(2, '0')}${String(
    start.minutes
  ).padStart(2, '0')}00`;
  const dtEnd = endStamp(start, film.runtime_minutes);
  const summary = escapeIcsText(`${film.title} - ${cinema.name}`);
  const location = escapeIcsText(
    [cinema.name, cinema.address].filter(Boolean).join(', ')
  );
  const description = escapeIcsText(
    `Spettacolo delle ${time} del ${date}. Orari e sale su CinePosto: ${filmWebUrl(
      film.id
    )}`
  );
  const uid = escapeIcsText(
    `cineposto-${film.id}-${cinema.slug || 'cinema'}-${date}-${String(time).replace(':', '')}@${UID_DOMAIN}`
  );

  const lines = [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    `PRODID:${PRODUCT_ID}`,
    'CALSCALE:GREGORIAN',
    'METHOD:PUBLISH',
    'BEGIN:VEVENT',
    `UID:${uid}`,
    `DTSTAMP:${utcStamp(now)}`,
    `DTSTART:${dtStart}`,
    `DTEND:${dtEnd}`,
    `SUMMARY:${summary}`,
    `LOCATION:${location}`,
    `DESCRIPTION:${description}`,
    'END:VEVENT',
    'END:VCALENDAR',
  ];

  return lines.map(foldLine).join(CRLF) + CRLF;
}

// Nome file stabile: lo stesso evento non genera doppioni sul dispositivo.
export function icsFileName(film, cinema, date) {
  const filmId = (film && film.id) || 'film';
  const slug = (cinema && cinema.slug) || 'cinema';
  return `cineposto-${filmId}-${slug}-${date}.ics`;
}

// Web: download diretto del file. Un service di calendario esterno non serve
// e non aggiungerebbe una terza parte da dichiarare.
export function downloadIcsWeb(content, fileName) {
  const blob = new Blob([content], { type: 'text/calendar;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = fileName;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

// Telefono: file nella cache e foglio di condivisione del sistema, così il
// calendario di iOS/Android può importarlo.
export async function shareIcsFile(content, fileName) {
  // Require lazy: expo-file-system non deve essere caricato sul web, dove il
  // download passa da downloadIcsWeb.
  const { File, Paths } = require('expo-file-system');
  const Sharing = require('expo-sharing');
  const file = new File(Paths.cache, fileName);
  if (file.exists) file.delete();
  file.create({ intermediates: true });
  file.write(content);
  if (!(await Sharing.isAvailableAsync())) {
    throw new Error('Condivisione file non disponibile su questo dispositivo');
  }
  await Sharing.shareAsync(file.uri, {
    mimeType: 'text/calendar',
    UTI: 'com.apple.ical.ics',
    dialogTitle: 'Aggiungi al calendario',
  });
}

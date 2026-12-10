// Condivisione di un film: un messaggio con titolo e link web assoluto.
// Sul telefono apre il foglio di condivisione del sistema; sul web usa la
// Web Share API e, quando il browser non ce l'ha (desktop), copia il link
// negli appunti. Nessun servizio di terze parti nuova.
import { Platform, Share } from 'react-native';

// Dominio del web pubblico (decisione P12): si resta su Fly finché non
// arriveranno donazioni per un dominio dedicato. Override per le prove.
export const WEB_BASE =
  process.env.EXPO_PUBLIC_WEB_BASE || 'https://cineposto.fly.dev';

// URL assoluto del dettaglio film. Senza id torna la radice: un link rotto
// non deve diventare "https://.../film/undefined".
export function filmWebUrl(filmId) {
  if (filmId === undefined || filmId === null || filmId === '') return WEB_BASE;
  return `${WEB_BASE}/film/${filmId}`;
}

// Testo condiviso: titolo leggibile e URL assoluto, apribile da chi lo riceve.
export function buildShareMessage(film) {
  const title = (film && film.title) || 'Film';
  return `${title} al cinema: orari e sale su CinePosto.\n${filmWebUrl(film && film.id)}`;
}

export async function shareFilm(film) {
  const message = buildShareMessage(film);

  const hasWebShare =
    Platform.OS === 'web' &&
    typeof navigator !== 'undefined' &&
    typeof navigator.share === 'function';

  if (Platform.OS === 'web' && !hasWebShare) {
    try {
      await navigator.clipboard.writeText(message);
      return { shared: false, copied: true, message };
    } catch (error) {
      console.warn('Copia del link non riuscita:', error.message);
      return { shared: false, copied: false, message };
    }
  }

  await Share.share({ title: (film && film.title) || 'CinePosto', message });
  return { shared: true, copied: false, message };
}

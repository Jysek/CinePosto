// Client HTTP verso il backend CinePosto (film, cinema, spettacoli) +
// gestione dei preferiti in locale tramite AsyncStorage.
import AsyncStorage from '@react-native-async-storage/async-storage';
import { API_BASE } from '../constants/config';

// Costruisce '?chiave=valore&...' saltando i parametri vuoti.
// Non usiamo new URL(): su React Native url.searchParams non è affidabile.
const buildQuery = (params) => {
  const parts = Object.entries(params)
    .filter(([, v]) => v !== undefined && v !== null && v !== '')
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`);
  return parts.length > 0 ? `?${parts.join('&')}` : '';
};

// Film
export const getFilmsToday = async () => {
  const res = await fetch(`${API_BASE}/film/oggi`);
  if (!res.ok) throw new Error('Errore nel caricamento film');
  return res.json();
};

export const searchFilms = async (query) => {
  const res = await fetch(`${API_BASE}/film/search?q=${encodeURIComponent(query)}`);
  if (!res.ok) throw new Error('Errore nella ricerca');
  return res.json();
};

export const getFilmById = async (id) => {
  const res = await fetch(`${API_BASE}/film/${id}`);
  if (res.status === 404) throw new Error('Film non trovato');
  if (!res.ok) throw new Error('Errore nel caricamento del film');
  return res.json();
};

// Cinema
// Il backend pagina (default 200): con 400 sale una sola pagina perderebbe
// cinema in silenzio, quindi si usa lo stesso helper di getShowings.
export const getCinemas = async (filters = {}) =>
  fetchAllPages('/cinema', filters, 'Errore nel caricamento cinema');

export const getCinemaBySlug = async (slug) => {
  const res = await fetch(`${API_BASE}/cinema/${slug}`);
  if (!res.ok) throw new Error('Cinema non trovato');
  return res.json();
};

export const getCinemaShowings = async (slug, dateFrom, dateTo) => {
  const query = buildQuery({ date_from: dateFrom, date_to: dateTo });
  const res = await fetch(`${API_BASE}/cinema/${slug}/showings${query}`);
  if (!res.ok) throw new Error('Errore nel caricamento programmazione');
  return res.json();
};

// Showings
export const getShowingsToday = async () => {
  const res = await fetch(`${API_BASE}/showings`);
  if (!res.ok) throw new Error('Errore nel caricamento spettacoli');
  return res.json();
};

// Tetto di sicurezza: il backend espone il totale in X-Total-Count e le
// pagine sono da 500 righe; 20 pagine fermano un totale incoerente senza
// trasformare un errore in un ciclo infinito.
const MAX_LIST_PAGES = 20;
const SHOWINGS_ERROR = 'Errore nel caricamento spettacoli';

// Legge X-Total-Count come intero non negativo; null se manca o non e' valido.
const readTotalCount = (res) => {
  const raw = res.headers?.get ? res.headers.get('X-Total-Count') : null;
  if (raw === null || raw === undefined || String(raw).trim() === '') return null;
  const total = Number(raw);
  return Number.isInteger(total) && total >= 0 ? total : null;
};

// Scarica tutte le pagine di una lista: la prima senza offset, poi con
// offset=items.length finche' il totale non e' raggiunto. Se l'header manca
// (o non e' un numero) resta il comportamento storico: solo la prima pagina.
const fetchAllPages = async (path, filters, errorMessage) => {
  const fetchPage = (offset) => {
    const params = offset === undefined ? filters : { ...filters, offset };
    return fetch(`${API_BASE}${path}${buildQuery(params)}`);
  };

  const firstRes = await fetchPage(undefined);
  if (!firstRes.ok) throw new Error(errorMessage);
  const firstPage = await firstRes.json();
  if (!Array.isArray(firstPage)) return firstPage;

  const total = readTotalCount(firstRes);
  if (total === null) return firstPage;

  let items = firstPage.slice();
  let pages = 1;
  while (items.length > 0 && items.length < total && pages < MAX_LIST_PAGES) {
    const res = await fetchPage(items.length);
    if (!res.ok) throw new Error(errorMessage);
    const page = await res.json();
    pages += 1;
    if (!Array.isArray(page) || page.length === 0) break;
    items = items.concat(page);
  }
  return items;
};

export const getShowings = async (filters = {}) =>
  fetchAllPages('/showings', filters, SHOWINGS_ERROR);

// Stato del dataset: conteggi e freschezza dei dati. Pubblico, nessun token.
export const getDatasetInfo = async () => {
  const res = await fetch(`${API_BASE}/dataset`);
  if (!res.ok) throw new Error('Errore nel caricamento dello stato dei dati');
  return res.json();
};

// Preferiti (locali con AsyncStorage)
const FAVORITES_KEY = '@cineposto_favorites';
// Decisione P8: i preferiti sono cinema, non film, e vivono solo sul
// dispositivo. Chiave separata: i vecchi preferiti film restano leggibili.
const FAVORITE_CINEMAS_KEY = '@cineposto_favorite_cinemas';

export const getFavorites = async () => {
  try {
    const json = await AsyncStorage.getItem(FAVORITES_KEY);
    return json ? JSON.parse(json) : [];
  } catch {
    return [];
  }
};

export const addFavorite = async (filmId) => {
  const favorites = await getFavorites();
  if (!favorites.includes(filmId)) {
    favorites.push(filmId);
    await AsyncStorage.setItem(FAVORITES_KEY, JSON.stringify(favorites));
  }
};

export const removeFavorite = async (filmId) => {
  const favorites = await getFavorites();
  const updated = favorites.filter((id) => id !== filmId);
  await AsyncStorage.setItem(FAVORITES_KEY, JSON.stringify(updated));
};

export const isFavorite = async (filmId) => {
  const favorites = await getFavorites();
  return favorites.includes(filmId);
};

// Preferiti cinema: elenco di slug, nessun account e nessuna rete.
// Uno storage illeggibile vale "nessun preferito" invece di rompere la mappa.
export const getFavoriteCinemas = async () => {
  try {
    const json = await AsyncStorage.getItem(FAVORITE_CINEMAS_KEY);
    const parsed = json ? JSON.parse(json) : [];
    return Array.isArray(parsed) ? parsed.filter((slug) => typeof slug === 'string') : [];
  } catch {
    return [];
  }
};

export const addFavoriteCinema = async (slug) => {
  if (!slug) return false;
  const favorites = await getFavoriteCinemas();
  if (favorites.includes(slug)) return false;
  await AsyncStorage.setItem(
    FAVORITE_CINEMAS_KEY,
    JSON.stringify([...favorites, slug])
  );
  return true;
};

export const removeFavoriteCinema = async (slug) => {
  const favorites = await getFavoriteCinemas();
  const updated = favorites.filter((item) => item !== slug);
  await AsyncStorage.setItem(FAVORITE_CINEMAS_KEY, JSON.stringify(updated));
  return updated.length !== favorites.length;
};

// Restituisce lo stato dopo il cambio: true se la sala ora e' preferita.
export const toggleFavoriteCinema = async (slug) => {
  const favorites = await getFavoriteCinemas();
  if (favorites.includes(slug)) {
    await removeFavoriteCinema(slug);
    return false;
  }
  await addFavoriteCinema(slug);
  return true;
};

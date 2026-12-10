// Misura degli eventi sul client (passo 9 del ciclo v1-web-distribuzione).
// Il sink `globalThis.cinepostoAnalytics` non esiste in questo pacchetto: lo
// installerà il tag `ANALYTICS_SRC` iniettato dal backend, e solo quando quella
// variabile è valorizzata con un fornitore scelto. Oggi è spenta: gli eventi
// vengono scartati e non escono dal dispositivo. Questo modulo non usa cookie,
// localStorage né richieste di rete.

export const ANALYTICS_EVENTS = Object.freeze({
  FILM_OPEN: 'film_open',
  BUY_CLICK: 'buy_click',
  SHARE: 'share',
  CITY_CHANGE: 'city_change',
});

// Chiavi ammesse nel payload: dati pubblici e aggregabili. Email, indirizzi IP,
// nomi e identificatori del dispositivo restano fuori per costruzione, perché
// qualunque altra chiave viene ignorata.
export const ALLOWED_PROP_KEYS = ['filmId', 'cinemaSlug', 'city', 'region'];

// Tiene solo le chiavi ammesse con un valore scalare non vuoto. Array, oggetti,
// stringhe vuote e numeri non finiti vengono scartati: un payload sporco non
// deve raggiungere il fornitore.
export function sanitizeProps(props = {}) {
  const clean = {};
  if (!props || typeof props !== 'object' || Array.isArray(props)) return clean;

  for (const key of ALLOWED_PROP_KEYS) {
    if (!Object.prototype.hasOwnProperty.call(props, key)) continue;
    const value = props[key];
    if (typeof value === 'number') {
      if (Number.isFinite(value)) clean[key] = value;
      continue;
    }
    if (typeof value === 'string' && value.trim() !== '') clean[key] = value;
  }

  return clean;
}

// Invia un evento al sink se esiste ed è uno dei quattro ammessi. Non solleva
// mai: un fornitore rotto non deve rompere la UI, e senza sink (analisi spenta)
// torna false senza errori.
export function trackEvent(name, props = {}) {
  try {
    if (!Object.values(ANALYTICS_EVENTS).includes(name)) return false;
    const sink = globalThis.cinepostoAnalytics;
    if (!sink || typeof sink.track !== 'function') return false;
    sink.track(name, sanitizeProps(props));
    return true;
  } catch (error) {
    console.warn('Evento di analisi non inviato:', error?.message || error);
    return false;
  }
}

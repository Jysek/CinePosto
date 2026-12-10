// Funzioni pure sul contesto città: elenco delle città presenti nel catalogo
// cinema, filtro per l'API, inquadratura della mappa e etichetta da mostrare.
// Nessuna dipendenza da React né dalla rete: si testano con array finti.

// Scope vuoto: nessuna città scelta. Un solo oggetto condiviso, mai mutato.
export const EMPTY_SCOPE = Object.freeze({ city: null, region: null });

// True se lo scope indica una città o una regione: senza, l'app non sa cosa
// mostrare e chiede di scegliere (decisione A1 del brief).
export function hasScope(scope) {
  return Boolean(scope && (scope.city || scope.region));
}

// Legge uno scope salvato in storage: scarta JSON sporco o forme inattese,
// così un valore corrotto non manda la home in uno stato impossibile.
export function parseScope(raw) {
  if (typeof raw !== 'string' || raw.trim() === '') return EMPTY_SCOPE;
  let value;
  try {
    value = JSON.parse(raw);
  } catch {
    return EMPTY_SCOPE;
  }
  if (!value || typeof value !== 'object' || Array.isArray(value)) return EMPTY_SCOPE;
  const city = typeof value.city === 'string' && value.city.trim() ? value.city.trim() : null;
  const region = typeof value.region === 'string' && value.region.trim() ? value.region.trim() : null;
  if (!city && !region) return EMPTY_SCOPE;
  return { city, region };
}

// Elenco delle città del catalogo, raggruppabile per regione: una voce per
// città con il numero di sale, in ordine di regione e poi di città. Le sale
// senza città o coordinate restano fuori: non possono entrare in nessuno scope.
export function listCities(cinemas = []) {
  const counts = new Map();
  cinemas.forEach((cinema) => {
    if (!cinema || !cinema.city) return;
    const region = cinema.region || null;
    const key = `${cinema.city}\u0000${region || ''}`;
    counts.set(key, {
      city: cinema.city,
      region,
      count: (counts.get(key)?.count || 0) + 1,
    });
  });
  return [...counts.values()].sort(
    (a, b) =>
      (a.region || '').localeCompare(b.region || '', 'it') ||
      a.city.localeCompare(b.city, 'it')
  );
}

// Sale dentro lo scope scelto: città esatta oppure regione intera.
export function cinemasInScope(cinemas = [], scope = EMPTY_SCOPE) {
  if (!hasScope(scope)) return [];
  if (scope.city) return cinemas.filter((cinema) => cinema.city === scope.city);
  return cinemas.filter((cinema) => cinema.region === scope.region);
}

// Parametri per l'API: al server va solo lo slug del contesto (città o
// regione), mai una coordinata. Le coordinate vivono solo sul dispositivo.
export function scopeFilters(scope = EMPTY_SCOPE) {
  if (scope.city) return { city: scope.city };
  if (scope.region) return { region: scope.region };
  return {};
}

// Etichetta del contesto mostrata sempre in chiaro (decisione A7): il nome
// della città, oppure quello della regione quando si guarda l'ambito intero.
export function scopeLabel(scope = EMPTY_SCOPE) {
  if (!hasScope(scope)) return '';
  return scope.city || scope.region;
}

// Centro dello scope per l'inquadratura della mappa: media delle coordinate
// delle sale dell'ambito. null quando non c'è nulla su cui centrare.
export function scopeCenter(cinemas = []) {
  const valid = cinemas.filter(
    (cinema) => Number.isFinite(cinema?.lat) && Number.isFinite(cinema?.lon)
  );
  if (valid.length === 0) return null;
  const sum = valid.reduce(
    (acc, cinema) => ({ lat: acc.lat + cinema.lat, lon: acc.lon + cinema.lon }),
    { lat: 0, lon: 0 }
  );
  return { lat: sum.lat / valid.length, lon: sum.lon / valid.length };
}

// Calcolo della città più vicina, interamente sul dispositivo (decisione A2):
// prende le coordinate lette da expo-location e il catalogo cinema già
// scaricato, e restituisce solo il nome di città e regione. Nessuna
// coordinata esce da qui, quindi nessuna coordinata può finire in una
// richiesta HTTP.

// Raggio medio terrestre in chilometri: basta per scegliere una città, non è
// un calcolo geodetico di precisione.
const EARTH_RADIUS_KM = 6371;
const DEGREES_TO_RADIANS = Math.PI / 180;

// Distanza in linea d'aria tra due punti { latitude, longitude }.
export function haversineKm(a, b) {
  const dLat = (b.latitude - a.latitude) * DEGREES_TO_RADIANS;
  const dLon = (b.longitude - a.longitude) * DEGREES_TO_RADIANS;
  const lat1 = a.latitude * DEGREES_TO_RADIANS;
  const lat2 = b.latitude * DEGREES_TO_RADIANS;
  const h =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLon / 2) ** 2;
  return 2 * EARTH_RADIUS_KM * Math.asin(Math.sqrt(h));
}

// Città della sala più vicina alle coordinate date, oppure null se il
// catalogo non ha nessuna sala con coordinate valide. `coords` arriva da
// expo-location e non viene mai restituito né salvato.
export function nearestCity(cinemas = [], coords) {
  if (!coords || !Number.isFinite(coords.latitude) || !Number.isFinite(coords.longitude)) {
    return null;
  }
  const position = { latitude: coords.latitude, longitude: coords.longitude };
  let best = null;
  cinemas.forEach((cinema) => {
    if (
      !cinema ||
      !cinema.city ||
      !Number.isFinite(cinema.lat) ||
      !Number.isFinite(cinema.lon)
    ) {
      return;
    }
    const distanceKm = haversineKm(position, {
      latitude: cinema.lat,
      longitude: cinema.lon,
    });
    if (!best || distanceKm < best.distanceKm) {
      best = {
        city: cinema.city,
        region: cinema.region || null,
        distanceKm,
      };
    }
  });
  return best;
}

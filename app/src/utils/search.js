// Ricerca testuale senza accenti, condivisa dai filtri dell'app.
// L'utente digita "citta" o "melies" e deve trovare "Citta'" e "Melies" con
// l'accento: la normalizzazione NFD separa i segni diacritici dalla lettera
// base, poi li si rimuove. Nessuna dipendenza da React: funzioni pure.

// Normalizza un valore in stringa confrontabile: nessun accento, minuscole.
// NFD + rimozione del blocco Unicode dei segni combinanti (U+0300-U+036F).
export function normalizeText(value) {
  return String(value ?? '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase();
}

// Vero se `text` contiene `query` ignorando accenti e maiuscole.
// Query vuota (o fatta di soli spazi) non filtra nulla: mostra tutto.
export function matchesQuery(text, query) {
  const needle = normalizeText(query).trim();
  if (!needle) return true;
  return normalizeText(text).includes(needle);
}

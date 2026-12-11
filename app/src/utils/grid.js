// Regola delle colonne della griglia di locandine.
// Vive fuori da MovieGrid per poterla testare da sola: il componente si limita
// a misurare il contenitore, il calcolo delle colonne e' logica pura.

// Larghezza minima perche' una card resti leggibile. Sotto questa soglia il
// poster si stringe troppo: meglio una colonna in meno.
export const MIN_CARD_WIDTH = 160;

// Estremi: su un telefono non si scende sotto 3 colonne (la prima riga deve
// restare sopra la tab bar), su desktop non si sale oltre 6 per non rendere le
// locandine francobolli.
export const MIN_COLUMNS = 3;
export const MAX_COLUMNS = 6;

// Colonne in base alla larghezza disponibile del contenitore.
// Larghezze non valide (undefined, NaN, <= 0) tornano al minimo: senza questa
// guardia `Math.floor(undefined / 160)` produrrebbe NaN e la griglia sparirebbe.
export function gridColumns(width) {
  if (typeof width !== 'number' || !Number.isFinite(width) || width <= 0) {
    return MIN_COLUMNS;
  }
  const fit = Math.floor(width / MIN_CARD_WIDTH);
  return Math.max(MIN_COLUMNS, Math.min(MAX_COLUMNS, fit));
}

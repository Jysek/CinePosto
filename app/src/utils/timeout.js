// Attesa massima su un'operazione che può non rispondere (permesso di
// posizione, rete): oltre il limite si fallisce in modo controllato invece di
// lasciare l'app su uno spinner per sempre.
export function withTimeout(promise, ms, reason = 'timeout') {
  let timer;
  const timeout = new Promise((resolve, reject) => {
    timer = setTimeout(() => reject(new Error(reason)), ms);
  });
  return Promise.race([promise, timeout]).finally(() => clearTimeout(timer));
}

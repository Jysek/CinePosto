// Rilevamento dello stato offline per le schermate dati.
// Su web usa navigator.onLine e gli eventi online/offline; su nativo, dove
// navigator.onLine può mancare, resta online (nessun falso allarme).
import { useEffect, useState } from 'react';

export function isOfflineNow(navigatorLike = globalThis.navigator) {
  return navigatorLike?.onLine === false;
}

export function useNetworkStatus() {
  const [offline, setOffline] = useState(() => isOfflineNow());

  useEffect(() => {
    if (typeof globalThis.addEventListener !== 'function') return undefined;
    const goOnline = () => setOffline(false);
    const goOffline = () => setOffline(true);
    globalThis.addEventListener('online', goOnline);
    globalThis.addEventListener('offline', goOffline);
    return () => {
      if (typeof globalThis.removeEventListener !== 'function') return;
      globalThis.removeEventListener('online', goOnline);
      globalThis.removeEventListener('offline', goOffline);
    };
  }, []);

  return offline;
}

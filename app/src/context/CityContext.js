// Contesto della città corrente (decisione A7): un solo posto che sa quale
// città o regione si sta guardando, la ricorda tra un avvio e l'altro e
// risolve la posizione sul dispositivo. Le coordinate lette da expo-location
// servono solo a scegliere una città: non vengono salvate né spedite.
import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';
import * as Location from 'expo-location';
import { getCinemas } from '../api/api';
import {
  EMPTY_SCOPE,
  hasScope,
  listCities,
  parseScope,
} from '../utils/cities';
import { nearestCity } from '../utils/nearestCity';
import { withTimeout } from '../utils/timeout';

export const CITY_STORAGE_KEY = '@cineposto_city';
export const LOCATION_ASKED_KEY = '@cineposto_location_asked';
const ASKED_VALUE = 'true';
// Il permesso di posizione può restare appeso (prompt ignorato): oltre questo
// limite l'app smette di aspettare e passa alla scelta manuale.
const LOCATION_TIMEOUT_MS = 10000;

const CityContext = createContext(null);

// Legge città e preferenza sulla posizione in una sola lettura. Un errore di
// storage non blocca l'avvio: si riparte dal primo avvio e si registra il motivo.
async function readStoredCity() {
  try {
    const pairs = await AsyncStorage.multiGet([CITY_STORAGE_KEY, LOCATION_ASKED_KEY]);
    const stored = Object.fromEntries(pairs);
    return {
      city: stored[CITY_STORAGE_KEY] || null,
      asked: stored[LOCATION_ASKED_KEY] === ASKED_VALUE,
    };
  } catch (error) {
    console.warn('Contesto città non leggibile:', error.message);
    return { city: null, asked: false };
  }
}

export function CityProvider({ children }) {
  const [scope, setScope] = useState(EMPTY_SCOPE);
  const [ready, setReady] = useState(false);
  const [catalog, setCatalog] = useState([]);
  const [catalogStatus, setCatalogStatus] = useState('loading');
  const [catalogError, setCatalogError] = useState(null);
  const [locating, setLocating] = useState(false);
  // Copia sempre aggiornata del catalogo: `locate` è una callback stabile e
  // non deve dipendere dall'array (altrimenti cambierebbe a ogni fetch).
  const catalogRef = useRef([]);
  // Ogni scelta manuale incrementa il contatore: `locate` lo confronta per
  // non sovrascrivere una città scelta mentre la posizione era in corso.
  const manualChoiceRef = useRef(0);

  const saveScope = useCallback(async (next) => {
    setScope(next);
    try {
      await AsyncStorage.setItem(CITY_STORAGE_KEY, JSON.stringify(next));
    } catch (error) {
      // La città resta valida in memoria: al prossimo avvio si richiederà.
      console.warn('Città non salvata:', error.message);
    }
  }, []);

  const loadCatalog = useCallback(async () => {
    setCatalogStatus('loading');
    setCatalogError(null);
    try {
      const cinemas = await getCinemas();
      catalogRef.current = cinemas;
      setCatalog(cinemas);
      setCatalogStatus('ready');
      return cinemas;
    } catch (error) {
      setCatalogError(error.message);
      setCatalogStatus('error');
      return null;
    }
  }, []);

  const markLocationAsked = useCallback(async () => {
    try {
      await AsyncStorage.setItem(LOCATION_ASKED_KEY, ASKED_VALUE);
    } catch (error) {
      console.warn('Preferenza sulla posizione non salvata:', error.message);
    }
  }, []);

  // Legge la posizione una volta e la converte in città. Nessun effetto
  // collaterale: il salvataggio avviene solo se il tentativo arriva in tempo.
  const readDeviceCity = useCallback(async () => {
    const permission = await Location.requestForegroundPermissionsAsync();
    if (!permission.granted) return { ok: false, reason: 'denied' };
    const position = await Location.getCurrentPositionAsync({
      accuracy: Location.Accuracy.Balanced,
    });
    const cinemas = catalogRef.current.length
      ? catalogRef.current
      : await loadCatalog();
    if (!cinemas) return { ok: false, reason: 'catalog' };
    const nearest = nearestCity(cinemas, position.coords);
    if (!nearest) return { ok: false, reason: 'no-cities' };
    return {
      ok: true,
      scope: { city: nearest.city, region: nearest.region },
    };
  }, [loadCatalog]);

  // Chiede il permesso, legge la posizione una volta e la converte in città.
  // Non solleva mai: un permesso negato è un esito normale, non un errore.
  const locate = useCallback(
    async () => {
      // Cattura il contatore prima dell'attesa: se nel frattempo l'utente
      // sceglie a mano, il risultato della posizione non salva nulla.
      const manualChoices = manualChoiceRef.current;
      setLocating(true);
      try {
        const result = await withTimeout(
          readDeviceCity(),
          LOCATION_TIMEOUT_MS,
          'timeout'
        );
        if (!result.ok) return result;
        if (manualChoiceRef.current !== manualChoices) return result;
        await saveScope(result.scope);
        return result;
      } catch (error) {
        return {
          ok: false,
          reason: error.message === 'timeout' ? 'timeout' : 'error',
          message: error.message,
        };
      } finally {
        setLocating(false);
      }
    },
    [readDeviceCity, saveScope]
  );

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const stored = await readStoredCity();
      if (cancelled) return;

      const storedScope = parseScope(stored.city);
      if (hasScope(storedScope)) {
        // Città già scelta: si mostra subito, il catalogo serve al picker e alla mappa.
        setScope(storedScope);
        setReady(true);
        loadCatalog();
        return;
      }

      if (stored.asked) {
        // Posizione già rifiutata una volta: non si insiste (criterio 3 del brief).
        setReady(true);
        loadCatalog();
        return;
      }

      // Il primo paint non aspetta né il catalogo né il permesso di posizione:
      // l'invito a scegliere la città è subito leggibile, il catalogo e la
      // posizione arrivano dopo. Senza questo, un prompt ignorato blocca la
      // Home per dieci secondi (timeout della posizione).
      setReady(true);
      const cinemas = await loadCatalog();
      if (cancelled) return;
      if (cinemas) {
        const result = await locate();
        if (cancelled) return;
        if (!result.ok) await markLocationAsked();
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [loadCatalog, locate, markLocationAsked]);

  const chooseCity = useCallback(
    (city, region) => {
      manualChoiceRef.current += 1;
      return saveScope({ city, region: region || null });
    },
    [saveScope]
  );

  const chooseRegion = useCallback(
    (region) => {
      manualChoiceRef.current += 1;
      return saveScope({ city: null, region });
    },
    [saveScope]
  );

  const clearScope = useCallback(async () => {
    setScope(EMPTY_SCOPE);
    try {
      await AsyncStorage.removeItem(CITY_STORAGE_KEY);
    } catch (error) {
      console.warn('Città non cancellata:', error.message);
    }
  }, []);

  const value = useMemo(
    () => ({
      scope,
      ready,
      cities: listCities(catalog),
      catalog,
      catalogStatus,
      catalogError,
      locating,
      chooseCity,
      chooseRegion,
      clearScope,
      locate,
      refreshCatalog: loadCatalog,
    }),
    [
      scope,
      ready,
      catalog,
      catalogStatus,
      catalogError,
      locating,
      chooseCity,
      chooseRegion,
      clearScope,
      locate,
      loadCatalog,
    ]
  );

  return <CityContext.Provider value={value}>{children}</CityContext.Provider>;
}

// Hook di accesso al contesto: fallire subito è meglio di una schermata
// silenziosamente senza città.
export function useCity() {
  const value = useContext(CityContext);
  if (!value) {
    throw new Error('useCity deve essere usato dentro CityProvider');
  }
  return value;
}

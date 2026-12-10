// Schermata "Località": mappa dei cinema + elenco con indirizzi, ognuno
// apribile in Google Maps. I cinema arrivano dall'API; i preferiti sono
// cinema (non film), salvati solo sul dispositivo, e filtrano mappa ed elenco.
import React, { useState, useEffect } from 'react';
import { View, Text, Image, StyleSheet, StatusBar, TouchableOpacity, Platform, ActivityIndicator, ScrollView } from 'react-native';
import Ionicons from '@react-native-vector-icons/ionicons';
import { Asset } from 'expo-asset';
import CinemaMap from '../components/CinemaMap';
import CinemaBadge from '../components/CinemaBadge';
import Colors from '../constants/colors';
import { CINEMA_LOGOS, cinemaColor } from '../constants/cinemas';
import { getCinemas, getFavoriteCinemas, toggleFavoriteCinema } from '../api/api';
import { openCinemaInMaps } from '../utils/mapsUrl';

// Converte il logo in data URI per incorporarlo nell'HTML della mappa.
// Usa fetch + FileReader (funzionano su iOS, Android e web) invece di
// expo-file-system, le cui funzioni legacy non esistono più in SDK 54.
// Il FileReader imposta da solo il MIME type corretto.
async function assetToDataUri(assetModule) {
  const asset = Asset.fromModule(assetModule);
  await asset.downloadAsync().catch(() => {});
  const uri = asset.localUri || asset.uri;
  try {
    const blob = await (await fetch(uri)).blob();
    return await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onloadend = () => resolve(reader.result);
      reader.onerror = reject;
      reader.readAsDataURL(blob);
    });
  } catch {
    return uri;
  }
}

export default function LocationTab({ route }) {
  const [cinemas, setCinemas] = useState([]);
  const [favorites, setFavorites] = useState([]);
  const [onlyFavorites, setOnlyFavorites] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  // Sala arrivata da un deep link (/cinema/:slug): si evidenzia nell'elenco.
  const highlightedSlug = route?.params?.slug || null;
  useEffect(() => {
    (async () => {
      try {
        setError(null);
        // Catalogo e preferiti in parallelo: i preferiti sono locali e non
        // devono aspettare la rete per essere letti.
        const [data, storedFavorites] = await Promise.all([
          getCinemas(),
          getFavoriteCinemas(),
        ]);
        // Arricchisce ogni cinema con la presentazione (colore/logo) e con il
        // logo convertito in data URI per la mappa; i dati anagrafici restano
        // quelli dell'API (lat/lon piatti).
        const enriched = await Promise.all(
          data.map(async (c) => {
            const logo = CINEMA_LOGOS[c.slug];
            return {
              ...c,
              color: cinemaColor(c.slug),
              logoDataUri: logo ? await assetToDataUri(logo) : null,
            };
          })
        );
        setCinemas(enriched);
        setFavorites(storedFavorites);
      } catch (e) {
        setError(e.message);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const openInMaps = (cinema) => openCinemaInMaps(cinema);

  // La stella aggiorna prima lo schermo e poi lo storage (il toggle torna lo
  // stato nuovo): si crea un array nuovo, l'elenco corrente non si muta.
  const toggleFavorite = async (slug) => {
    const isNowFavorite = await toggleFavoriteCinema(slug);
    setFavorites((current) =>
      isNowFavorite
        ? [...current.filter((item) => item !== slug), slug]
        : current.filter((item) => item !== slug)
    );
  };

  if (loading) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator size="large" color={Colors.primary} />
      </View>
    );
  }

  if (error) {
    return (
      <View style={styles.centered}>
        <Text style={styles.errorIcon}>⚠️</Text>
        <Text style={styles.errorTitle}>Errore di connessione</Text>
        <Text style={styles.errorText}>{error}</Text>
      </View>
    );
  }

  // "Solo preferiti" filtra insieme mappa ed elenco: una sala fuori dal
  // filtro non deve restare sulla mappa.
  const visibleCinemas = onlyFavorites
    ? cinemas.filter((cinema) => favorites.includes(cinema.slug))
    : cinemas;

  // Nome della sala del deep link per il cenno in cima all'elenco: senza,
  // l'utente non saprebbe perché quella riga è evidenziata.
  const linkedCinema = highlightedSlug
    ? cinemas.find((cinema) => cinema.slug === highlightedSlug)
    : null;

  // La mappa si aspetta `coords.latitude/longitude`: l'API fornisce lat/lon.
  const mapCinemas = visibleCinemas.map((c) => ({
    ...c,
    coords: { latitude: c.lat, longitude: c.lon },
  }));

  return (
    <View style={styles.container}>
      <StatusBar barStyle="light-content" />
      <View style={styles.header}>
        <Image source={require('../../assets/logo.png')} style={styles.logo} resizeMode="contain" />
      </View>
      {mapCinemas.length > 0 && <CinemaMap cinemas={mapCinemas} style={styles.map} />}

      <View style={styles.listPanel}>
        <View style={styles.panelHeader}>
          <Text style={styles.panelTitle}>Cinema in Umbria</Text>
          <TouchableOpacity
            testID="favorites-filter"
            style={[styles.favoritesFilter, onlyFavorites && styles.favoritesFilterActive]}
            onPress={() => setOnlyFavorites((value) => !value)}
            accessibilityRole="button"
            accessibilityLabel="Solo preferiti"
            accessibilityState={{ selected: onlyFavorites }}
          >
            <Ionicons
              name={onlyFavorites ? 'star' : 'star-outline'}
              size={16}
              color={onlyFavorites ? Colors.white : Colors.primary}
            />
            <Text
              style={[
                styles.favoritesFilterText,
                onlyFavorites && styles.favoritesFilterTextActive,
              ]}
            >
              Solo preferiti
            </Text>
          </TouchableOpacity>
        </View>
        {linkedCinema && (
          <Text style={styles.linkNotice} testID="cinema-link-notice">
            {`Cinema dal link: ${linkedCinema.name}`}
          </Text>
        )}
        {visibleCinemas.length === 0 ? (
          <Text style={styles.emptyText}>
            {onlyFavorites
              ? 'Nessun cinema preferito. Tocca la stella accanto a una sala.'
              : 'Nessun cinema disponibile'}
          </Text>
        ) : (
          // Con 8 cinema l'elenco non entra tutto: scorre, così la mappa resta
          // visibile invece di essere schiacciata a zero.
          <ScrollView showsVerticalScrollIndicator={false}>
            {visibleCinemas.map((cinema) => {
              const isFavorite = favorites.includes(cinema.slug);
              return (
                <TouchableOpacity
                  key={cinema.slug}
                  testID={`cinema-row-${cinema.slug}`}
                  style={[
                    styles.cinemaRow,
                    highlightedSlug === cinema.slug && styles.cinemaRowHighlighted,
                  ]}
                  onPress={() => openInMaps(cinema)}
                  activeOpacity={0.7}
                  accessibilityState={{ selected: highlightedSlug === cinema.slug }}
                >
                  <CinemaBadge
                    slug={cinema.slug}
                    name={cinema.name}
                    size={40}
                    accessibilityLabel={cinema.name}
                    style={styles.cinemaBadge}
                  />
                  <View style={styles.cinemaDetails}>
                    <Text style={styles.cinemaName}>{cinema.name}</Text>
                    <Text style={styles.cinemaAddress}>{cinema.address}</Text>
                  </View>
                  <TouchableOpacity
                    testID={`favorite-cinema-${cinema.slug}`}
                    onPress={() => toggleFavorite(cinema.slug)}
                    style={styles.favoriteButton}
                    accessibilityRole="button"
                    accessibilityLabel={
                      isFavorite
                        ? `Togli ${cinema.name} dai preferiti`
                        : `Aggiungi ${cinema.name} ai preferiti`
                    }
                    accessibilityState={{ selected: isFavorite }}
                  >
                    <Ionicons
                      name={isFavorite ? 'star' : 'star-outline'}
                      size={20}
                      color={isFavorite ? Colors.primary : Colors.gray}
                    />
                  </TouchableOpacity>
                  <Ionicons name="navigate-outline" size={20} color={Colors.primary} />
                </TouchableOpacity>
              );
            })}
          </ScrollView>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  centered: {
    flex: 1,
    backgroundColor: Colors.background,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 24,
  },
  errorIcon: {
    fontSize: 48,
    marginBottom: 12,
  },
  errorTitle: {
    color: Colors.white,
    fontSize: 20,
    fontWeight: 'bold',
    marginBottom: 8,
  },
  errorText: {
    color: Colors.lightGray,
    fontSize: 14,
    textAlign: 'center',
  },
  header: {
    alignItems: 'center',
    justifyContent: 'center',
    // Sul telefono i 50px evitano il notch; sul web non servono.
    marginTop: Platform.OS === 'web' ? 16 : 50,
    marginBottom: 8,
  },
  logo: {
    width: 230,
    height: 74,
  },
  map: {
    flex: 1,
  },
  listPanel: {
    backgroundColor: Colors.surface,
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    padding: 20,
    paddingBottom: 32,
    // L'elenco dei cinema non copre mai la mappa: oltre questa quota scorre.
    maxHeight: '55%',
  },
  panelTitle: {
    color: Colors.white,
    fontSize: 18,
    fontWeight: 'bold',
  },
  panelHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 16,
    gap: 12,
  },
  favoritesFilter: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: Colors.primary,
  },
  favoritesFilterActive: {
    backgroundColor: Colors.primary,
  },
  favoritesFilterText: {
    color: Colors.primary,
    fontSize: 12,
    fontWeight: '600',
  },
  favoritesFilterTextActive: {
    color: Colors.white,
  },
  favoriteButton: {
    minWidth: 44,
    minHeight: 44,
    alignItems: 'center',
    justifyContent: 'center',
  },
  linkNotice: {
    color: Colors.primary,
    fontSize: 13,
    fontWeight: '600',
    marginBottom: 12,
  },
  cinemaRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: Colors.card,
  },
  cinemaRowHighlighted: {
    borderLeftWidth: 3,
    borderLeftColor: Colors.primary,
    paddingLeft: 9,
    backgroundColor: Colors.card,
  },
  cinemaBadge: {
    marginRight: 12,
  },
  cinemaDetails: {
    flex: 1,
  },
  cinemaName: {
    color: Colors.white,
    fontSize: 15,
    fontWeight: '600',
    marginBottom: 2,
  },
  cinemaAddress: {
    color: Colors.gray,
    fontSize: 12,
  },
  emptyText: {
    color: Colors.gray,
    fontSize: 14,
    textAlign: 'center',
    paddingVertical: 12,
  },
});

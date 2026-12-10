// Schermata "Località": mappa e elenco dei cinema del contesto scelto.
// Le sale arrivano dal catalogo di CityContext (una sola richiesta paginata),
// filtrate per città o regione; i preferiti sono locali e filtrano mappa ed
// elenco. La mappa si centra sulla città scelta e raggruppa i marker quando
// le sale sono troppe (mapHtml.js).
import React, { useEffect, useMemo, useState } from 'react';
import { View, Text, Image, StyleSheet, StatusBar, TouchableOpacity, Platform, ActivityIndicator, ScrollView } from 'react-native';
import Ionicons from '@react-native-vector-icons/ionicons';
import { Asset } from 'expo-asset';
import CinemaMap from '../components/CinemaMap';
import CinemaBadge from '../components/CinemaBadge';
import CityPickerSheet from '../components/CityPickerSheet';
import { MAP_ZOOM_CITY, MAP_ZOOM_REGION } from '../components/mapHtml';
import Colors from '../constants/colors';
import { CINEMA_LOGOS, cinemaColor } from '../constants/cinemas';
import { getFavoriteCinemas, toggleFavoriteCinema } from '../api/api';
import { EMPTY_SCOPE, cinemasInScope, hasScope, scopeCenter, scopeLabel } from '../utils/cities';
import { useCity } from '../context/CityContext';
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
  const {
    scope,
    catalog,
    catalogStatus,
    catalogError,
    cities,
    locating,
    chooseCity,
    chooseRegion,
    locate,
    refreshCatalog,
  } = useCity();

  const [enriched, setEnriched] = useState([]);
  const [favorites, setFavorites] = useState([]);
  const [onlyFavorites, setOnlyFavorites] = useState(false);
  const [favoritesReady, setFavoritesReady] = useState(false);
  const [pickerVisible, setPickerVisible] = useState(false);
  // Sala arrivata da un deep link (/cinema/:slug).
  const highlightedSlug = route?.params?.slug || null;

  // Arricchisce le sale con la presentazione (colore/logo) e con il logo in
  // data URI per la mappa; i dati anagrafici restano quelli dell'API.
  useEffect(() => {
    let cancelled = false;
    (async () => {
      const result = await Promise.all(
        catalog.map(async (c) => {
          const logo = CINEMA_LOGOS[c.slug];
          return {
            ...c,
            color: cinemaColor(c.slug),
            logoDataUri: logo ? await assetToDataUri(logo) : null,
          };
        })
      );
      if (!cancelled) setEnriched(result);
    })();
    return () => {
      cancelled = true;
    };
  }, [catalog]);

  useEffect(() => {
    (async () => {
      const stored = await getFavoriteCinemas();
      setFavorites(stored);
      setFavoritesReady(true);
    })();
  }, []);

  // Senza città ma con un deep link: si mostra la città della sala linkata,
  // senza salvare la scelta nel contesto (un link non cambia le preferenze).
  const linkedCinema = useMemo(
    () =>
      highlightedSlug
        ? catalog.find((cinema) => cinema.slug === highlightedSlug) || null
        : null,
    [catalog, highlightedSlug]
  );
  const effectiveScope = hasScope(scope)
    ? scope
    : linkedCinema
      ? { city: linkedCinema.city || null, region: linkedCinema.region || null }
      : EMPTY_SCOPE;
  const scopeChosen = hasScope(effectiveScope);

  const scopeCinemas = cinemasInScope(enriched, effectiveScope);
  // "Solo preferiti" filtra insieme mappa ed elenco: una sala fuori dal
  // filtro non deve restare sulla mappa.
  const visibleCinemas = onlyFavorites
    ? scopeCinemas.filter((cinema) => favorites.includes(cinema.slug))
    : scopeCinemas;

  // La mappa si aspetta `coords.latitude/longitude`: l'API fornisce lat/lon.
  const mapCinemas = visibleCinemas.map((c) => ({
    ...c,
    coords: { latitude: c.lat, longitude: c.lon },
  }));
  const center = scopeCenter(scopeCinemas);
  const zoom = effectiveScope.city ? MAP_ZOOM_CITY : MAP_ZOOM_REGION;

  const panelTitle = effectiveScope.city
    ? `Cinema a ${effectiveScope.city}`
    : effectiveScope.region
      ? `Cinema in ${effectiveScope.region}`
      : 'Cinema in Umbria';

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

  const picker = (
    <CityPickerSheet
      visible={pickerVisible}
      cities={cities}
      selected={scope}
      locating={locating}
      catalogStatus={catalogStatus}
      onSelect={(next) => {
        if (next.city) chooseCity(next.city, next.region);
        else chooseRegion(next.region);
      }}
      onLocate={locate}
      onRetry={refreshCatalog}
      onClose={() => setPickerVisible(false)}
    />
  );

  const loading = !favoritesReady || (catalogStatus === 'loading' && enriched.length === 0);
  if (loading) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator size="large" color={Colors.primary} />
      </View>
    );
  }

  if (catalogStatus === 'error' && enriched.length === 0) {
    return (
      <View style={styles.centered}>
        <Text style={styles.errorIcon}>⚠️</Text>
        <Text style={styles.errorTitle}>Errore di connessione</Text>
        <Text style={styles.errorText}>{catalogError}</Text>
        <TouchableOpacity
          style={styles.retryButton}
          onPress={refreshCatalog}
          accessibilityRole="button"
          activeOpacity={0.7}
        >
          <Ionicons name="refresh" size={18} color={Colors.white} />
          <Text style={styles.retryText}>Riprova</Text>
        </TouchableOpacity>
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <StatusBar barStyle="light-content" />
      <View style={styles.header}>
        <Image source={require('../../assets/logo.png')} style={styles.logo} resizeMode="contain" />
      </View>

      {scopeChosen && mapCinemas.length > 0 && (
        <CinemaMap cinemas={mapCinemas} style={styles.map} center={center} zoom={zoom} />
      )}

      <View style={styles.listPanel}>
        <View style={styles.panelHeader}>
          <Text style={styles.panelTitle}>{panelTitle}</Text>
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

        {/* Contesto sempre visibile e modificabile (decisione A7) */}
        <View style={styles.scopeRow}>
          <TouchableOpacity
            testID="location-scope-chip"
            style={styles.scopeChip}
            onPress={() => setPickerVisible(true)}
            accessibilityRole="button"
            accessibilityLabel="Cambia città"
          >
            <Ionicons name="location" size={14} color={Colors.primary} />
            <Text style={styles.scopeChipText}>
              {scopeChosen ? scopeLabel(effectiveScope) : 'Scegli la città'}
            </Text>
            <Ionicons name="chevron-down" size={14} color={Colors.primary} />
          </TouchableOpacity>
          {scope.city && scope.region && (
            <TouchableOpacity
              testID="region-filter"
              style={styles.regionFilter}
              onPress={() => chooseRegion(scope.region)}
              accessibilityRole="button"
              accessibilityLabel={`Mostra tutta la regione ${scope.region}`}
            >
              <Ionicons name="map-outline" size={14} color={Colors.lightGray} />
              <Text style={styles.regionFilterText}>Tutta la regione</Text>
            </TouchableOpacity>
          )}
        </View>

        {linkedCinema && (
          <Text style={styles.linkNotice} testID="cinema-link-notice">
            {`Cinema dal link: ${linkedCinema.name}`}
          </Text>
        )}

        {!scopeChosen ? (
          <View style={styles.invite}>
            <Ionicons name="location-outline" size={40} color={Colors.primary} />
            <Text style={styles.emptyText}>
              Scegli la città per vedere i cinema e la mappa della tua zona.
            </Text>
            <TouchableOpacity
              testID="location-city-invite"
              style={styles.retryButton}
              onPress={() => setPickerVisible(true)}
              accessibilityRole="button"
              activeOpacity={0.7}
            >
              <Ionicons name="location" size={18} color={Colors.white} />
              <Text style={styles.retryText}>Scegli la città</Text>
            </TouchableOpacity>
          </View>
        ) : visibleCinemas.length === 0 ? (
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
      {picker}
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
  retryButton: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.primary,
    paddingHorizontal: 20,
    paddingVertical: 10,
    borderRadius: 8,
    marginTop: 16,
    gap: 8,
  },
  retryText: {
    color: Colors.white,
    fontSize: 15,
    fontWeight: '600',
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
    marginBottom: 10,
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
  scopeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    marginBottom: 12,
    flexWrap: 'wrap',
  },
  scopeChip: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.card,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 14,
    gap: 6,
  },
  scopeChipText: {
    color: Colors.primary,
    fontSize: 12,
    fontWeight: '600',
  },
  regionFilter: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: Colors.card,
    gap: 6,
  },
  regionFilterText: {
    color: Colors.lightGray,
    fontSize: 12,
    fontWeight: '600',
  },
  linkNotice: {
    color: Colors.primary,
    fontSize: 13,
    fontWeight: '600',
    marginBottom: 12,
  },
  invite: {
    alignItems: 'center',
    gap: 8,
    paddingVertical: 8,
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
  favoriteButton: {
    minWidth: 44,
    minHeight: 44,
    alignItems: 'center',
    justifyContent: 'center',
  },
  emptyText: {
    color: Colors.gray,
    fontSize: 14,
    textAlign: 'center',
    paddingVertical: 12,
  },
});

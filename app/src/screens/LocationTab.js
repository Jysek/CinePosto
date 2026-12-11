// Schermata "Località": mappa e elenco dei cinema del contesto scelto.
// Le sale arrivano dal catalogo di CityContext (una sola richiesta paginata),
// filtrate per città o regione; i preferiti sono locali e filtrano mappa ed
// elenco. La mappa scura si centra sullo scope e raggruppa i marker quando le
// sale sono troppe (mapHtml.js).
import React, { useEffect, useMemo, useState } from 'react';
import { View, Text, Image, StyleSheet, StatusBar, TouchableOpacity, Platform, ScrollView } from 'react-native';
import Ionicons from '@react-native-vector-icons/ionicons';
import { Asset } from 'expo-asset';
import CinemaMap from '../components/CinemaMap';
import CinemaBadge from '../components/CinemaBadge';
import CityPickerSheet from '../components/CityPickerSheet';
import AppFooter from '../components/AppFooter';
import Skeleton from '../components/Skeleton';
import EmptyState from '../components/EmptyState';
import ErrorState from '../components/ErrorState';
import OfflineNotice from '../components/OfflineNotice';
import { MAP_ZOOM_CITY, MAP_ZOOM_REGION } from '../components/mapHtml';
import Colors from '../constants/colors';
import { RADIUS, SPACE, TYPE } from '../constants/theme';
import { CINEMA_LOGOS, cinemaColor } from '../constants/cinemas';
import { getFavoriteCinemas, toggleFavoriteCinema } from '../api/api';
import { EMPTY_SCOPE, cinemasInScope, hasScope, scopeCenter, scopeLabel } from '../utils/cities';
import { useNetworkStatus } from '../utils/network';
import { useCity } from '../context/CityContext';
import { openCinemaInMaps } from '../utils/mapsUrl';

// Converte il logo in data URI per incorporarlo nell'HTML della mappa.
// Usa fetch + FileReader (funzionano su iOS, Android e web) invece di
// expo-file-system, le cui funzioni legacy non esistono più in SDK 54.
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

export default function LocationTab({ route, navigation }) {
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
  const offline = useNetworkStatus();

  const [enriched, setEnriched] = useState([]);
  const [favorites, setFavorites] = useState([]);
  const [onlyFavorites, setOnlyFavorites] = useState(false);
  const [favoritesReady, setFavoritesReady] = useState(false);
  const [pickerVisible, setPickerVisible] = useState(false);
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
  const visibleCinemas = onlyFavorites
    ? scopeCinemas.filter((cinema) => favorites.includes(cinema.slug))
    : scopeCinemas;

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

  const offlineNotice = offline ? <OfflineNotice onRetry={refreshCatalog} /> : null;
  const loading = !favoritesReady || (catalogStatus === 'loading' && enriched.length === 0);

  if (loading) {
    return (
      <View style={styles.container}>
        <StatusBar barStyle="light-content" />
        {offlineNotice}
        <Skeleton variant="list" count={5} testID="location-loading" />
      </View>
    );
  }

  if (catalogStatus === 'error' && enriched.length === 0) {
    return (
      <View style={styles.container}>
        <StatusBar barStyle="light-content" />
        {offlineNotice}
        <ErrorState
          testID="location-error"
          title="Errore di connessione"
          message={catalogError || 'Non riesco a caricare i cinema.'}
          onRetry={refreshCatalog}
        />
        {picker}
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <StatusBar barStyle="light-content" />
      <View style={styles.header}>
        <Image source={require('../../assets/logo.webp')} style={styles.logo} resizeMode="contain" />
      </View>

      {offlineNotice}

      {scopeChosen && mapCinemas.length > 0 && (
        <CinemaMap cinemas={mapCinemas} style={styles.map} center={center} zoom={zoom} />
      )}

      <View style={styles.listPanel}>
        <View style={styles.panelHeader}>
          <Text style={styles.panelTitle} accessibilityRole="header">{panelTitle}</Text>
          <TouchableOpacity
            testID="favorites-filter"
            style={[styles.favoritesFilter, onlyFavorites && styles.favoritesFilterActive]}
            onPress={() => setOnlyFavorites((value) => !value)}
            accessibilityRole="button"
            accessibilityLabel="Solo preferiti"
            accessibilityState={{ selected: onlyFavorites }}
            activeOpacity={0.7}
          >
            <Ionicons
              name={onlyFavorites ? 'star' : 'star-outline'}
              size={16}
              color={onlyFavorites ? Colors.dark : Colors.primaryText}
              accessible={false}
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

        <View style={styles.scopeRow}>
          <TouchableOpacity
            testID="location-scope-chip"
            style={styles.scopeChip}
            onPress={() => setPickerVisible(true)}
            accessibilityRole="button"
            accessibilityLabel={`Cambia città. Città attuale: ${scopeChosen ? scopeLabel(effectiveScope) : 'nessuna'}`}
            activeOpacity={0.7}
          >
            <Ionicons name="location" size={16} color={Colors.primaryText} accessible={false} />
            <Text style={styles.scopeChipText}>
              {scopeChosen ? scopeLabel(effectiveScope) : 'Scegli la città'}
            </Text>
            <Ionicons name="chevron-down" size={16} color={Colors.primaryText} accessible={false} />
          </TouchableOpacity>
          {scope.city && scope.region && (
            <TouchableOpacity
              testID="region-filter"
              style={styles.regionFilter}
              onPress={() => chooseRegion(scope.region)}
              accessibilityRole="button"
              accessibilityLabel={`Mostra tutta la regione ${scope.region}`}
              activeOpacity={0.7}
            >
              <Ionicons name="map-outline" size={16} color={Colors.lightGray} accessible={false} />
              <Text style={styles.regionFilterText}>Tutta la regione</Text>
            </TouchableOpacity>
          )}
        </View>

        {linkedCinema && (
          <Text style={styles.linkNotice} testID="cinema-link-notice">
            {`Cinema dal link: ${linkedCinema.name}`}
          </Text>
        )}

        <ScrollView showsVerticalScrollIndicator={false}>
          {!scopeChosen ? (
            <EmptyState
              testID="location-empty-scope"
              icon="location-outline"
              title="Scegli la città"
              message="Per vedere i cinema e la mappa della tua zona scegli una città."
              actionLabel="Scegli la città"
              onAction={() => setPickerVisible(true)}
            />
          ) : visibleCinemas.length === 0 ? (
            <EmptyState
              testID="location-empty"
              icon="star-outline"
              title={onlyFavorites ? 'Nessun cinema preferito' : 'Nessun cinema disponibile'}
              message={
                onlyFavorites
                  ? 'Tocca la stella accanto a una sala per ritrovarla qui.'
                  : 'In questa zona non risultano sale.'
              }
              actionLabel={onlyFavorites ? 'Mostra tutti i cinema' : undefined}
              onAction={onlyFavorites ? () => setOnlyFavorites(false) : undefined}
            />
          ) : (
            visibleCinemas.map((cinema) => {
              const isFavorite = favorites.includes(cinema.slug);
              return (
                <View
                  key={cinema.slug}
                  style={[
                    styles.cinemaRow,
                    highlightedSlug === cinema.slug && styles.cinemaRowHighlighted,
                  ]}
                >
                  <TouchableOpacity
                    testID={`cinema-row-${cinema.slug}`}
                    style={styles.cinemaMain}
                    onPress={() => openInMaps(cinema)}
                    activeOpacity={0.7}
                    accessibilityRole="button"
                    accessibilityHint="Apre Google Maps"
                    accessibilityState={{ selected: highlightedSlug === cinema.slug }}
                  >
                    <CinemaBadge
                      slug={cinema.slug}
                      name={cinema.name}
                      size={40}
                      style={styles.cinemaBadge}
                    />
                    <View style={styles.cinemaDetails}>
                      <Text style={styles.cinemaName}>{cinema.name}</Text>
                      <Text style={styles.cinemaAddress}>{cinema.address}</Text>
                    </View>
                    <Ionicons
                      name="navigate-outline"
                      size={20}
                      color={Colors.primaryText}
                      accessible={false}
                    />
                  </TouchableOpacity>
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
                    activeOpacity={0.7}
                  >
                    <Ionicons
                      name={isFavorite ? 'star' : 'star-outline'}
                      size={20}
                      color={isFavorite ? Colors.primary : Colors.gray}
                      accessible={false}
                    />
                  </TouchableOpacity>
                </View>
              );
            })
          )}

          {/* Il footer sta dentro lo scroll del pannello elenco, sotto le sale:
              è raggiungibile senza coprire mappa e controlli. */}
          <AppFooter
            testID="app-footer-location"
            onOpenLegal={(section) => navigation?.navigate?.('Legal', { section })}
          />
        </ScrollView>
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
  header: {
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: Platform.OS === 'web' ? SPACE.lg : SPACE.xxl,
    marginBottom: SPACE.sm,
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
    borderTopLeftRadius: RADIUS.sheet,
    borderTopRightRadius: RADIUS.sheet,
    padding: SPACE.lg,
    paddingBottom: SPACE.xxl,
    maxHeight: '55%',
  },
  panelTitle: {
    color: Colors.white,
    fontSize: TYPE.heading,
    fontWeight: '700',
  },
  panelHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: SPACE.sm,
    gap: SPACE.md,
  },
  favoritesFilter: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: SPACE.xs,
    minHeight: 44,
    paddingHorizontal: SPACE.md,
    borderRadius: RADIUS.chip,
    borderWidth: 1,
    borderColor: Colors.primaryText,
  },
  favoritesFilterActive: {
    backgroundColor: Colors.white,
    borderColor: Colors.white,
  },
  favoritesFilterText: {
    color: Colors.primaryText,
    fontSize: TYPE.caption,
    fontWeight: '700',
  },
  favoritesFilterTextActive: {
    color: Colors.dark,
  },
  scopeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: SPACE.sm,
    marginBottom: SPACE.md,
    flexWrap: 'wrap',
  },
  scopeChip: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: 44,
    backgroundColor: Colors.card,
    paddingHorizontal: SPACE.md,
    borderRadius: RADIUS.chip,
    gap: SPACE.xs,
  },
  scopeChipText: {
    color: Colors.primaryText,
    fontSize: TYPE.caption,
    fontWeight: '700',
  },
  regionFilter: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: 44,
    paddingHorizontal: SPACE.md,
    borderRadius: RADIUS.chip,
    borderWidth: 1,
    borderColor: Colors.border,
    gap: SPACE.xs,
  },
  regionFilterText: {
    color: Colors.lightGray,
    fontSize: TYPE.caption,
    fontWeight: '600',
  },
  linkNotice: {
    color: Colors.primaryText,
    fontSize: TYPE.label,
    fontWeight: '600',
    marginBottom: SPACE.md,
  },
  cinemaRow: {
    flexDirection: 'row',
    alignItems: 'center',
    borderBottomWidth: 1,
    borderBottomColor: Colors.border,
  },
  cinemaRowHighlighted: {
    backgroundColor: Colors.card,
  },
  cinemaMain: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    minHeight: 64,
    paddingVertical: SPACE.md,
  },
  cinemaBadge: {
    marginRight: SPACE.md,
  },
  cinemaDetails: {
    flex: 1,
  },
  cinemaName: {
    color: Colors.white,
    fontSize: TYPE.body,
    fontWeight: '600',
    marginBottom: 2,
  },
  cinemaAddress: {
    color: Colors.gray,
    fontSize: TYPE.caption,
  },
  favoriteButton: {
    width: 44,
    height: 44,
    alignItems: 'center',
    justifyContent: 'center',
  },
});


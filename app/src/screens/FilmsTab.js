// Schermata Home ("Films"): film in cartellone nella città scelta e nella data
// selezionata, con hero in evidenza, barra date, griglia di locandine e filtro
// per cinema. La città è un contesto esplicito: senza, la home invita a
// sceglierla invece di mostrare un elenco nazionale silenzioso.
//
// Direzione visiva (docs/app/design.md): il caricamento ha la forma del
// contenuto (Skeleton), il vuoto e l'errore sono stati espliciti con una via
// d'uscita, l'offline avvisa in cima senza nascondere i dati già presenti.
import React, { useEffect, useState, useCallback, useRef } from 'react';
import {
  View,
  ScrollView,
  StyleSheet,
  Text,
  RefreshControl,
  StatusBar,
  TouchableOpacity,
  Image,
  Platform,
} from 'react-native';
import Ionicons from '@react-native-vector-icons/ionicons';
import SwipeableHero from '../components/SwipeableHero';
import DateBar from '../components/DateBar';
import MovieGrid from '../components/MovieGrid';
import StaleDataBanner from '../components/StaleDataBanner';
import CinemaFilterSheet from '../components/CinemaFilterSheet';
import CityPickerSheet from '../components/CityPickerSheet';
import AppFooter from '../components/AppFooter';
import Skeleton from '../components/Skeleton';
import EmptyState from '../components/EmptyState';
import ErrorState from '../components/ErrorState';
import OfflineNotice from '../components/OfflineNotice';
import Colors from '../constants/colors';
import { RADIUS, SPACE, TYPE, LEADING, TOUCH } from '../constants/theme';
import { getToday } from '../utils/dates';
import { cinemasInScope, hasScope, scopeFilters, scopeLabel } from '../utils/cities';
import { useNetworkStatus } from '../utils/network';
import { useCity } from '../context/CityContext';
import { getDatasetInfo, getShowings } from '../api/api';
import { ANALYTICS_EVENTS, trackEvent } from '../utils/analytics';

// Raggruppa gli spettacoli di una data in una card per film.
// Ogni showing (ShowingDetail) porta con sé film e cinema annidati: così ogni
// data mostra ESATTAMENTE i film in cartellone quel giorno (prima si partiva
// dai "film di oggi", perdendo quelli programmati in altre date).
// `cinemaNames` è letto da SwipeableHero: se resta vuoto i nomi dei cinema
// spariscono dall'hero senza alcun errore visibile.
// `displayTitles` conserva la forma pubblicata da ogni sala (slug → titolo):
// serve alla griglia quando il filtro cinema è attivo, mentre hero e griglia
// senza filtro restano sul titolo canonico del film.
function buildDailyFilms(showings) {
  const byFilm = {};
  showings.forEach((s) => {
    if (!s.film || !s.cinema) return;
    const id = s.film.id;
    const slug = s.cinema.slug;
    if (!byFilm[id]) {
      byFilm[id] = {
        film: s.film,
        cinemaNames: new Set(),
        cinemaSlugs: new Set(),
        displayTitles: {},
      };
    }
    byFilm[id].cinemaNames.add(s.cinema.name);
    byFilm[id].cinemaSlugs.add(slug);
    // Una sola forma per sala: la prima non vuota. `display_title` è opzionale
    // e vale null quando la sala usa il titolo canonico.
    if (slug && s.display_title && !byFilm[id].displayTitles[slug]) {
      byFilm[id].displayTitles[slug] = s.display_title;
    }
  });

  return Object.values(byFilm).map(({ film, cinemaNames, cinemaSlugs, displayTitles }) => ({
    ...film,
    cinemaNames: [...cinemaNames],
    cinemaSlugs: [...cinemaSlugs],
    displayTitles,
  }));
}

// Data da deep link (/oggi/:date): si accetta solo il formato YYYY-MM-DD,
// altrimenti si torna a oggi invece di mostrare una data impossibile.
const LINKED_DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;

export default function FilmsTab({ navigation, route }) {
  const [films, setFilms] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [refreshing, setRefreshing] = useState(false);
  // Stato del dataset dal backend (freschezza dei dati). Il booleano is_stale
  // arriva già calcolato: l'app non duplica la regola della soglia.
  const [dataset, setDataset] = useState(null);
  // true mentre si ricaricano i dati dopo un cambio data (loading resta
  // per il primo caricamento, che mostra lo skeleton a schermo intero)
  const [updating, setUpdating] = useState(false);
  const [selectedDate, setSelectedDate] = useState(() => {
    const linked = route?.params?.date;
    return typeof linked === 'string' && LINKED_DATE_PATTERN.test(linked)
      ? linked
      : getToday();
  });
  // Contatore dei caricamenti: solo l'ultimo avviato può scrivere lo stato.
  const lastLoadId = useRef(0);

  // Unico filtro: cinema selezionato (slug, es. 'uci-perugia'; null = tutti)
  const [selectedCinema, setSelectedCinema] = useState(null);
  const [filterModalVisible, setFilterModalVisible] = useState(false);
  const [cityPickerVisible, setCityPickerVisible] = useState(false);

  // Contesto città: la scelta vive in CityContext, qui si legge e si mostra.
  const {
    scope,
    ready,
    cities,
    catalog,
    catalogStatus,
    locating,
    chooseCity,
    chooseRegion,
    locate,
    refreshCatalog,
  } = useCity();
  const scopeChosen = hasScope(scope);
  const offline = useNetworkStatus();

  const loadData = useCallback(async () => {
    // Senza città non si chiede nulla al backend: la home mostra l'invito.
    if (!hasScope(scope)) {
      setLoading(false);
      setUpdating(false);
      setRefreshing(false);
      return;
    }
    // Cambiando data due volte in fretta partono due caricamenti: solo
    // l'ultimo può scrivere nello stato, altrimenti la griglia può mostrare
    // la data A con la pill della data B (e spegnere lo skeleton sbagliato).
    const loadId = ++lastLoadId.current;
    const isCurrent = () => loadId === lastLoadId.current;
    try {
      setError(null);
      setUpdating(true);

      // Stato del dataset in parallelo al resto, con try/catch separato: se
      // /dataset non risponde la home deve continuare a funzionare. Niente
      // banner in quel caso, ma l'errore non si ingoia: finisce in console.
      getDatasetInfo()
        .then((info) => {
          if (isCurrent()) setDataset(info);
        })
        .catch((e) => console.warn('Stato dei dati non disponibile:', e.message));

      // Una sola richiesta per i contenuti: gli spettacoli della data, già
      // filtrati per città o regione dal backend (le coordinate non escono
      // mai dal dispositivo). Il backend li restituisce denormalizzati con
      // film e cinema annidati.
      const showings = await getShowings({
        date: selectedDate,
        ...scopeFilters(scope),
      });
      if (!isCurrent()) return;
      setFilms(buildDailyFilms(showings));
    } catch (e) {
      if (isCurrent()) setError(e.message);
    } finally {
      if (isCurrent()) {
        setLoading(false);
        setRefreshing(false);
        setUpdating(false);
      }
    }
    // Le dipendenze sono i campi dello scope: l'oggetto cambia identità a ogni
    // render del provider e rilancerebbe la richiesta a ogni tick.
  }, [selectedDate, scope.city, scope.region]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Cambiare città invalida il filtro cinema: lo slug di un'altra città
  // lascerebbe la griglia vuota e la chip mostrerebbe lo slug grezzo.
  useEffect(() => {
    setSelectedCinema(null);
  }, [scope.city, scope.region]);

  const onRefresh = useCallback(() => {
    setRefreshing(true);
    loadData();
  }, [loadData]);

  // «Riprova» dall'errore: si torna allo skeleton finché la richiesta non
  // finisce, così lo stato di caricamento è esplicito e non un vuoto.
  const handleRetry = useCallback(() => {
    setLoading(true);
    loadData();
  }, [loadData]);

  const handleMoviePress = (movie) => {
    navigation.navigate('MovieDetail', { id: movie.id, date: selectedDate });
  };

  // Sale dell'ambito scelto, dal catalogo già scaricato dal contesto.
  const scopeCinemas = cinemasInScope(catalog, scope);

  // Sale con almeno uno spettacolo nella data scelta. Le altre restano nel
  // filtro (una sala muta non deve sparire) ma con l'etichetta «nessun orario».
  const cinemasWithShowings = new Set(films.flatMap((f) => f.cinemaSlugs || []));

  // Il filtro agisce sui dati già scaricati: non serve ricaricare.
  // Con un cinema selezionato la card porta anche la forma che quella sala
  // pubblica (`displayTitle`): la griglia la mostra e l'ordinamento segue il
  // titolo mostrato. Senza filtro resta il canonico. Si creano oggetti nuovi
  // per non sporcare i film condivisi con l'hero (che legge sempre `title`).
  const shownTitle = (movie) => movie.displayTitle || movie.title;
  const filteredFilms = films
    .filter((f) => !selectedCinema || f.cinemaSlugs?.includes(selectedCinema))
    .map((film) => ({
      ...film,
      displayTitle: selectedCinema ? film.displayTitles?.[selectedCinema] || null : null,
    }))
    .sort((a, b) => shownTitle(a).localeCompare(shownTitle(b)));

  // Nome leggibile del cinema a partire dallo slug (i dati arrivano dall'API).
  const cinemaName = (slug) => scopeCinemas.find((c) => c.slug === slug)?.name || slug;

  const featuredMovies = filteredFilms.slice(0, 6);

  // Un solo selettore città per tutti i rami della schermata: il contesto si
  // può cambiare anche dallo stato di errore, senza restare bloccati.
  const cityPicker = (
    <CityPickerSheet
      visible={cityPickerVisible}
      cities={cities}
      selected={scope}
      locating={locating}
      catalogStatus={catalogStatus}
      onSelect={(next) => {
        if (next.city) chooseCity(next.city, next.region);
        else chooseRegion(next.region);
        trackEvent(ANALYTICS_EVENTS.CITY_CHANGE, { city: next.city, region: next.region });
      }}
      onLocate={locate}
      onRetry={refreshCatalog}
      onClose={() => setCityPickerVisible(false)}
    />
  );

  // Avviso non bloccante: i dati già caricati restano visibili e marcati.
  const offlineNotice = offline ? <OfflineNotice onRetry={onRefresh} /> : null;

  if (!ready || loading) {
    return (
      <View style={styles.container}>
        <StatusBar barStyle="light-content" />
        {offlineNotice}
        <View style={styles.loading} testID="home-loading">
          <Skeleton variant="grid" count={6} />
        </View>
      </View>
    );
  }

  if (error) {
    return (
      <View style={styles.container}>
        <StatusBar barStyle="light-content" />
        {offlineNotice}
        <View style={styles.centered}>
          <ErrorState
            testID="home-error"
            title="Errore di connessione"
            message={error}
            onRetry={handleRetry}
            secondaryLabel={
              scopeChosen ? `Cambia città (${scopeLabel(scope)})` : 'Scegli la città'
            }
            onSecondary={() => setCityPickerVisible(true)}
          />
        </View>
        {cityPicker}
      </View>
    );
  }

  const emptyTitle = selectedCinema
    ? 'Nessun film per questo cinema'
    : 'Nessun film in questa data';
  const emptyMessage = selectedCinema
    ? `Nessuno spettacolo di ${cinemaName(selectedCinema)} per il giorno scelto. Prova un'altra data.`
    : `Non risultano spettacoli a ${scopeLabel(scope)} per il giorno scelto. Prova un'altra data.`;

  return (
    <View style={styles.container}>
      <StatusBar barStyle="light-content" />
      <ScrollView
        showsVerticalScrollIndicator={false}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={onRefresh}
            tintColor={Colors.primary}
          />
        }
      >
        {/* Avviso offline in cima: non sostituisce i dati presenti */}
        {offlineNotice}

        {/* Header con logo centrato */}
        <View style={styles.header}>
          {/* Versione senza tagline: a questa dimensione non sarebbe leggibile */}
          <Image source={require('../../assets/logo_header.webp')} style={styles.logo} resizeMode="contain" />
        </View>

        {/* Contesto sempre visibile (decisione A7): città corrente + filtro cinema */}
        <View style={styles.scopeRow}>
          <TouchableOpacity
            testID="home-city-chip"
            style={styles.cityChip}
            onPress={() => setCityPickerVisible(true)}
            accessibilityRole="button"
            accessibilityLabel={`Cambia città. Città attuale: ${
              scopeChosen ? scopeLabel(scope) : 'nessuna'
            }`}
            activeOpacity={0.7}
          >
            <Ionicons name="location" size={16} color={Colors.white} accessible={false} />
            <Text style={styles.cityChipText}>
              {scopeChosen ? scopeLabel(scope) : 'Scegli la città'}
            </Text>
            <Ionicons name="chevron-down" size={16} color={Colors.white} accessible={false} />
          </TouchableOpacity>
          <TouchableOpacity
            onPress={() => setFilterModalVisible(true)}
            style={styles.iconButton}
            accessibilityRole="button"
            accessibilityLabel="Filtra per cinema"
            activeOpacity={0.7}
          >
            <Ionicons name="options" size={22} color={Colors.white} accessible={false} />
          </TouchableOpacity>
        </View>

        {!scopeChosen ? (
          <View style={styles.invite} testID="home-city-invite">
            <Ionicons name="location-outline" size={48} color={Colors.gray} accessible={false} />
            <Text style={styles.inviteTitle}>Scegli la città</Text>
            <Text style={styles.inviteText}>
              Ti mostro i film in programmazione nei cinema vicino a te. La
              posizione resta sul telefono: al server va solo il nome della città.
            </Text>
            <TouchableOpacity
              testID="home-city-invite-button"
              style={styles.primaryButton}
              onPress={() => setCityPickerVisible(true)}
              activeOpacity={0.7}
              accessibilityRole="button"
              accessibilityLabel="Scegli la città"
            >
              <Ionicons name="location" size={18} color={Colors.dark} accessible={false} />
              <Text style={styles.primaryButtonText}>Scegli la città</Text>
            </TouchableOpacity>
          </View>
        ) : (
          <>
            {/* Avviso programmazione vecchia: non bloccante, non copre la griglia */}
            {dataset?.is_stale && (
              <StaleDataBanner latestScrapedAt={dataset.latest_scraped_at} onRetry={onRefresh} />
            )}

            {/* Chip del filtro attivo, per vederlo e toglierlo al volo */}
            {selectedCinema && (
              <View style={styles.activeFilters}>
                <TouchableOpacity
                  testID="home-cinema-filter-chip"
                  style={styles.filterChip}
                  onPress={() => setSelectedCinema(null)}
                  activeOpacity={0.7}
                  accessibilityRole="button"
                  accessibilityLabel={`Rimuovi il filtro cinema ${cinemaName(selectedCinema)}`}
                >
                  <Text style={styles.filterChipText}>{cinemaName(selectedCinema)}</Text>
                  <Ionicons name="close" size={16} color={Colors.dark} accessible={false} />
                </TouchableOpacity>
              </View>
            )}

            <SwipeableHero movies={featuredMovies} onPress={handleMoviePress} />

            <DateBar selectedDate={selectedDate} onDateSelect={setSelectedDate} />

            {/* Skeleton con la forma della griglia mentre si caricano gli
                orari della nuova data selezionata; il pull-to-refresh invece
                lascia visibili i dati correnti. */}
            <View style={styles.rows}>
              {updating && !refreshing ? (
                <Skeleton variant="grid" count={6} />
              ) : filteredFilms.length === 0 ? (
                <EmptyState
                  testID="home-empty"
                  icon="film-outline"
                  title={emptyTitle}
                  message={emptyMessage}
                  actionLabel={selectedCinema ? 'Mostra tutti i cinema' : undefined}
                  onAction={selectedCinema ? () => setSelectedCinema(null) : undefined}
                />
              ) : (
                <>
                  <Text style={styles.gridTitle} accessibilityRole="header">
                    {selectedCinema ? cinemaName(selectedCinema) : `Film a ${scopeLabel(scope)}`}
                  </Text>
                  <MovieGrid movies={filteredFilms} onMoviePress={handleMoviePress} />
                </>
              )}
            </View>
          </>
        )}

        {/* Footer sempre presente, anche senza città o risultati: è fuori dal ramo
            condizionale della griglia, così i testi legali restano raggiungibili. */}
        <AppFooter
          testID="app-footer-films"
          onOpenLegal={(section) => navigation.navigate('Legal', { section })}
        />
      </ScrollView>

      {/* Filtro cinema: bottom sheet con ricerca e lista scorrevole */}
      <CinemaFilterSheet
        visible={filterModalVisible}
        cinemas={scopeCinemas}
        selectedSlug={selectedCinema}
        cinemasWithShowings={cinemasWithShowings}
        onSelect={(slug) => {
          setSelectedCinema(slug);
          setFilterModalVisible(false);
        }}
        onClose={() => setFilterModalVisible(false)}
      />
      {cityPicker}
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
    padding: SPACE.xl,
  },
  loading: {
    flex: 1,
    paddingTop: SPACE.xxxl,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    // Sul telefono i 32px bastano per il notch; sul web ne servono meno.
    marginTop: Platform.OS === 'web' ? SPACE.md : SPACE.xxl,
    marginBottom: SPACE.sm,
    paddingHorizontal: SPACE.lg,
  },
  // Logo compatto: lascia spazio al cartellone senza dominare la piega
  logo: {
    width: 132,
    height: 40,
  },
  scopeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: SPACE.lg,
    marginBottom: SPACE.md,
  },
  cityChip: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: TOUCH.mobile,
    backgroundColor: Colors.card,
    paddingHorizontal: SPACE.md,
    borderRadius: RADIUS.chip,
    gap: SPACE.xs,
  },
  cityChipText: {
    color: Colors.white,
    fontSize: TYPE.label,
    fontWeight: '600',
  },
  iconButton: {
    minWidth: TOUCH.mobile,
    minHeight: TOUCH.mobile,
    alignItems: 'center',
    justifyContent: 'center',
  },
  invite: {
    alignItems: 'center',
    paddingHorizontal: SPACE.xl,
    paddingTop: SPACE.xxl,
    paddingBottom: SPACE.lg,
    gap: SPACE.md,
  },
  inviteTitle: {
    color: Colors.white,
    fontSize: TYPE.title,
    lineHeight: LEADING.title,
    fontWeight: '800',
    textAlign: 'center',
  },
  inviteText: {
    color: Colors.lightGray,
    fontSize: TYPE.body,
    lineHeight: LEADING.body,
    textAlign: 'center',
  },
  primaryButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: TOUCH.mobile,
    backgroundColor: Colors.white,
    paddingHorizontal: SPACE.xl,
    borderRadius: RADIUS.button,
    marginTop: SPACE.sm,
    gap: SPACE.sm,
  },
  primaryButtonText: {
    color: Colors.dark,
    fontSize: TYPE.body,
    fontWeight: '700',
  },
  activeFilters: {
    flexDirection: 'row',
    alignItems: 'center',
    marginHorizontal: SPACE.lg,
    marginBottom: SPACE.md,
  },
  filterChip: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: TOUCH.mobile,
    backgroundColor: Colors.white,
    paddingHorizontal: SPACE.lg,
    borderRadius: RADIUS.chip,
    gap: SPACE.xs,
  },
  filterChipText: {
    color: Colors.dark,
    fontSize: TYPE.label,
    fontWeight: '700',
  },
  rows: {
    paddingTop: SPACE.lg,
  },
  gridTitle: {
    color: Colors.white,
    fontSize: TYPE.heading,
    lineHeight: LEADING.heading,
    fontWeight: '700',
    marginLeft: SPACE.lg,
    marginBottom: SPACE.md,
  },
});


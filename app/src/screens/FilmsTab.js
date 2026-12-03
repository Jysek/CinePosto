// Schermata Home ("Films"): film in cartellone nella data selezionata, con
// hero in evidenza, barra date, griglia di locandine e filtro per cinema.
import React, { useEffect, useState, useCallback, useRef } from 'react';
import {
  View,
  ScrollView,
  StyleSheet,
  ActivityIndicator,
  Text,
  RefreshControl,
  StatusBar,
  TouchableOpacity,
  Modal,
  Image,
  Platform,
} from 'react-native';
import Ionicons from '@react-native-vector-icons/ionicons';
import SwipeableHero from '../components/SwipeableHero';
import DateBar from '../components/DateBar';
import MovieGrid from '../components/MovieGrid';
import StaleDataBanner from '../components/StaleDataBanner';
import Colors from '../constants/colors';
import { getToday } from '../utils/dates';
import { getCinemas, getDatasetInfo, getShowings } from '../api/api';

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

export default function FilmsTab({ navigation }) {
  const [films, setFilms] = useState([]);
  const [cinemas, setCinemas] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [refreshing, setRefreshing] = useState(false);
  // Stato del dataset dal backend (freschezza dei dati). Il booleano is_stale
  // arriva già calcolato: l'app non duplica la regola della soglia.
  const [dataset, setDataset] = useState(null);
  // true mentre si ricaricano i dati dopo un cambio data (loading resta
  // per il primo caricamento a schermo intero)
  const [updating, setUpdating] = useState(false);
  const [selectedDate, setSelectedDate] = useState(getToday);
  // Contatore dei caricamenti: solo l'ultimo avviato può scrivere lo stato.
  const lastLoadId = useRef(0);

  // Unico filtro: cinema selezionato (slug, es. 'uci-perugia'; null = tutti)
  const [selectedCinema, setSelectedCinema] = useState(null);
  const [filterModalVisible, setFilterModalVisible] = useState(false);

  const loadData = useCallback(async () => {
    // Cambiando data due volte in fretta partono due caricamenti: solo
    // l'ultimo può scrivere nello stato, altrimenti la griglia può mostrare
    // la data A con la pill della data B (e spegnere lo spinner sbagliato).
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

      // Due sole richieste per i contenuti: l'elenco cinema (serve al modal
      // filtro, anche per le sale che in questa data non hanno film) e gli
      // spettacoli della data, che il backend restituisce già denormalizzati
      // con film e cinema annidati. Prima si faceva una richiesta per cinema.
      const [cinemasData, showings] = await Promise.all([
        getCinemas(),
        getShowings({ date: selectedDate }),
      ]);
      if (!isCurrent()) return;
      setCinemas(cinemasData);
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
  }, [selectedDate]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const onRefresh = useCallback(() => {
    setRefreshing(true);
    loadData();
  }, [loadData]);

  const handleMoviePress = (movie) => {
    navigation.navigate('MovieDetail', { id: movie.id, date: selectedDate });
  };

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
  const cinemaName = (slug) => cinemas.find((c) => c.slug === slug)?.name || slug;

  const featuredMovies = filteredFilms.slice(0, 6);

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
        <Text style={styles.errorHint}>Verifica la connessione e riprova</Text>
        <TouchableOpacity
          style={styles.retryButton}
          onPress={() => {
            setLoading(true);
            loadData();
          }}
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
        {/* Header con logo centrato e bottone filtro cinema */}
        <View style={styles.header}>
          {/* Versione senza tagline: a questa dimensione non sarebbe leggibile */}
          <Image source={require('../../assets/logo_header.png')} style={styles.logo} resizeMode="contain" />
          <TouchableOpacity onPress={() => setFilterModalVisible(true)} style={styles.iconButton}>
            <Ionicons name="options" size={22} color={Colors.white} />
          </TouchableOpacity>
        </View>

        {/* Avviso programmazione vecchia: non bloccante, non copre la griglia */}
        {dataset?.is_stale && (
          <StaleDataBanner latestScrapedAt={dataset.latest_scraped_at} onRetry={onRefresh} />
        )}

        {/* Chip del filtro attivo, per vederlo e toglierlo al volo */}
        {selectedCinema && (
          <View style={styles.activeFilters}>
            <TouchableOpacity style={styles.filterChip} onPress={() => setSelectedCinema(null)}>
              <Text style={styles.filterChipText}>{cinemaName(selectedCinema)}</Text>
              <Ionicons name="close" size={14} color={Colors.white} />
            </TouchableOpacity>
          </View>
        )}

        <SwipeableHero movies={featuredMovies} onPress={handleMoviePress} />

        <DateBar selectedDate={selectedDate} onDateSelect={setSelectedDate} />

        {/* Spinner + griglia attenuata mentre si caricano gli orari
            della nuova data selezionata */}
        {updating && !refreshing && (
          <ActivityIndicator size="small" color={Colors.primary} style={styles.updatingSpinner} />
        )}

        {/* Tutti i film, ognuno una sola volta: i pallini colorati
            indicano in quali cinema è programmato */}
        <View
          style={[
            styles.rows,
            updating && styles.rowsUpdating,
            // react-native-web 0.21 depreca la prop `pointerEvents` in favore dello stile.
            updating && { pointerEvents: 'none' },
          ]}
        >
          {filteredFilms.length === 0 ? (
            <Text style={styles.noResults}>Nessun film trovato</Text>
          ) : (
            <>
              <Text style={styles.gridTitle}>
                {selectedCinema ? cinemaName(selectedCinema) : 'Tutti i film'}
              </Text>
              <MovieGrid movies={filteredFilms} onMoviePress={handleMoviePress} />
            </>
          )}
        </View>
      </ScrollView>

      {/* Modal filtro cinema */}
      <Modal
        visible={filterModalVisible}
        transparent
        animationType="slide"
        onRequestClose={() => setFilterModalVisible(false)}
      >
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Filtra per cinema</Text>
              <TouchableOpacity onPress={() => setFilterModalVisible(false)}>
                <Ionicons name="close" size={24} color={Colors.white} />
              </TouchableOpacity>
            </View>

            {[null, ...cinemas.map((c) => c.slug)].map((slug) => (
              <TouchableOpacity
                key={slug || 'all'}
                style={[
                  styles.modalOption,
                  selectedCinema === slug && styles.modalOptionActive,
                ]}
                onPress={() => {
                  setSelectedCinema(slug);
                  setFilterModalVisible(false);
                }}
              >
                <View style={styles.modalOptionLabel}>
                  <Text
                    style={[
                      styles.modalOptionText,
                      selectedCinema === slug && styles.modalOptionTextActive,
                    ]}
                  >
                    {slug ? cinemaName(slug) : 'Tutti i cinema'}
                  </Text>
                  {/* Sala senza spettacoli nella data scelta: resta
                      selezionabile, ma lo dice invece di sembrare rotta. */}
                  {slug && !cinemasWithShowings.has(slug) && (
                    <Text style={styles.modalOptionEmpty}>(nessun orario)</Text>
                  )}
                </View>
                {selectedCinema === slug && (
                  <Ionicons name="checkmark" size={20} color={Colors.primary} />
                )}
              </TouchableOpacity>
            ))}
          </View>
        </View>
      </Modal>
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
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    // Sul telefono i 50px evitano il notch; sul web non servono.
    marginTop: Platform.OS === 'web' ? 16 : 50,
    marginBottom: 12,
    paddingHorizontal: 16,
  },
  // ~44% dello schermo invece di ~60%: l'header non domina più la pagina
  logo: {
    width: 172,
    height: 52,
  },
  iconButton: {
    position: 'absolute',
    right: 16,
    padding: 8,
  },
  activeFilters: {
    flexDirection: 'row',
    alignItems: 'center',
    marginHorizontal: 16,
    marginBottom: 12,
  },
  filterChip: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.primary,
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 16,
    gap: 6,
  },
  filterChipText: {
    color: Colors.white,
    fontSize: 13,
    fontWeight: '600',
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
    marginBottom: 16,
  },
  errorHint: {
    color: Colors.primary,
    fontSize: 13,
    textAlign: 'center',
    backgroundColor: Colors.surface,
    padding: 12,
    borderRadius: 8,
  },
  rows: {
    paddingTop: 16,
  },
  rowsUpdating: {
    opacity: 0.4,
  },
  updatingSpinner: {
    marginTop: 16,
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
  gridTitle: {
    color: Colors.white,
    fontSize: 18,
    fontWeight: 'bold',
    marginLeft: 16,
    marginBottom: 12,
  },
  noResults: {
    color: Colors.gray,
    textAlign: 'center',
    padding: 24,
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.7)',
    justifyContent: 'flex-end',
  },
  modalContent: {
    backgroundColor: Colors.surface,
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    paddingBottom: 32,
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: Colors.card,
  },
  modalTitle: {
    color: Colors.white,
    fontSize: 18,
    fontWeight: 'bold',
  },
  modalOption: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 14,
    paddingHorizontal: 16,
    borderBottomWidth: 1,
    borderBottomColor: Colors.card,
  },
  modalOptionActive: {
    backgroundColor: Colors.card,
  },
  modalOptionText: {
    color: Colors.white,
    fontSize: 16,
  },
  modalOptionTextActive: {
    color: Colors.primary,
    fontWeight: '600',
  },
  modalOptionLabel: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    flexShrink: 1,
  },
  modalOptionEmpty: {
    color: Colors.gray,
    fontSize: 13,
  },
});

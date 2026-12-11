// Schermata "Cerca": ricerca film per titolo con debounce e annullamento
// delle risposte obsolete (conta solo l'ultima query digitata).
// Ha gli stessi quattro stati delle altre schermate dati: caricamento, vuoto,
// errore, offline.
import React, { useState, useRef, useEffect } from 'react';
import {
  View,
  TextInput,
  FlatList,
  ScrollView,
  Text,
  Image,
  TouchableOpacity,
  StyleSheet,
  StatusBar,
  Keyboard,
  Platform,
} from 'react-native';
import Ionicons from '@react-native-vector-icons/ionicons';
import PosterImage from '../components/PosterImage';
import Skeleton from '../components/Skeleton';
import EmptyState from '../components/EmptyState';
import ErrorState from '../components/ErrorState';
import OfflineNotice from '../components/OfflineNotice';
import AppFooter from '../components/AppFooter';
import Colors from '../constants/colors';
import { RADIUS, SPACE, TYPE } from '../constants/theme';
import { getNext7Days } from '../utils/dates';
import { useNetworkStatus } from '../utils/network';
import { searchFilms, getShowings } from '../api/api';

const SEARCH_DEBOUNCE_MS = 300;

export default function SearchTab({ navigation }) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [error, setError] = useState(null);
  const offline = useNetworkStatus();

  const debounceTimer = useRef(null);
  const requestId = useRef(0);

  useEffect(() => {
    return () => clearTimeout(debounceTimer.current);
  }, []);

  const resetSearch = () => {
    clearTimeout(debounceTimer.current);
    requestId.current += 1;
    setResults([]);
    setSearched(false);
    setLoading(false);
    setError(null);
  };

  const runSearch = async (text) => {
    if (text.trim().length < 2) return;

    const id = ++requestId.current;
    setLoading(true);
    setSearched(true);
    setError(null);
    try {
      // Due sole richieste: i film che corrispondono al testo e gli spettacoli
      // della settimana, che il backend restituisce già denormalizzati.
      const week = getNext7Days();
      const [filmsData, showings] = await Promise.all([
        searchFilms(text),
        getShowings({ date_from: week[0], date_to: week[week.length - 1] }),
      ]);

      const filmCinemaMap = {};
      filmsData.forEach((f) => {
        filmCinemaMap[f.id] = new Set();
      });

      showings.forEach((s) => {
        const cinemaName = s.cinema?.name;
        const set = filmCinemaMap[s.film?.id];
        if (cinemaName && set) set.add(cinemaName);
      });

      if (id !== requestId.current) return;

      const enriched = filmsData.map((f) => ({
        ...f,
        cinemaNames: [...(filmCinemaMap[f.id] || [])],
      }));
      setResults(enriched);
    } catch (e) {
      if (id === requestId.current) {
        console.warn('Errore nella ricerca:', e.message);
        setError('Non riesco a cercare ora. Controlla la connessione e riprova.');
      }
    } finally {
      if (id === requestId.current) setLoading(false);
    }
  };

  const handleSearch = (text) => {
    setQuery(text);
    clearTimeout(debounceTimer.current);
    if (text.trim().length < 2) {
      resetSearch();
      return;
    }
    debounceTimer.current = setTimeout(() => runSearch(text), SEARCH_DEBOUNCE_MS);
  };

  const handlePress = (film) => {
    Keyboard.dismiss();
    navigation.navigate('MovieDetail', { id: film.id });
  };

  const renderItem = ({ item }) => (
    <TouchableOpacity
      style={styles.resultItem}
      onPress={() => handlePress(item)}
      activeOpacity={0.7}
      accessibilityRole="button"
      accessibilityLabel={`Apri ${item.title}`}
    >
      {item.poster_url ? (
        <PosterImage uri={item.poster_url} style={styles.poster} />
      ) : (
        <View style={[styles.poster, styles.posterPlaceholder]}>
          <Text style={styles.posterText}>{item.title?.[0] || '?'}</Text>
        </View>
      )}
      <View style={styles.resultInfo}>
        <Text style={styles.resultTitle} numberOfLines={1}>{item.title}</Text>
        {item.runtime_minutes && (
          <Text style={styles.resultMeta}>{item.runtime_minutes} min</Text>
        )}
        {item.cinemaNames?.length > 0 && (
          <Text style={styles.resultCinemas} numberOfLines={1}>
            {item.cinemaNames.join(' · ')}
          </Text>
        )}
      </View>
      <Ionicons name="chevron-forward" size={18} color={Colors.gray} accessible={false} />
    </TouchableOpacity>
  );

  const showHint = !searched && !loading && !error;

  // Il footer legale viaggia con lo stato corrente (suggerimento, errore,
  // risultati): privacy, termini e note restano raggiungibili da Cerca in ogni
  // momento, non solo quando una ricerca ha prodotto risultati.
  const legalFooter = (
    <AppFooter
      testID="app-footer-search"
      onOpenLegal={(section) => navigation.navigate('Legal', { section })}
    />
  );

  return (
    <View style={styles.container}>
      <StatusBar barStyle="light-content" />
      <View style={styles.header}>
        <Image source={require('../../assets/logo_header.webp')} style={styles.logo} resizeMode="contain" />
      </View>

      {offline && <OfflineNotice />}

      <View style={styles.searchContainer}>
        <Ionicons name="search" size={18} color={Colors.gray} style={styles.searchIcon} accessible={false} />
        <TextInput
          testID="search-input"
          style={styles.searchInput}
          placeholder="Cerca film..."
          placeholderTextColor={Colors.gray}
          value={query}
          onChangeText={handleSearch}
          autoFocus
          returnKeyType="search"
          accessibilityLabel="Cerca un film"
        />
        {query.length > 0 && (
          <TouchableOpacity
            testID="search-clear"
            style={styles.clearButton}
            onPress={() => {
              setQuery('');
              resetSearch();
            }}
            accessibilityRole="button"
            accessibilityLabel="Pulisci la ricerca"
            activeOpacity={0.7}
          >
            <Ionicons name="close-circle" size={20} color={Colors.gray} accessible={false} />
          </TouchableOpacity>
        )}
      </View>

      {loading ? (
        <ScrollView showsVerticalScrollIndicator={false}>
          <Skeleton variant="list" count={5} testID="search-loading" />
          {legalFooter}
        </ScrollView>
      ) : error ? (
        <ScrollView showsVerticalScrollIndicator={false}>
          <ErrorState
            testID="search-error"
            title="Ricerca non disponibile"
            message={error}
            onRetry={() => runSearch(query)}
          />
          {legalFooter}
        </ScrollView>
      ) : showHint ? (
        <ScrollView showsVerticalScrollIndicator={false}>
          <EmptyState
            testID="search-empty-hint"
            icon="search-outline"
            title="Cerca un film"
            message="Scrivi almeno due lettere del titolo."
          />
          {legalFooter}
        </ScrollView>
      ) : searched && results.length === 0 ? (
        <ScrollView showsVerticalScrollIndicator={false}>
          <EmptyState
            testID="search-empty"
            icon="search-outline"
            title="Nessun film trovato"
            message="Prova con un altro titolo o con meno parole."
          />
          {legalFooter}
        </ScrollView>
      ) : (
        <FlatList
          data={results}
          keyExtractor={(item) => String(item.id)}
          renderItem={renderItem}
          contentContainerStyle={styles.list}
          showsVerticalScrollIndicator={false}
          keyboardDismissMode="on-drag"
          ListFooterComponent={legalFooter}
        />
      )}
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
    marginBottom: SPACE.xs,
  },
  logo: {
    width: 172,
    height: 52,
  },
  searchContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.surface,
    marginHorizontal: SPACE.lg,
    marginBottom: SPACE.md,
    borderRadius: RADIUS.button,
    paddingHorizontal: SPACE.md,
    minHeight: 44,
    borderWidth: 1,
    borderColor: Colors.border,
  },
  searchIcon: {
    marginRight: SPACE.sm,
  },
  searchInput: {
    flex: 1,
    color: Colors.white,
    fontSize: TYPE.body,
    paddingVertical: SPACE.sm,
    minHeight: 44,
  },
  clearButton: {
    width: 44,
    height: 44,
    alignItems: 'center',
    justifyContent: 'center',
  },
  list: {
    paddingHorizontal: SPACE.lg,
  },
  resultItem: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: SPACE.md,
    minHeight: 76,
    borderBottomWidth: 1,
    borderBottomColor: Colors.border,
  },
  poster: {
    width: 45,
    height: 67,
    borderRadius: RADIUS.poster,
    marginRight: SPACE.md,
  },
  posterPlaceholder: {
    backgroundColor: Colors.card,
    justifyContent: 'center',
    alignItems: 'center',
  },
  posterText: {
    color: Colors.lightGray,
    fontSize: TYPE.heading,
    fontWeight: '700',
  },
  resultInfo: {
    flex: 1,
  },
  resultTitle: {
    color: Colors.white,
    fontSize: TYPE.body,
    fontWeight: '600',
    marginBottom: 2,
  },
  resultMeta: {
    color: Colors.gray,
    fontSize: TYPE.caption,
    marginBottom: 2,
  },
  resultCinemas: {
    color: Colors.primaryText,
    fontSize: TYPE.caption,
  },
});


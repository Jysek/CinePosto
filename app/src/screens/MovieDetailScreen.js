// Schermata dettaglio film: poster, metadati, trama, link al trailer, orari
// raggruppati per cinema nella data scelta, condivisione e file .ics.
// Le tre azioni principali (biglietti, condivisione, calendario) stanno sopra
// la piega: chi apre il dettaglio non deve cercarle scorrendo.
import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  View,
  Text,
  Image,
  ScrollView,
  TouchableOpacity,
  StyleSheet,
  StatusBar,
  Linking,
  Platform,
} from 'react-native';
import Ionicons from '@react-native-vector-icons/ionicons';
import PosterImage from '../components/PosterImage';
import CinemaBadge from '../components/CinemaBadge';
import Skeleton from '../components/Skeleton';
import EmptyState from '../components/EmptyState';
import ErrorState from '../components/ErrorState';
import OfflineNotice from '../components/OfflineNotice';
import AppFooter from '../components/AppFooter';
import Colors from '../constants/colors';
import { RADIUS, SPACE, TYPE } from '../constants/theme';
import { cinemaColor } from '../constants/cinemas';
import { getToday, getNext7Days, formatShortDate, isToday } from '../utils/dates';
import { getFilmById } from '../api/api';
import { useCity } from '../context/CityContext';
import { hasScope, scopeLabel } from '../utils/cities';
import { useNetworkStatus } from '../utils/network';
import { shareFilm } from '../utils/share';
import { buildIcs, downloadIcsWeb, icsFileName, shareIcsFile } from '../utils/ics';
import { ANALYTICS_EVENTS, trackEvent } from '../utils/analytics';

const HEADER_HEIGHT = 240;

// Trama collassata: il bottone «Leggi di più» compare solo se il testo occupa
// davvero più righe del limite. La soglia in caratteri (120) era fuorviante:
// a schermo largo 700 caratteri stanno in 3 righe, a schermo stretto 100 no.
const SYNOPSIS_COLLAPSED_LINES = 3;
const SYNOPSIS_LINE_HEIGHT = 22;
const SYNOPSIS_COLLAPSED_HEIGHT = SYNOPSIS_COLLAPSED_LINES * SYNOPSIS_LINE_HEIGHT;
const HEIGHT_TOLERANCE_PX = 1;

// blurRadius non funziona su react-native-web: sul web la sfocatura si fa con
// la CSS filter.
const WEB_BLUR = Platform.OS === 'web' ? { filter: 'blur(22px)' } : null;

export default function MovieDetailScreen({ route, navigation }) {
  // Un deep link senza id è un caso previsto: si mostra il messaggio, non si
  // manda in crash la schermata su `route.params`.
  const { id, date } = route.params ?? {};
  const { scope } = useCity();
  const offline = useNetworkStatus();
  const [film, setFilm] = useState(null);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [error, setError] = useState(null);
  const [selectedDate, setSelectedDate] = useState(date || getToday);
  const [synopsisExpanded, setSynopsisExpanded] = useState(false);
  const [synopsisOverflows, setSynopsisOverflows] = useState(false);
  const [showings, setShowings] = useState([]);
  const [shareFeedback, setShareFeedback] = useState(null);
  const [calendarFeedback, setCalendarFeedback] = useState(null);

  const loadFilm = useCallback(async () => {
    setLoading(true);
    setError(null);
    setNotFound(false);
    try {
      // Dettagli del film e, insieme, i suoi spettacoli già denormalizzati
      // con il cinema annidato.
      const data = await getFilmById(id);
      setFilm(data);

      // Contesto città (A7): si mostrano le sale della città o regione
      // scelta, non quelle a 800 km. Senza città si mostra tutto.
      const inScope = (data.showings || []).filter((s) => {
        if (!hasScope(scope)) return true;
        if (scope.city) return s.cinema?.city === scope.city;
        return s.cinema?.region === scope.region;
      });

      // Il backend restituisce gli spettacoli da oggi in poi, anche oltre i
      // 7 giorni: li si riporta alla finestra del selettore date.
      const week = new Set(getNext7Days());
      const inWeek = inScope.filter((s) => week.has(s.date));
      setShowings(inWeek);
      // Molti film sono programmati in un solo giorno: se la data d'ingresso
      // non ha spettacoli, salta alla prima data utile.
      const avail = [...new Set(inWeek.map((s) => s.date))].sort();
      setSelectedDate((cur) => (avail.length && !avail.includes(cur) ? avail[0] : cur));
    } catch (e) {
      // «Film non trovato» è un 404 vero: non è un errore di rete. Tutto il
      // resto è un errore temporaneo con un pulsante per riprovare.
      if (e.message === 'Film non trovato') {
        setFilm(null);
        setNotFound(true);
      } else {
        setFilm(null);
        setError(e.message);
      }
    } finally {
      setLoading(false);
    }
  }, [id, scope.city, scope.region]);

  useEffect(() => {
    // Dipendenze reali: l'id e i campi dello scope. `loadFilm` cambia identità
    // a ogni render del provider, ma i suoi input no: usarlo come dipendenza
    // rilancerebbe la richiesta a ogni tick.
    loadFilm();
  }, [id, scope.city, scope.region]);

  // Raggruppa gli spettacoli del giorno selezionato per cinema.
  const groupedShowtimes = useMemo(() => {
    const groups = {};
    showings
      .filter((s) => s.date === selectedDate)
      .forEach((show) => {
        const slug = show.cinema?.slug || 'sconosciuto';
        if (!groups[slug]) {
          groups[slug] = {
            slug,
            name: show.cinema?.name || slug,
            address: show.cinema?.address || null,
            buy_url: show.buy_url,
            displayTitle: null,
            entries: [],
          };
        }
        if (!groups[slug].displayTitle && show.display_title?.trim()) {
          groups[slug].displayTitle = show.display_title.trim();
        }
        const times = Array.isArray(show.times) ? show.times : [];
        times.forEach((time) => {
          groups[slug].entries.push({
            time,
            screen: show.screen,
            language: show.language,
            buy_url: show.buy_url,
          });
        });
      });

    return Object.values(groups).sort((a, b) => a.name.localeCompare(b.name));
  }, [showings, selectedDate]);

  useEffect(() => {
    if (!film?.id) return;
    trackEvent(ANALYTICS_EVENTS.FILM_OPEN, { filmId: film.id });
  }, [film?.id]);

  const dates = useMemo(() => getNext7Days(), []);

  // Acquisto: il click si misura prima di uscire dall'app. Senza URL non c'è
  // nessun click da misurare e non si apre nulla.
  const openBuyUrl = (url, cinemaSlug) => {
    if (!url) return;
    trackEvent(ANALYTICS_EVENTS.BUY_CLICK, { filmId: film.id, cinemaSlug });
    Linking.openURL(url);
  };

  const handleShare = async () => {
    trackEvent(ANALYTICS_EVENTS.SHARE, { filmId: film.id });
    try {
      const result = await shareFilm(film);
      setShareFeedback(result.copied ? 'Link copiato negli appunti.' : null);
    } catch (error) {
      console.warn('Condivisione non riuscita:', error.message);
      setShareFeedback('Condivisione non disponibile su questo dispositivo.');
    }
  };

  // "Aggiungi al calendario" per un gruppo cinema: evento sul primo orario
  // del giorno scelto. Web = download del file; telefono = foglio di
  // condivisione, così il calendario di sistema importa l'evento.
  const handleAddToCalendar = async (group) => {
    const entry = group?.entries?.[0];
    if (!entry) return;
    const cinema = { slug: group.slug, name: group.name, address: group.address };
    try {
      const content = buildIcs({
        film,
        cinema,
        date: selectedDate,
        time: entry.time,
      });
      const fileName = icsFileName(film, cinema, selectedDate);
      if (Platform.OS === 'web') {
        downloadIcsWeb(content, fileName);
      } else {
        await shareIcsFile(content, fileName);
      }
      setCalendarFeedback(
        `${film.title} · ${group.name} · ${isToday(selectedDate) ? 'oggi' : formatShortDate(selectedDate)} ore ${entry.time}`
      );
    } catch (error) {
      console.warn('Calendario non preparato:', error.message);
      setCalendarFeedback('Non riesco a preparare il file del calendario.');
    }
  };

  if (loading) {
    return (
      <View style={styles.container}>
        <StatusBar barStyle="light-content" />
        <Skeleton variant="detail" />
      </View>
    );
  }

  if (notFound) {
    return (
      <View style={styles.container}>
        <StatusBar barStyle="light-content" />
        <EmptyState
          icon="film-outline"
          title="Film non trovato"
          message="Il link potrebbe essere vecchio o il film non è più in programmazione."
          actionLabel="Torna indietro"
          onAction={() => navigation.goBack()}
          testID="movie-not-found"
        />
      </View>
    );
  }

  if (error) {
    return (
      <View style={styles.container}>
        <StatusBar barStyle="light-content" />
        <ErrorState
          title="Errore di connessione"
          message={error}
          onRetry={loadFilm}
          secondaryLabel="Torna indietro"
          onSecondary={() => navigation.goBack()}
          testID="movie-error"
        />
      </View>
    );
  }

  if (!film) return null;

  const posterUrl = film.poster_url || null;
  const genres = film.genres?.split(',').map((g) => g.trim()).join(' · ') || '';
  const firstGroup = groupedShowtimes[0] || null;
  const primaryBuyUrl = firstGroup?.buy_url || null;

  return (
    <View style={styles.container}>
      <StatusBar barStyle="light-content" />
      <ScrollView showsVerticalScrollIndicator={false}>
        {offline && <OfflineNotice onRetry={loadFilm} />}

        <View style={styles.headerBackdrop}>
          {posterUrl ? (
            <Image
              source={{ uri: posterUrl }}
              style={[styles.backdrop, WEB_BLUR]}
              resizeMode="cover"
              blurRadius={20}
            />
          ) : (
            <View style={styles.backdrop} />
          )}
          <View style={styles.backdropScrim} />
          <TouchableOpacity
            style={styles.backButton}
            onPress={() => navigation.goBack()}
            accessibilityRole="button"
            accessibilityLabel="Torna indietro"
            activeOpacity={0.7}
          >
            <Ionicons name="arrow-back" size={24} color={Colors.white} />
          </TouchableOpacity>
        </View>

        <View style={styles.content}>
          <View style={styles.header}>
            {posterUrl && <PosterImage uri={posterUrl} style={styles.poster} />}
            <View style={styles.headerInfo}>
              <Text style={styles.title}>{film.title}</Text>
              <View style={styles.metaRow}>
                {film.runtime_minutes && (
                  <Text style={styles.metaText}>{film.runtime_minutes} min</Text>
                )}
                {film.runtime_minutes && film.director && (
                  <Text style={styles.metaDot}>•</Text>
                )}
                {film.director && <Text style={styles.metaText}>{film.director}</Text>}
              </View>
              {genres ? <Text style={styles.genres}>{genres}</Text> : null}
              {film.year ? <Text style={styles.year}>{film.year}</Text> : null}
            </View>
          </View>

          {/* Le tre azioni sopra la piega: acquisto (o orari), condivisione,
              calendario. Il calendario usa il primo gruppo della data scelta. */}
          <View style={styles.actionRow}>
            <TouchableOpacity
              testID="detail-primary-action"
              style={styles.actionPrimary}
              onPress={() => {
                if (primaryBuyUrl) openBuyUrl(primaryBuyUrl, firstGroup.slug);
              }}
              disabled={!primaryBuyUrl}
              accessibilityRole="button"
              accessibilityLabel={primaryBuyUrl ? 'Acquista biglietti' : 'Biglietti non disponibili'}
              accessibilityState={{ disabled: !primaryBuyUrl }}
              activeOpacity={0.7}
            >
              <Ionicons
                name="ticket-outline"
                size={18}
                color={primaryBuyUrl ? Colors.dark : Colors.gray}
              />
              <Text style={primaryBuyUrl ? styles.actionPrimaryText : styles.actionDisabledText}>
                Biglietti
              </Text>
            </TouchableOpacity>

            <TouchableOpacity
              testID="share-film"
              style={styles.actionSecondary}
              onPress={handleShare}
              accessibilityRole="button"
              accessibilityLabel="Condividi questo film"
              activeOpacity={0.7}
            >
              <Ionicons name="share-social-outline" size={18} color={Colors.white} />
              <Text style={styles.actionSecondaryText}>Condividi</Text>
            </TouchableOpacity>

            <TouchableOpacity
              testID="detail-calendar-action"
              style={[styles.actionSecondary, !firstGroup && styles.actionDisabled]}
              onPress={() => handleAddToCalendar(firstGroup)}
              disabled={!firstGroup}
              accessibilityRole="button"
              accessibilityLabel="Aggiungi al calendario"
              accessibilityState={{ disabled: !firstGroup }}
              activeOpacity={0.7}
            >
              <Ionicons
                name="calendar-outline"
                size={18}
                color={firstGroup ? Colors.white : Colors.gray}
              />
              <Text style={firstGroup ? styles.actionSecondaryText : styles.actionDisabledText}>
                Calendario
              </Text>
            </TouchableOpacity>
          </View>

          {shareFeedback && (
            <Text style={styles.feedback} testID="share-feedback">
              {shareFeedback}
            </Text>
          )}

          {film.synopsis ? (
            <View style={styles.section}>
              <Text style={styles.sectionTitle}>Trama</Text>
              <View style={styles.synopsisMeasureBox} pointerEvents="none">
                <Text
                  style={[styles.overview, styles.synopsisMeasure]}
                  onLayout={({ nativeEvent: { layout } }) =>
                    setSynopsisOverflows(
                      layout.height > SYNOPSIS_COLLAPSED_HEIGHT + HEIGHT_TOLERANCE_PX
                    )
                  }
                  accessible={false}
                >
                  {film.synopsis}
                </Text>
              </View>
              <Text
                style={styles.overview}
                numberOfLines={synopsisExpanded ? undefined : SYNOPSIS_COLLAPSED_LINES}
              >
                {film.synopsis}
              </Text>
              {synopsisOverflows && (
                <TouchableOpacity
                  onPress={() => setSynopsisExpanded(!synopsisExpanded)}
                  accessibilityRole="button"
                  accessibilityLabel={synopsisExpanded ? 'Mostra meno' : 'Leggi di più...'}
                  accessibilityHint={synopsisExpanded ? 'Riduce la trama a tre righe' : 'Mostra tutta la trama'}
                  accessibilityState={{ expanded: synopsisExpanded }}
                  activeOpacity={0.7}
                  style={styles.inlineAction}
                >
                  <Text style={styles.readMore}>
                    {synopsisExpanded ? 'Mostra meno' : 'Leggi di più...'}
                  </Text>
                </TouchableOpacity>
              )}
            </View>
          ) : null}

          <View style={styles.section}>
            <TouchableOpacity
              style={styles.trailerButton}
              onPress={() => {
                const q = encodeURIComponent(`${film.title} trailer`);
                Linking.openURL(`https://www.youtube.com/results?search_query=${q}`);
              }}
              accessibilityRole="button"
              accessibilityLabel="Guarda trailer su YouTube"
              activeOpacity={0.7}
            >
              <Ionicons name="logo-youtube" size={20} color={Colors.primaryText} />
              <Text style={styles.trailerButtonText}>Guarda trailer</Text>
            </TouchableOpacity>
          </View>

          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Orari per data</Text>
            {hasScope(scope) && (
              <View style={styles.scopeRow} testID="movie-scope-label">
                <Ionicons name="location-outline" size={14} color={Colors.primaryText} />
                <Text style={styles.scopeText}>Orari a {scopeLabel(scope)}</Text>
              </View>
            )}
            <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.dateScroll}>
              {dates.map((day) => (
                <TouchableOpacity
                  key={day}
                  style={[
                    styles.dateTab,
                    selectedDate === day && styles.dateTabActive,
                    isToday(day) && styles.dateTabToday,
                  ]}
                  onPress={() => setSelectedDate(day)}
                  accessibilityRole="button"
                  accessibilityLabel={
                    isToday(day)
                      ? 'Oggi'
                      : `Orari di ${formatShortDate(day)}`
                  }
                  accessibilityState={{ selected: selectedDate === day }}
                  activeOpacity={0.7}
                >
                  <Text
                    style={[
                      styles.dateTabText,
                      selectedDate === day && styles.dateTabTextActive,
                    ]}
                  >
                    {isToday(day) ? 'Oggi' : formatShortDate(day)}
                  </Text>
                </TouchableOpacity>
              ))}
            </ScrollView>
          </View>

          {groupedShowtimes.length > 0 ? (
            <View style={styles.section} testID="movie-showtimes">
              <Text style={styles.sectionTitle}>
                Orari — {isToday(selectedDate) ? 'Oggi' : formatShortDate(selectedDate)}
              </Text>
              {groupedShowtimes.map((group) => (
                <View key={group.slug} style={styles.showCard}>
                  <View style={styles.showHeader}>
                    <CinemaBadge slug={group.slug} name={group.name} size={32} />
                    <Text style={styles.cinemaName}>{group.name}</Text>
                    <View
                      style={[styles.cinemaDot, { backgroundColor: cinemaColor(group.slug) }]}
                      accessible={false}
                    />
                  </View>
                  {group.displayTitle && group.displayTitle !== film.title && (
                    <Text style={styles.cinemaDisplayTitle}>{group.displayTitle}</Text>
                  )}
                  <View style={styles.timesRow}>
                    {group.entries.map((entry, eIdx) => (
                      <TouchableOpacity
                        key={eIdx}
                        testID={`buy-time-${group.slug}-${entry.time}`}
                        style={styles.timeChip}
                        onPress={() => openBuyUrl(entry.buy_url, group.slug)}
                        accessibilityRole="button"
                        accessibilityLabel={`${entry.time}${entry.screen ? `, sala ${entry.screen}` : ''}${entry.language ? `, ${entry.language}` : ''}`}
                        activeOpacity={0.7}
                      >
                        <Text style={styles.timeText}>{entry.time}</Text>
                        <View style={styles.timeDetails}>
                          {entry.language && (
                            <Text style={styles.timeDetailText}>{entry.language}</Text>
                          )}
                          {entry.screen && (
                            <Text style={styles.timeDetailText}>Sala {entry.screen}</Text>
                          )}
                        </View>
                      </TouchableOpacity>
                    ))}
                  </View>
                  {group.buy_url && (
                    <TouchableOpacity
                      testID={`buy-cinema-${group.slug}`}
                      onPress={() => openBuyUrl(group.buy_url, group.slug)}
                      accessibilityRole="link"
                      accessibilityLabel={`Vai al sito di ${group.name}`}
                      activeOpacity={0.7}
                      style={styles.inlineAction}
                    >
                      <Text style={styles.linkText}>Vai al sito →</Text>
                    </TouchableOpacity>
                  )}
                  <TouchableOpacity
                    testID={`calendar-add-${group.slug}`}
                    style={styles.calendarButton}
                    onPress={() => handleAddToCalendar(group)}
                    accessibilityRole="button"
                    accessibilityLabel={`Aggiungi al calendario ${group.name}`}
                    activeOpacity={0.7}
                  >
                    <Ionicons name="calendar-outline" size={16} color={Colors.primaryText} />
                    <Text style={styles.calendarButtonText}>Aggiungi al calendario</Text>
                  </TouchableOpacity>
                </View>
              ))}
            </View>
          ) : (
            <EmptyState
              icon="calendar-outline"
              title="Nessun orario"
              message={
                hasScope(scope)
                  ? `Nessuna sala a ${scope.city || scope.region} per questo film, in questa data.`
                  : `Nessun orario disponibile per ${isToday(selectedDate) ? 'oggi' : formatShortDate(selectedDate)}`
              }
              testID="movie-empty-showtimes"
            />
          )}

          {calendarFeedback && (
            <Text style={styles.feedback} testID="calendar-feedback">
              {calendarFeedback}
            </Text>
          )}
        </View>

        {/* Il footer chiude la pagina dettaglio: da un film si raggiungono i
            testi legali senza tornare indietro alla Home. */}
        <AppFooter
          testID="app-footer-detail"
          onOpenLegal={(section) => navigation.navigate('Legal', { section })}
        />
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  headerBackdrop: {
    height: HEADER_HEIGHT,
    backgroundColor: Colors.surface,
    overflow: 'hidden',
  },
  backdrop: {
    ...StyleSheet.absoluteFillObject,
  },
  backdropScrim: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: 'rgba(11, 11, 13, 0.55)',
  },
  backButton: {
    position: 'absolute',
    top: Platform.OS === 'web' ? 16 : 48,
    left: SPACE.lg,
    width: 44,
    height: 44,
    borderRadius: 22,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: Colors.overlay,
  },
  content: {
    padding: SPACE.lg,
    marginTop: -SPACE.xl,
  },
  header: {
    flexDirection: 'row',
    gap: SPACE.md,
    marginBottom: SPACE.lg,
  },
  poster: {
    width: 100,
    height: 150,
    borderRadius: RADIUS.poster,
  },
  headerInfo: {
    flex: 1,
    justifyContent: 'flex-end',
    paddingBottom: SPACE.xs,
  },
  title: {
    color: Colors.white,
    fontSize: TYPE.title,
    fontWeight: '800',
    lineHeight: 30,
    marginBottom: SPACE.xs,
  },
  metaRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: SPACE.xs,
    marginBottom: SPACE.xs,
    flexWrap: 'wrap',
  },
  metaText: {
    color: Colors.lightGray,
    fontSize: TYPE.label,
  },
  metaDot: {
    color: Colors.gray,
    fontSize: TYPE.label,
  },
  genres: {
    color: Colors.lightGray,
    fontSize: TYPE.caption,
    marginBottom: SPACE.xs,
  },
  year: {
    color: Colors.gray,
    fontSize: TYPE.caption,
  },
  actionRow: {
    flexDirection: 'row',
    gap: SPACE.sm,
    marginBottom: SPACE.lg,
  },
  actionPrimary: {
    flex: 1,
    minHeight: 48,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    backgroundColor: Colors.white,
    borderRadius: RADIUS.button,
    paddingHorizontal: SPACE.sm,
  },
  actionSecondary: {
    flex: 1,
    minHeight: 48,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
    backgroundColor: Colors.surface,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: RADIUS.button,
    paddingHorizontal: SPACE.sm,
  },
  actionDisabled: {
    opacity: 0.55,
  },
  actionPrimaryText: {
    color: Colors.dark,
    fontSize: TYPE.caption,
    fontWeight: '800',
  },
  actionSecondaryText: {
    color: Colors.white,
    fontSize: TYPE.caption,
    fontWeight: '700',
  },
  actionDisabledText: {
    color: Colors.gray,
    fontSize: TYPE.caption,
    fontWeight: '700',
  },
  section: {
    marginBottom: SPACE.xl,
  },
  sectionTitle: {
    color: Colors.white,
    fontSize: TYPE.heading,
    fontWeight: '700',
    marginBottom: SPACE.sm,
  },
  scopeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    marginTop: -SPACE.xs,
    marginBottom: SPACE.sm,
  },
  scopeText: {
    color: Colors.primaryText,
    fontSize: TYPE.label,
    fontWeight: '600',
  },
  overview: {
    color: Colors.lightGray,
    fontSize: TYPE.body,
    lineHeight: SYNOPSIS_LINE_HEIGHT,
  },
  synopsisMeasureBox: {
    position: 'relative',
  },
  synopsisMeasure: {
    position: 'absolute',
    top: 0,
    left: 0,
    right: 0,
    opacity: 0,
  },
  readMore: {
    color: Colors.primaryText,
    fontSize: TYPE.label,
    fontWeight: '600',
  },
  inlineAction: {
    minHeight: 44,
    justifyContent: 'center',
  },
  dateScroll: {
    marginBottom: SPACE.sm,
  },
  dateTab: {
    minHeight: 44,
    justifyContent: 'center',
    paddingHorizontal: SPACE.lg,
    borderRadius: RADIUS.chip,
    backgroundColor: Colors.surface,
    marginRight: SPACE.sm,
  },
  dateTabActive: {
    backgroundColor: Colors.white,
  },
  dateTabToday: {
    borderWidth: 1,
    borderColor: Colors.primary,
  },
  dateTabText: {
    color: Colors.lightGray,
    fontSize: TYPE.label,
  },
  dateTabTextActive: {
    color: Colors.dark,
    fontWeight: '800',
  },
  showCard: {
    backgroundColor: Colors.surface,
    borderRadius: RADIUS.card,
    padding: SPACE.md,
    marginBottom: SPACE.sm,
  },
  showHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: SPACE.sm,
    marginBottom: SPACE.md,
  },
  cinemaName: {
    color: Colors.white,
    fontSize: TYPE.body,
    fontWeight: '700',
    flex: 1,
  },
  cinemaDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  cinemaDisplayTitle: {
    color: Colors.lightGray,
    fontSize: TYPE.label,
    fontStyle: 'italic',
    marginTop: -SPACE.xs,
    marginBottom: SPACE.sm,
  },
  timesRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: SPACE.sm,
    marginBottom: SPACE.sm,
  },
  timeChip: {
    backgroundColor: Colors.card,
    paddingHorizontal: SPACE.md,
    paddingVertical: SPACE.sm,
    borderRadius: RADIUS.button,
    minWidth: 80,
    minHeight: 44,
    justifyContent: 'center',
  },
  timeText: {
    color: Colors.white,
    fontSize: TYPE.body,
    fontWeight: '700',
    marginBottom: 2,
  },
  timeDetails: {
    flexDirection: 'row',
    gap: 6,
  },
  timeDetailText: {
    color: Colors.gray,
    fontSize: TYPE.micro,
  },
  linkText: {
    color: Colors.primaryText,
    fontSize: TYPE.label,
    fontWeight: '600',
    marginTop: SPACE.xs,
    minHeight: 24,
  },
  trailerButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: Colors.surface,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: RADIUS.button,
    paddingVertical: SPACE.md,
    minHeight: 44,
    gap: SPACE.sm,
  },
  trailerButtonText: {
    color: Colors.white,
    fontSize: TYPE.body,
    fontWeight: '700',
  },
  calendarButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: SPACE.sm,
    marginTop: SPACE.sm,
    minHeight: 44,
    borderWidth: 1,
    borderColor: Colors.border,
    borderRadius: RADIUS.button,
  },
  calendarButtonText: {
    color: Colors.primaryText,
    fontSize: TYPE.label,
    fontWeight: '600',
  },
  feedback: {
    color: Colors.lightGray,
    fontSize: TYPE.label,
    marginTop: SPACE.sm,
    textAlign: 'center',
  },
});

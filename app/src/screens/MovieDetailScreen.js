// Schermata dettaglio film: poster, metadati, trama, link al trailer, orari
// raggruppati per cinema nella data scelta, condivisione e file .ics.
import React, { useEffect, useState, useMemo } from 'react';
import {
  View,
  Text,
  Image,
  ScrollView,
  TouchableOpacity,
  StyleSheet,
  ActivityIndicator,
  StatusBar,
  Linking,
  Platform,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import Ionicons from '@react-native-vector-icons/ionicons';
import PosterImage from '../components/PosterImage';
import CinemaBadge from '../components/CinemaBadge';
import Colors from '../constants/colors';
import { cinemaColor } from '../constants/cinemas';
import { getToday, getNext7Days, formatShortDate, isToday } from '../utils/dates';
import { getFilmById } from '../api/api';
import { useCity } from '../context/CityContext';
import { hasScope, scopeLabel } from '../utils/cities';
import { shareFilm } from '../utils/share';
import { buildIcs, downloadIcsWeb, icsFileName, shareIcsFile } from '../utils/ics';
import { ANALYTICS_EVENTS, trackEvent } from '../utils/analytics';

const HEADER_HEIGHT = 300;

// Trama collassata: il bottone «Leggi di più» compare solo se il testo occupa
// davvero più righe del limite. La soglia in caratteri (120) era fuorviante:
// a schermo largo 700 caratteri stanno in 3 righe, a schermo stretto 100 no.
const SYNOPSIS_COLLAPSED_LINES = 3;
// Line height di styles.overview: costante unica per stile e misura.
const SYNOPSIS_LINE_HEIGHT = 22;
const SYNOPSIS_COLLAPSED_HEIGHT = SYNOPSIS_COLLAPSED_LINES * SYNOPSIS_LINE_HEIGHT;
// Tolleranza per gli arrotondamenti sub-pixel della misura sul web: un testo
// di esattamente 3 righe (66px) non deve far comparire il bottone.
const HEIGHT_TOLERANCE_PX = 1;

// blurRadius non funziona su react-native-web: sul web la sfocatura si fa con
// la CSS filter.
const WEB_BLUR = Platform.OS === 'web' ? { filter: 'blur(22px)' } : null;

export default function MovieDetailScreen({ route, navigation }) {
  // Un deep link senza id è un caso previsto: si mostra il messaggio, non si
  // manda in crash la schermata su `route.params`.
  const { id, date } = route.params ?? {};
  const { scope } = useCity();
  const [film, setFilm] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedDate, setSelectedDate] = useState(date || getToday);
  const [synopsisExpanded, setSynopsisExpanded] = useState(false);
  // La trama sfora le righe di collasso? Lo dice la misura del testo
  // invisibile (onLayout), non la lunghezza in caratteri.
  const [synopsisOverflows, setSynopsisOverflows] = useState(false);
  // Orari di questo film, ognuno con il proprio `cinema` (per raggrupparli).
  const [showings, setShowings] = useState([]);
  // Esito di condivisione e calendario: messaggio comprensibile, mai stack trace.
  const [shareFeedback, setShareFeedback] = useState(null);
  const [calendarFeedback, setCalendarFeedback] = useState(null);

  useEffect(() => {
    const load = async () => {
      try {
        // Dettagli del film (titolo, trama, poster, ecc.) e, insieme, i suoi
        // spettacoli: il dettaglio ora li include già denormalizzati con il
        // cinema annidato (prima si interrogava la programmazione di ogni
        // cinema e si teneva solo questo film).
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
        // 7 giorni: li si riporta alla finestra del selettore date, altrimenti
        // una data fuori finestra risulterebbe selezionata senza tab attivo.
        const week = new Set(getNext7Days());
        const inWeek = inScope.filter((s) => week.has(s.date));
        setShowings(inWeek);
        // Molti film sono programmati in un solo giorno: se la data d'ingresso
        // non ha spettacoli per questo film, salta alla prima data utile.
        const avail = [...new Set(inWeek.map((s) => s.date))].sort();
        setSelectedDate((cur) => (avail.length && !avail.includes(cur) ? avail[0] : cur));
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [id, scope.city, scope.region]);

  // Raggruppa gli spettacoli del giorno selezionato per cinema, ordinati per
  // nome (i cinema arrivano dall'API, non c'è più un ordine fisso hardcoded).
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
            // Forma pubblicata dalla sala, assente quando coincide col canonico.
            displayTitle: null,
            entries: [],
          };
        }
        // Sottotitolo del gruppo: la prima forma non vuota dei suoi spettacoli.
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

  const dates = useMemo(() => getNext7Days(), []);

  // Apertura del film misurata una volta per id. Senza sink (analisi spenta)
  // l'evento resta sul dispositivo e non esce da nessuna parte.
  useEffect(() => {
    if (!film?.id) return;
    trackEvent(ANALYTICS_EVENTS.FILM_OPEN, { filmId: film.id });
  }, [film?.id]);

  if (loading) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator size="large" color={Colors.primary} />
      </View>
    );
  }

  // Senza questo bottone l'utente resterebbe bloccato: l'header
  // di navigazione è nascosto, quindi non c'è altro modo di tornare indietro.
  if (!film) {
    return (
      <View style={styles.centered}>
        <Text style={styles.errorText}>Film non trovato</Text>
        <TouchableOpacity
          style={styles.errorBackButton}
          onPress={() => navigation.goBack()}
          activeOpacity={0.7}
        >
          <Ionicons name="arrow-back" size={18} color={Colors.white} />
          <Text style={styles.errorBackText}>Torna indietro</Text>
        </TouchableOpacity>
      </View>
    );
  }

  const posterUrl = film.poster_url || null;
  const genres = film.genres?.split(',').map((g) => g.trim()).join(' · ') || '';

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
    const entry = group.entries[0];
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

  return (
    <View style={styles.container}>
      <StatusBar barStyle="light-content" />
      <ScrollView showsVerticalScrollIndicator={false}>
        {/* Poster as header */}
        <View style={{ height: HEADER_HEIGHT, overflow: 'hidden' }}>
          {posterUrl ? (
            <Image
              source={{ uri: posterUrl }}
              style={[styles.backdrop, WEB_BLUR]}
              resizeMode="cover"
              blurRadius={20}
            />
          ) : (
            <View style={[styles.backdrop, styles.backdropPlaceholder]} />
          )}
          <LinearGradient
            colors={['rgba(0,0,0,0.3)', Colors.background]}
            style={StyleSheet.absoluteFill}
          />
          <TouchableOpacity
            style={styles.backButton}
            onPress={() => navigation.goBack()}
          >
            <Ionicons name="arrow-back" size={24} color={Colors.white} />
          </TouchableOpacity>
        </View>

        {/* Content */}
        <View style={styles.content}>
          <View style={styles.header}>
            {posterUrl && (
              <PosterImage uri={posterUrl} style={styles.poster} />
            )}
            <View style={styles.headerInfo}>
              <Text style={styles.title}>{film.title}</Text>
              <View style={styles.metaRow}>
                {film.runtime_minutes && (
                  <Text style={styles.metaText}>{film.runtime_minutes} min</Text>
                )}
                {film.runtime_minutes && film.director && (
                  <Text style={styles.metaDot}>•</Text>
                )}
                {film.director && (
                  <Text style={styles.metaText}>{film.director}</Text>
                )}
              </View>
              {genres ? <Text style={styles.genres}>{genres}</Text> : null}
              {film.year && (
                <Text style={styles.year}>{film.year}</Text>
              )}
            </View>
          </View>

          {/* Condivisione: link web assoluto, foglio di sistema o appunti */}
          <View style={styles.section}>
            <TouchableOpacity
              testID="share-film"
              style={styles.shareButton}
              onPress={handleShare}
              accessibilityRole="button"
              accessibilityLabel="Condividi questo film"
              activeOpacity={0.7}
            >
              <Ionicons name="share-social-outline" size={18} color={Colors.white} />
              <Text style={styles.shareButtonText}>Condividi</Text>
            </TouchableOpacity>
            {shareFeedback && (
              <Text style={styles.feedback} testID="share-feedback">
                {shareFeedback}
              </Text>
            )}
          </View>

          {/* Trama */}
          {film.synopsis ? (
            <View style={styles.section}>
              <Text style={styles.sectionTitle}>Trama</Text>
              {/* Misuratore invisibile, senza clamp: con onLayout dice l'altezza
                  naturale del testo, così il bottone esiste solo quando serve. */}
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
                  accessibilityState={{ expanded: synopsisExpanded }}
                >
                  <Text style={styles.readMore}>
                    {synopsisExpanded ? 'Mostra meno' : 'Leggi di più...'}
                  </Text>
                </TouchableOpacity>
              )}
            </View>
          ) : null}

          {/* Trailer */}
          <View style={styles.section}>
            <TouchableOpacity
              style={styles.trailerButton}
              onPress={() => {
                const q = encodeURIComponent(`${film.title} trailer`);
                Linking.openURL(`https://www.youtube.com/results?search_query=${q}`);
              }}
              activeOpacity={0.7}
            >
              <Ionicons name="logo-youtube" size={20} color="#FF0000" />
              <Text style={styles.trailerButtonText}>Guarda trailer</Text>
            </TouchableOpacity>
          </View>

          {/* Date selector */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Orari per data</Text>
            {/* Contesto A7/D3: la città o regione si legge sempre accanto agli
                orari, anche quando la data scelta non ha spettacoli. */}
            {hasScope(scope) && (
              <View style={styles.scopeRow} testID="movie-scope-label">
                <Ionicons name="location-outline" size={14} color={Colors.primary} />
                <Text style={styles.scopeText}>Orari a {scopeLabel(scope)}</Text>
              </View>
            )}
            <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.dateScroll}>
              {dates.map((date) => (
                <TouchableOpacity
                  key={date}
                  style={[
                    styles.dateTab,
                    selectedDate === date && styles.dateTabActive,
                    isToday(date) && styles.dateTabToday,
                  ]}
                  onPress={() => setSelectedDate(date)}
                >
                  <Text
                    style={[
                      styles.dateTabText,
                      selectedDate === date && styles.dateTabTextActive,
                    ]}
                  >
                    {isToday(date) ? 'Oggi' : formatShortDate(date)}
                  </Text>
                </TouchableOpacity>
              ))}
            </ScrollView>
          </View>

          {/* Showtimes grouped by cinema */}
          {groupedShowtimes.length > 0 ? (
            <View style={styles.section}>
              <Text style={styles.sectionTitle}>Orari — {isToday(selectedDate) ? 'Oggi' : formatShortDate(selectedDate)}</Text>
              {groupedShowtimes.map((group) => (
                <View
                  key={group.slug}
                  style={[
                    styles.showCard,
                    { borderLeftColor: cinemaColor(group.slug) },
                  ]}
                >
                  <View style={styles.showHeader}>
                    {/* Stesso badge della lista Localita' e del filtro: logo se
                        esiste, altrimenti iniziali nel colore della sala. */}
                    <CinemaBadge
                      slug={group.slug}
                      name={group.name}
                      size={28}
                    />
                    <Text style={styles.cinemaName}>{group.name}</Text>
                  </View>
                  {/* Forma della sala: solo se diversa dal titolo canonico in
                      testa al dettaglio, così non si ripete lo stesso titolo. */}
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
                    >
                      <Text style={styles.linkText}>Vai al sito →</Text>
                    </TouchableOpacity>
                  )}
                  {/* Evento per il primo orario di questa sala nella data scelta */}
                  <TouchableOpacity
                    testID={`calendar-add-${group.slug}`}
                    style={styles.calendarButton}
                    onPress={() => handleAddToCalendar(group)}
                    accessibilityRole="button"
                    accessibilityLabel={`Aggiungi al calendario ${group.name}`}
                    activeOpacity={0.7}
                  >
                    <Ionicons name="calendar-outline" size={16} color={Colors.primary} />
                    <Text style={styles.calendarButtonText}>Aggiungi al calendario</Text>
                  </TouchableOpacity>
                </View>
              ))}
            </View>
          ) : (
            <View style={styles.section}>
              <Text style={styles.emptyText}>
                {hasScope(scope)
                  ? `Nessuna sala a ${scope.city || scope.region} per questo film, in questa data.`
                  : `Nessun orario disponibile per ${isToday(selectedDate) ? 'oggi' : formatShortDate(selectedDate)}`}
              </Text>
            </View>
          )}

          {calendarFeedback && (
            <Text style={styles.feedback} testID="calendar-feedback">
              {calendarFeedback}
            </Text>
          )}
        </View>
      </ScrollView>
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
  },
  errorText: {
    color: Colors.lightGray,
    fontSize: 16,
  },
  errorBackButton: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.surface,
    paddingHorizontal: 20,
    paddingVertical: 10,
    borderRadius: 8,
    marginTop: 16,
    gap: 8,
  },
  errorBackText: {
    color: Colors.white,
    fontSize: 15,
    fontWeight: '600',
  },
  backdrop: {
    width: '100%',
    height: HEADER_HEIGHT,
    position: 'absolute',
  },
  backdropPlaceholder: {
    backgroundColor: Colors.card,
  },
  backButton: {
    position: 'absolute',
    top: Platform.OS === 'web' ? 16 : 50,
    left: 16,
    backgroundColor: 'rgba(0,0,0,0.5)',
    borderRadius: 20,
    padding: 8,
  },
  content: {
    padding: 16,
    marginTop: -20,
  },
  header: {
    flexDirection: 'row',
    gap: 14,
    marginBottom: 16,
  },
  poster: {
    width: 100,
    height: 150,
    borderRadius: 8,
    borderWidth: 1,
    borderColor: Colors.card,
  },
  headerInfo: {
    flex: 1,
    justifyContent: 'flex-end',
    paddingBottom: 4,
  },
  title: {
    color: Colors.white,
    fontSize: 20,
    fontWeight: 'bold',
    lineHeight: 24,
    marginBottom: 4,
  },
  metaRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    marginBottom: 4,
    flexWrap: 'wrap',
  },
  metaText: {
    color: Colors.lightGray,
    fontSize: 13,
  },
  metaDot: {
    color: Colors.gray,
    fontSize: 13,
  },
  genres: {
    color: Colors.lightGray,
    fontSize: 12,
    marginBottom: 4,
  },
  year: {
    color: Colors.gray,
    fontSize: 12,
  },
  section: {
    marginBottom: 24,
  },
  sectionTitle: {
    color: Colors.white,
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 10,
  },
  scopeRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    marginTop: -4,
    marginBottom: 10,
  },
  scopeText: {
    color: Colors.primary,
    fontSize: 13,
    fontWeight: '600',
  },
  overview: {
    color: Colors.lightGray,
    fontSize: 14,
    lineHeight: SYNOPSIS_LINE_HEIGHT,
  },
  synopsisMeasureBox: {
    // Il relative ancora il testo assoluto al proprio contenitore anche sul web,
    // dove il genitore senza position non è un containing block.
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
    color: Colors.primary,
    fontSize: 13,
    fontWeight: '600',
    marginTop: 6,
  },
  dateScroll: {
    marginBottom: 8,
  },
  dateTab: {
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 20,
    backgroundColor: Colors.surface,
    marginRight: 8,
  },
  dateTabActive: {
    backgroundColor: Colors.primary,
  },
  dateTabToday: {
    borderWidth: 1,
    borderColor: Colors.primary,
  },
  dateTabText: {
    color: Colors.lightGray,
    fontSize: 13,
  },
  dateTabTextActive: {
    color: Colors.white,
    fontWeight: 'bold',
  },
  showCard: {
    backgroundColor: Colors.surface,
    borderRadius: 10,
    borderLeftWidth: 3,
    padding: 14,
    marginBottom: 10,
  },
  showHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    marginBottom: 12,
  },
  cinemaName: {
    color: Colors.white,
    fontSize: 15,
    fontWeight: 'bold',
  },
  // Sottotitolo del gruppo cinema: la forma pubblicata dalla sala.
  cinemaDisplayTitle: {
    color: Colors.lightGray,
    fontSize: 13,
    fontStyle: 'italic',
    marginTop: -6,
    marginBottom: 10,
  },
  timesRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
    marginBottom: 8,
  },
  timeChip: {
    backgroundColor: Colors.card,
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: 6,
    minWidth: 80,
  },
  timeText: {
    color: Colors.white,
    fontSize: 15,
    fontWeight: '600',
    marginBottom: 2,
  },
  timeDetails: {
    flexDirection: 'row',
    gap: 6,
  },
  timeDetailText: {
    color: Colors.gray,
    fontSize: 11,
  },
  linkText: {
    color: Colors.primary,
    fontSize: 13,
    fontWeight: '600',
    marginTop: 6,
  },
  emptyText: {
    color: Colors.gray,
    fontSize: 14,
    textAlign: 'center',
    marginTop: 8,
  },
  trailerButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: Colors.surface,
    borderWidth: 1,
    borderColor: '#FF0000',
    borderRadius: 10,
    paddingVertical: 14,
    gap: 8,
  },
  trailerButtonText: {
    color: Colors.white,
    fontSize: 16,
    fontWeight: 'bold',
  },
  shareButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: Colors.surface,
    borderWidth: 1,
    borderColor: Colors.card,
    borderRadius: 10,
    paddingVertical: 12,
    gap: 8,
  },
  shareButtonText: {
    color: Colors.white,
    fontSize: 15,
    fontWeight: '600',
  },
  calendarButton: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    marginTop: 8,
    minHeight: 36,
  },
  calendarButtonText: {
    color: Colors.primary,
    fontSize: 13,
    fontWeight: '600',
  },
  feedback: {
    color: Colors.lightGray,
    fontSize: 13,
    marginTop: 8,
    textAlign: 'center',
  },
});

// Carosello "hero" in cima alla Home: per ogni film in evidenza mostra
// locandina nitida, titolo, metadati e azioni. Scorrimento manuale con
// indicatore a pallini.
//
// Direzione visiva (docs/app/design.md §Home): niente poster sfocato a tutto
// campo, che pesa e ritarda l'LCP. Il fondo è `surface`, il poster è nitido e
// l'azione primaria è invertita (bianco pieno, testo scuro).
import React, { useRef, useState } from 'react';
import {
  View,
  Text,
  Image,
  TouchableOpacity,
  FlatList,
  StyleSheet,
  Dimensions,
  Linking,
} from 'react-native';
import Ionicons from '@react-native-vector-icons/ionicons';
import Colors from '../constants/colors';
import { RADIUS, SPACE, TYPE, LEADING, TOUCH } from '../constants/theme';

// Misure fissate dal design: poster 112×168, hero al massimo 420 px e 320 px
// sul telefono (così a 390×844 resta visibile almeno una riga di griglia).
export const POSTER_WIDTH = 112;
export const POSTER_HEIGHT = 168;
export const HERO_MAX_HEIGHT = 420;
export const HERO_PHONE_HEIGHT = 320;
const PHONE_MAX_WIDTH = 600;

const { width: windowWidth, height: windowHeight } = Dimensions.get('window');

// Funzione pura per poter verificare i due tetti senza montare il carosello.
export function heroHeight(width, height) {
  if (width < PHONE_MAX_WIDTH) return HERO_PHONE_HEIGHT;
  return Math.min(height * 0.38, HERO_MAX_HEIGHT);
}

const HERO_HEIGHT = heroHeight(windowWidth, windowHeight);

export default function SwipeableHero({ movies, onPress }) {
  const flatListRef = useRef(null);
  const [activeIndex, setActiveIndex] = useState(0);
  // Larghezza reale del contenitore, misurata con onLayout: sul web
  // l'app vive in una colonna centrata più stretta della finestra.
  const [slideWidth, setSlideWidth] = useState(windowWidth);

  const visibleMovies = movies.slice(0, 6);

  // Carosello a scorrimento MANUALE (swipe): niente auto-scroll, che scattava
  // e "girava da solo" mentre l'utente guardava.
  const onScroll = (e) => {
    if (!slideWidth) return;
    // Aggiornamento continuo dell'indice: i pallini seguono lo swipe in tempo
    // reale (onMomentumScrollEnd non è affidabile, specie sul web).
    const index = Math.round(e.nativeEvent.contentOffset.x / slideWidth);
    // Ignora valori fuori range: sul web un evento di scroll iniziale puo' dare
    // un offset spurio che, con una clamp, "incollava" il pallino sull'ultimo.
    if (index < 0 || index >= visibleMovies.length) return;
    setActiveIndex((cur) => (cur !== index ? index : cur));
  };

  const renderItem = ({ item }) => {
    const posterUrl = item.poster_url || null;
    const genres = item.genres?.split(',').map((g) => g.trim()).join(' · ') || '';

    return (
      <TouchableOpacity
        testID={`hero-slide-${item.id}`}
        activeOpacity={0.9}
        onPress={() => onPress(item)}
        // Il contenitore è una superficie di tocco per chi vede; per lo screen
        // reader l'azione esplicita è il bottone «Orari», così i due bottoni
        // interni restano raggiungibili. `role=none` evita che il contenitore
        // diventi un terzo bottone con un nome che non copre il testo visibile.
        accessible={false}
        accessibilityRole="none"
        focusable={false}
        style={[styles.slide, { width: slideWidth }]}
      >
        <View style={[styles.hero, { width: slideWidth }]}>
          <View style={styles.content}>
            {/* Locandina NITIDA e di dimensione fissa: nessun fondale sfocato
                a tutto campo, che duplicherebbe il peso dell'immagine. */}
            {posterUrl ? (
              <Image
                testID="hero-poster"
                source={{ uri: posterUrl }}
                style={styles.posterCard}
                resizeMode="cover"
              />
            ) : (
              <View style={[styles.posterCard, styles.posterPlaceholder]}>
                <Text style={styles.posterPlaceholderText} numberOfLines={4}>{item.title}</Text>
              </View>
            )}

            <View style={styles.info}>
              <View style={styles.badges}>
                <View style={styles.nowPlayingBadge}>
                  <Text style={styles.nowPlayingText}>AL CINEMA ORA</Text>
                </View>
              </View>
              <Text style={styles.title} numberOfLines={2}>{item.title}</Text>
              {genres ? <Text style={styles.genres} numberOfLines={1}>{genres}</Text> : null}
              {item.cinemaNames?.length > 0 && (
                <Text style={styles.cinemaInfo} numberOfLines={1}>
                  {item.cinemaNames.join(' · ')}
                </Text>
              )}
              <View style={styles.buttons}>
                <TouchableOpacity
                  style={styles.playButton}
                  onPress={() => onPress(item)}
                  accessibilityRole="button"
                  accessibilityLabel={`Orari di ${item.title}`}
                  activeOpacity={0.7}
                >
                  <Ionicons name="time-outline" size={16} color={Colors.dark} accessible={false} />
                  <Text style={styles.playText}>Orari</Text>
                </TouchableOpacity>
                <TouchableOpacity
                  style={styles.trailerButton}
                  onPress={() => {
                    const q = encodeURIComponent(`${item.title} trailer`);
                    Linking.openURL(`https://www.youtube.com/results?search_query=${q}`);
                  }}
                  accessibilityRole="button"
                  accessibilityLabel={`Trailer di ${item.title}`}
                  activeOpacity={0.7}
                >
                  <Ionicons name="logo-youtube" size={16} color={Colors.white} accessible={false} />
                  <Text style={styles.trailerText}>Trailer</Text>
                </TouchableOpacity>
              </View>
            </View>
          </View>
        </View>
      </TouchableOpacity>
    );
  };

  if (!visibleMovies || visibleMovies.length === 0) return null;

  return (
    <View
      style={styles.container}
      onLayout={(e) => setSlideWidth(e.nativeEvent.layout.width)}
    >
      <FlatList
        ref={flatListRef}
        data={visibleMovies}
        keyExtractor={(item) => String(item.id)}
        renderItem={renderItem}
        horizontal
        pagingEnabled
        showsHorizontalScrollIndicator={false}
        snapToInterval={slideWidth}
        snapToAlignment="center"
        decelerationRate="fast"
        onScroll={onScroll}
        scrollEventThrottle={16}
        extraData={slideWidth}
      />
      {visibleMovies.length > 1 && (
        <View style={styles.dots}>
          {visibleMovies.map((_, idx) => (
            <View
              key={idx}
              style={[styles.dot, idx === activeIndex && styles.dotActive]}
            />
          ))}
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    position: 'relative',
  },
  slide: {
    height: HERO_HEIGHT,
  },
  hero: {
    height: HERO_HEIGHT,
    backgroundColor: Colors.surface,
    justifyContent: 'center',
  },
  content: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: SPACE.md,
    paddingHorizontal: SPACE.lg,
    paddingBottom: SPACE.xl,
  },
  posterCard: {
    width: POSTER_WIDTH,
    height: POSTER_HEIGHT,
    borderRadius: RADIUS.poster,
    backgroundColor: Colors.card,
  },
  posterPlaceholder: {
    justifyContent: 'center',
    alignItems: 'center',
    padding: SPACE.sm,
  },
  posterPlaceholderText: {
    color: Colors.lightGray,
    fontSize: TYPE.caption,
    lineHeight: LEADING.caption,
    textAlign: 'center',
  },
  info: {
    flex: 1,
    justifyContent: 'center',
  },
  badges: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: SPACE.sm,
    gap: SPACE.sm,
    flexWrap: 'wrap',
  },
  nowPlayingBadge: {
    backgroundColor: Colors.primary,
    paddingHorizontal: SPACE.sm,
    paddingVertical: SPACE.xxs,
    borderRadius: RADIUS.chip,
  },
  nowPlayingText: {
    color: Colors.white,
    fontSize: TYPE.micro,
    fontWeight: '700',
  },
  title: {
    color: Colors.white,
    fontSize: TYPE.display,
    lineHeight: LEADING.display,
    fontWeight: '800',
    marginBottom: SPACE.xs,
  },
  genres: {
    color: Colors.lightGray,
    fontSize: TYPE.label,
    lineHeight: LEADING.label,
    fontWeight: '600',
    marginBottom: SPACE.xxs,
  },
  cinemaInfo: {
    color: Colors.gray,
    fontSize: TYPE.caption,
    lineHeight: LEADING.caption,
    marginBottom: SPACE.sm,
  },
  buttons: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: SPACE.sm,
    flexWrap: 'wrap',
  },
  playButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: TOUCH.mobile,
    backgroundColor: Colors.white,
    paddingHorizontal: SPACE.lg,
    borderRadius: RADIUS.button,
    gap: SPACE.xs,
  },
  playText: {
    color: Colors.dark,
    fontWeight: '700',
    fontSize: TYPE.label,
  },
  trailerButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: TOUCH.mobile,
    paddingHorizontal: SPACE.lg,
    borderRadius: RADIUS.button,
    gap: SPACE.xs,
    borderWidth: 1,
    borderColor: Colors.border,
  },
  trailerText: {
    color: Colors.white,
    fontWeight: '600',
    fontSize: TYPE.label,
  },
  dots: {
    flexDirection: 'row',
    justifyContent: 'center',
    position: 'absolute',
    bottom: SPACE.sm,
    left: 0,
    right: 0,
    gap: SPACE.sm,
  },
  dot: {
    width: SPACE.sm,
    height: SPACE.sm,
    borderRadius: SPACE.xs,
    backgroundColor: Colors.border,
  },
  dotActive: {
    backgroundColor: Colors.white,
    width: SPACE.xl,
  },
});

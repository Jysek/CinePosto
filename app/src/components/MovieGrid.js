import React, { useState } from 'react';
import { View, Text, TouchableOpacity, StyleSheet } from 'react-native';
import PosterImage from './PosterImage';
import Colors from '../constants/colors';
import { RADIUS, SPACE, TYPE, LEADING } from '../constants/theme';
import { gridColumns } from '../utils/grid';

// Un solo gutter tra le card, come da direzione visiva; il margine orizzontale
// della pagina resta di 16 px.
const H_PADDING = SPACE.lg;
const GAP = SPACE.md;

// Griglia di locandine adattiva: misura il proprio contenitore con
// onLayout (sul web l'app vive in una colonna centrata più stretta
// della finestra). Ogni film appare una sola volta.
export default function MovieGrid({ movies, onMoviePress }) {
  const [gridWidth, setGridWidth] = useState(0);
  const columns = gridColumns(gridWidth);
  const cardWidth = (gridWidth - H_PADDING * 2 - GAP * (columns - 1)) / columns;
  const posterHeight = cardWidth * 1.5;

  if (!movies || movies.length === 0) return null;

  return (
    <View
      testID="movie-grid"
      style={styles.grid}
      onLayout={(e) => setGridWidth(e.nativeEvent.layout.width)}
    >
      {gridWidth > 0 && movies.map((movie) => {
        // Con il filtro cinema la card mostra la forma pubblicata dalla sala;
        // senza filtro (`displayTitle` assente o null) resta il titolo canonico.
        const displayedTitle = movie.displayTitle || movie.title;
        return (
          <TouchableOpacity
            key={movie.id}
            testID={`movie-card-${movie.id}`}
            style={{ width: cardWidth }}
            onPress={() => onMoviePress(movie)}
            activeOpacity={0.75}
            accessibilityRole="button"
            accessibilityLabel={displayedTitle}
          >
            {movie.poster_url ? (
              <PosterImage
                uri={movie.poster_url}
                style={[styles.poster, { width: cardWidth, height: posterHeight }]}
              />
            ) : (
              <View style={[styles.posterPlaceholder, { width: cardWidth, height: posterHeight }]}>
                <Text style={styles.placeholderText} numberOfLines={3}>{displayedTitle}</Text>
              </View>
            )}
            <Text style={styles.title} numberOfLines={2}>{displayedTitle}</Text>
          </TouchableOpacity>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    paddingHorizontal: H_PADDING,
    gap: GAP,
  },
  poster: {
    borderRadius: RADIUS.poster,
  },
  posterPlaceholder: {
    backgroundColor: Colors.card,
    borderRadius: RADIUS.poster,
    justifyContent: 'center',
    alignItems: 'center',
    padding: SPACE.sm,
  },
  placeholderText: {
    color: Colors.lightGray,
    fontSize: TYPE.label,
    lineHeight: LEADING.label,
    textAlign: 'center',
  },
  title: {
    color: Colors.white,
    fontSize: TYPE.label,
    lineHeight: LEADING.label,
    fontWeight: '600',
    marginTop: SPACE.sm,
    marginBottom: SPACE.md,
  },
});

// Scheletro di caricamento: mostra la forma del contenuto che sta arrivando,
// non uno spinner a schermo intero. Tre varianti per le tre superfici.
import React from 'react';
import { View, StyleSheet, Platform } from 'react-native';
import Colors from '../constants/colors';
import { RADIUS, SPACE } from '../constants/theme';

function Block({ width, height, radius = RADIUS.poster, style }) {
  return (
    <View
      style={[
        styles.block,
        { width, height, borderRadius: radius },
        style,
      ]}
    />
  );
}

export default function Skeleton({ variant = 'grid', count = 6, testID = 'skeleton' }) {
  if (variant === 'detail') {
    return (
      <View
        style={styles.detail}
        testID={testID}
        accessibilityRole="progressbar"
        accessibilityLabel="Caricamento in corso"
        accessibilityState={{ busy: true }}
      >
        <Block width="100%" height={220} radius={0} />
        <View style={styles.detailBody}>
          <Block width={100} height={150} />
          <View style={styles.detailLines}>
            <Block width="80%" height={26} radius={6} />
            <Block width="55%" height={14} radius={4} />
            <Block width="40%" height={14} radius={4} />
          </View>
        </View>
        <Block width="100%" height={44} radius={RADIUS.button} />
        <Block width="100%" height={96} radius={RADIUS.card} />
      </View>
    );
  }

  if (variant === 'list') {
    return (
      <View
        style={styles.list}
        testID={testID}
        accessibilityRole="progressbar"
        accessibilityLabel="Caricamento in corso"
        accessibilityState={{ busy: true }}
      >
        {Array.from({ length: count }).map((_, index) => (
          <View key={index} style={styles.listRow}>
            <Block width={40} height={40} radius={20} />
            <View style={styles.listLines}>
              <Block width="70%" height={14} radius={4} />
              <Block width="45%" height={12} radius={4} />
            </View>
          </View>
        ))}
      </View>
    );
  }

  return (
    <View
      style={styles.grid}
      testID={testID}
      accessibilityRole="progressbar"
      accessibilityLabel="Caricamento in corso"
      accessibilityState={{ busy: true }}
    >
      {Array.from({ length: count }).map((_, index) => (
        <View key={index} style={styles.gridCard}>
          <Block width="100%" height={150} />
          <Block width="80%" height={12} radius={4} style={styles.gridTitle} />
        </View>
      ))}
    </View>
  );
}

const isWeb = Platform.OS === 'web';

const styles = StyleSheet.create({
  block: {
    backgroundColor: Colors.skeleton,
  },
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    paddingHorizontal: SPACE.lg,
    gap: SPACE.sm,
  },
  gridCard: {
    width: isWeb ? '31%' : '47%',
    minWidth: 120,
    flexGrow: 1,
  },
  gridTitle: {
    marginTop: SPACE.sm,
  },
  detail: {
    padding: SPACE.lg,
    gap: SPACE.lg,
  },
  detailBody: {
    flexDirection: 'row',
    gap: SPACE.lg,
  },
  detailLines: {
    flex: 1,
    justifyContent: 'flex-end',
    gap: SPACE.sm,
  },
  list: {
    padding: SPACE.lg,
    gap: SPACE.lg,
  },
  listRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: SPACE.md,
  },
  listLines: {
    flex: 1,
    gap: SPACE.sm,
  },
});

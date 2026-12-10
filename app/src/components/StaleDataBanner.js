// Avviso non bloccante: la programmazione mostrata non è aggiornata.
// Stile allineato alla palette scura dell'app: nessun bordo colorato a
// sinistra, solo un gradino di tono e un'azione invertita.
import React from 'react';
import { View, Text, TouchableOpacity, StyleSheet } from 'react-native';
import Ionicons from '@react-native-vector-icons/ionicons';
import Colors from '../constants/colors';
import { RADIUS, SPACE, TYPE } from '../constants/theme';
import { formatDateTime } from '../utils/dates';

export default function StaleDataBanner({ latestScrapedAt, onRetry }) {
  return (
    <View style={styles.banner} accessibilityRole="alert">
      <Ionicons name="warning-outline" size={22} color={Colors.primaryText} style={styles.icon} accessible={false} />
      <View style={styles.textBlock}>
        <Text style={styles.title}>Programmazione non aggiornata</Text>
        <Text style={styles.detail}>
          {latestScrapedAt
            ? `Ultimo aggiornamento: ${formatDateTime(latestScrapedAt)}`
            : 'Nessun dato disponibile.'}
        </Text>
      </View>
      {onRetry && (
        <TouchableOpacity
          style={styles.retryButton}
          onPress={onRetry}
          activeOpacity={0.7}
          accessibilityRole="button"
          accessibilityLabel="Riprova a caricare la programmazione"
        >
          <Ionicons name="refresh" size={16} color={Colors.dark} accessible={false} />
          <Text style={styles.retryText}>Riprova</Text>
        </TouchableOpacity>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  banner: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.card,
    borderRadius: RADIUS.card,
    marginHorizontal: SPACE.lg,
    marginBottom: SPACE.md,
    paddingHorizontal: SPACE.md,
    paddingVertical: SPACE.md,
    gap: SPACE.sm,
  },
  icon: {
    marginTop: 2,
  },
  textBlock: {
    flex: 1,
  },
  title: {
    color: Colors.white,
    fontSize: TYPE.label,
    fontWeight: '700',
  },
  detail: {
    color: Colors.lightGray,
    fontSize: TYPE.caption,
    marginTop: 2,
  },
  retryButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: Colors.white,
    minHeight: 44,
    paddingHorizontal: SPACE.md,
    borderRadius: RADIUS.button,
    gap: 6,
  },
  retryText: {
    color: Colors.dark,
    fontSize: TYPE.label,
    fontWeight: '700',
  },
});

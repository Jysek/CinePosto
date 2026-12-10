// Avviso offline non bloccante: i dati già presenti restano leggibili e
// marcati come possibilmente vecchi. Il ruolo alert lo annuncia subito.
import React from 'react';
import { View, Text, TouchableOpacity, StyleSheet } from 'react-native';
import Ionicons from '@react-native-vector-icons/ionicons';
import Colors from '../constants/colors';
import { RADIUS, SPACE, TYPE } from '../constants/theme';

export default function OfflineNotice({
  message = 'Sei offline. I dati mostrati potrebbero non essere aggiornati.',
  onRetry,
  testID = 'offline-notice',
}) {
  return (
    <View style={styles.container} testID={testID} accessibilityRole="alert">
      <Ionicons name="cloud-offline-outline" size={18} color={Colors.primaryText} accessible={false} />
      <Text style={styles.message}>{message}</Text>
      {onRetry ? (
        <TouchableOpacity
          style={styles.retry}
          onPress={onRetry}
          accessibilityRole="button"
          accessibilityLabel="Riprova la connessione"
          activeOpacity={0.7}
        >
          <Text style={styles.retryText}>Riprova</Text>
        </TouchableOpacity>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.card,
    borderRadius: RADIUS.card,
    paddingHorizontal: SPACE.md,
    paddingVertical: SPACE.sm,
    marginHorizontal: SPACE.lg,
    marginBottom: SPACE.md,
    gap: SPACE.sm,
  },
  message: {
    flex: 1,
    color: Colors.lightGray,
    fontSize: TYPE.label,
    lineHeight: 18,
  },
  retry: {
    minHeight: 44,
    minWidth: 44,
    justifyContent: 'center',
    alignItems: 'center',
    paddingHorizontal: SPACE.md,
  },
  retryText: {
    color: Colors.primaryText,
    fontSize: TYPE.label,
    fontWeight: '700',
  },
});

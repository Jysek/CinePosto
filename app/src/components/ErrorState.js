// Stato di errore condiviso: titolo, messaggio leggibile, «Riprova» e una via
// d'uscita secondaria. Non mostra mai stack trace o dettagli interni.
import React from 'react';
import { View, Text, TouchableOpacity, StyleSheet } from 'react-native';
import Ionicons from '@react-native-vector-icons/ionicons';
import Colors from '../constants/colors';
import { RADIUS, SPACE, TYPE } from '../constants/theme';

export default function ErrorState({
  title = 'Errore di connessione',
  message = 'Controlla la connessione e riprova.',
  retryLabel = 'Riprova',
  onRetry,
  secondaryLabel,
  onSecondary,
  testID = 'error-state',
}) {
  return (
    <View style={styles.container} testID={testID} accessibilityRole="alert">
      <Ionicons name="cloud-offline-outline" size={44} color={Colors.primaryText} accessible={false} />
      <Text style={styles.title}>{title}</Text>
      <Text style={styles.message}>{message}</Text>
      {onRetry ? (
        <TouchableOpacity
          style={styles.retry}
          onPress={onRetry}
          accessibilityRole="button"
          accessibilityLabel={retryLabel}
          activeOpacity={0.7}
        >
          <Ionicons name="refresh" size={18} color={Colors.dark} accessible={false} />
          <Text style={styles.retryText}>{retryLabel}</Text>
        </TouchableOpacity>
      ) : null}
      {secondaryLabel && onSecondary ? (
        <TouchableOpacity
          style={styles.secondary}
          onPress={onSecondary}
          accessibilityRole="button"
          accessibilityLabel={secondaryLabel}
          activeOpacity={0.7}
        >
          <Text style={styles.secondaryText}>{secondaryLabel}</Text>
        </TouchableOpacity>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    alignItems: 'center',
    paddingHorizontal: SPACE.xl,
    paddingVertical: SPACE.xxl,
    gap: SPACE.md,
  },
  title: {
    color: Colors.white,
    fontSize: TYPE.heading,
    fontWeight: '700',
    textAlign: 'center',
  },
  message: {
    color: Colors.lightGray,
    fontSize: TYPE.body,
    lineHeight: 22,
    textAlign: 'center',
    maxWidth: 420,
  },
  retry: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: 44,
    minWidth: 44,
    backgroundColor: Colors.white,
    borderRadius: RADIUS.button,
    paddingHorizontal: SPACE.xl,
    marginTop: SPACE.sm,
    gap: SPACE.sm,
  },
  retryText: {
    color: Colors.dark,
    fontSize: TYPE.body,
    fontWeight: '700',
  },
  secondary: {
    minHeight: 44,
    justifyContent: 'center',
    paddingHorizontal: SPACE.lg,
  },
  secondaryText: {
    color: Colors.primaryText,
    fontSize: TYPE.label,
    fontWeight: '600',
    textAlign: 'center',
  },
});

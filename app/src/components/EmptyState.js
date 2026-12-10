// Stato vuoto condiviso: icona, titolo, spiegazione e, se esiste, l'azione
// che porta fuori dal vuoto. Mai una schermata bianca o un elenco muto.
import React from 'react';
import { View, Text, TouchableOpacity, StyleSheet } from 'react-native';
import Ionicons from '@react-native-vector-icons/ionicons';
import Colors from '../constants/colors';
import { RADIUS, SPACE, TYPE } from '../constants/theme';

export default function EmptyState({
  icon = 'file-tray-outline',
  title,
  message,
  actionLabel,
  onAction,
  testID = 'empty-state',
}) {
  return (
    <View style={styles.container} testID={testID}>
      <Ionicons name={icon} size={40} color={Colors.gray} accessible={false} />
      <Text style={styles.title}>{title}</Text>
      {message ? <Text style={styles.message}>{message}</Text> : null}
      {actionLabel && onAction ? (
        <TouchableOpacity
          style={styles.action}
          onPress={onAction}
          accessibilityRole="button"
          accessibilityLabel={actionLabel}
          activeOpacity={0.7}
        >
          <Text style={styles.actionText}>{actionLabel}</Text>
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
  action: {
    minHeight: 44,
    minWidth: 44,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: Colors.white,
    borderRadius: RADIUS.button,
    paddingHorizontal: SPACE.xl,
    marginTop: SPACE.sm,
  },
  actionText: {
    color: Colors.dark,
    fontSize: TYPE.body,
    fontWeight: '700',
  },
});

// Barra orizzontale di selezione data: oggi + i 6 giorni successivi.
// La data selezionata è bianca piena con testo scuro; «Oggi» porta un punto
// rosso, non un riempimento rosso (design.md §Home).
import React from 'react';
import { View, Text, FlatList, TouchableOpacity, StyleSheet } from 'react-native';
import Colors from '../constants/colors';
import { RADIUS, SPACE, TYPE, LEADING, TOUCH } from '../constants/theme';
import { getNext7Days, formatShortDate, isToday } from '../utils/dates';

const LONG_DATE_OPTIONS = { weekday: 'long', day: 'numeric', month: 'long' };

// Etichetta accessibile estesa: lo screen reader non deve leggere solo «Gio 4»
// ma la data completa, e per oggi anche la parola «Oggi».
function accessibleDateLabel(dateStr) {
  const longDate = new Date(`${dateStr}T12:00:00`).toLocaleDateString('it-IT', LONG_DATE_OPTIONS);
  // L'etichetta accessibile contiene il testo visibile ("Oggi" o "Sab 12"):
  // altrimenti WCAG 2.5.3 (label in name) non è soddisfatto.
  return isToday(dateStr) ? `Oggi, ${longDate}` : `${formatShortDate(dateStr)}, ${longDate}`;
}

export default function DateBar({ selectedDate, onDateSelect }) {
  const dates = getNext7Days();

  return (
    <View style={styles.container}>
      <FlatList
        data={dates}
        keyExtractor={(item) => item}
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.list}
        renderItem={({ item }) => {
          const isActive = item === selectedDate;
          const today = isToday(item);
          return (
            <TouchableOpacity
              testID={`date-chip-${item}`}
              style={[styles.pill, isActive && styles.pillActive]}
              onPress={() => onDateSelect(item)}
              activeOpacity={0.7}
              accessibilityRole="button"
              accessibilityLabel={accessibleDateLabel(item)}
              accessibilityState={{ selected: isActive }}
            >
              <View style={styles.pillContent}>
                {today ? <View testID="date-chip-today-dot" style={styles.todayDot} accessible={false} /> : null}
                <Text style={[styles.pillText, isActive && styles.pillTextActive]}>
                  {today ? 'Oggi' : formatShortDate(item)}
                </Text>
              </View>
            </TouchableOpacity>
          );
        }}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    marginTop: SPACE.md,
    marginBottom: SPACE.xs,
  },
  list: {
    paddingHorizontal: SPACE.lg,
    gap: SPACE.sm,
  },
  pill: {
    alignItems: 'center',
    justifyContent: 'center',
    minHeight: TOUCH.mobile,
    backgroundColor: Colors.card,
    paddingHorizontal: SPACE.lg,
    borderRadius: RADIUS.chip,
  },
  pillActive: {
    backgroundColor: Colors.white,
  },
  pillContent: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: SPACE.xs,
  },
  todayDot: {
    width: SPACE.sm,
    height: SPACE.sm,
    borderRadius: SPACE.xs,
    backgroundColor: Colors.primary,
  },
  pillText: {
    color: Colors.lightGray,
    fontSize: TYPE.label,
    lineHeight: LEADING.label,
    fontWeight: '600',
  },
  pillTextActive: {
    color: Colors.dark,
  },
});

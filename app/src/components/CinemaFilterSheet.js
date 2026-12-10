// Bottom sheet del filtro per cinema. Sostituisce il vecchio modal con un
// pannello alto l'85% dello schermo, campo di ricerca in cima, riga fissa
// "Tutti i cinema" e lista scorrevole delle sale in ordine alfabetico.
//
// Il componente non conosce l'API: riceve l'array dei cinema e il Set delle
// sale con spettacoli nella data scelta, e restituisce la scelta via onSelect.
import React, { useMemo, useState } from 'react';
import {
  Modal,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  TouchableOpacity,
  View,
} from 'react-native';
import Ionicons from '@react-native-vector-icons/ionicons';
import CinemaBadge from './CinemaBadge';
import Colors from '../constants/colors';
import { matchesQuery } from '../utils/search';

// Su web il pannello non deve allargarsi a tutta la finestra: si ferma a una
// larghezza da colonna e resta centrato.
const WEB_MAX_WIDTH = 560;
const BADGE_SIZE = 36;
const ROW_MIN_HEIGHT = 48;
const CLOSE_TOUCH_SIZE = 44;

function sortByName(cinemas) {
  // Copia prima di ordinare: l'array ricevuto non va mai mutato.
  return [...cinemas].sort((a, b) => a.name.localeCompare(b.name, 'it'));
}

export default function CinemaFilterSheet({
  visible,
  cinemas = [],
  selectedSlug = null,
  cinemasWithShowings,
  onSelect,
  onClose,
}) {
  const [query, setQuery] = useState('');

  const sortedCinemas = useMemo(() => sortByName(cinemas), [cinemas]);

  // Ricerca su nome + citta', senza accenti: "terni" trova la citta' Terni,
  // "melies" trova "Melies" accentato. Una query vuota non filtra nulla.
  const filteredCinemas = useMemo(
    () =>
      sortedCinemas.filter(
        (cinema) =>
          matchesQuery(cinema.name, query) || matchesQuery(cinema.city, query)
      ),
    [sortedCinemas, query]
  );

  const isMuted = (slug) =>
    !cinemasWithShowings || !cinemasWithShowings.has(slug);

  return (
    <Modal
      visible={visible}
      transparent
      animationType="slide"
      onRequestClose={onClose}
    >
      <View style={styles.overlay}>
        <View style={styles.panel}>
          <View style={styles.header}>
            <Text style={styles.title} accessibilityRole="header">Filtra per cinema</Text>
            <TouchableOpacity
              style={styles.closeButton}
              onPress={onClose}
              accessibilityRole="button"
              accessibilityLabel="Chiudi"
            >
              <Ionicons name="close" size={24} color={Colors.white} />
            </TouchableOpacity>
          </View>

          <TextInput
            testID="cinema-filter-search"
            style={styles.search}
            placeholder="Cerca per nome o città"
            placeholderTextColor={Colors.gray}
            value={query}
            onChangeText={setQuery}
            autoCorrect={false}
            autoCapitalize="none"
            accessibilityLabel="Cerca per nome o città"
          />

          {/* Riga fissa fuori dallo scroll: "Tutti i cinema" resta sempre
              raggiungibile, anche dopo aver scorso fino all'ultima sala. */}
          <TouchableOpacity
            testID="cinema-filter-row"
            style={[styles.row, selectedSlug === null && styles.rowActive]}
            onPress={() => onSelect(null)}
            accessibilityRole="button"
            accessibilityState={{ selected: selectedSlug === null }}
          >
            <View style={styles.labelGroup}>
              <Text
                style={[
                  styles.rowName,
                  selectedSlug === null && styles.rowNameActive,
                ]}
              >
                Tutti i cinema
              </Text>
            </View>
            {selectedSlug === null && (
              <Ionicons name="checkmark" size={20} color={Colors.primaryText} />
            )}
          </TouchableOpacity>

          <ScrollView
            style={styles.list}
            contentContainerStyle={styles.listContent}
          >
            {filteredCinemas.map((cinema) => {
              const isSelected = selectedSlug === cinema.slug;
              return (
                <TouchableOpacity
                  key={cinema.slug}
                  testID="cinema-filter-row"
                  style={[styles.row, isSelected && styles.rowActive]}
                  onPress={() => onSelect(cinema.slug)}
                  accessibilityRole="button"
                  accessibilityState={{ selected: isSelected }}
                >
                  <CinemaBadge
                    slug={cinema.slug}
                    name={cinema.name}
                    size={BADGE_SIZE}
                    accessibilityLabel={cinema.name}
                  />
                  <View style={styles.labelGroup}>
                    <View style={styles.nameLine}>
                      <Text
                        style={[
                          styles.rowName,
                          isSelected && styles.rowNameActive,
                        ]}
                      >
                        {cinema.name}
                      </Text>
                      {/* Sala senza spettacoli nella data scelta: resta
                          selezionabile, ma lo dice invece di sembrare rotta. */}
                      {isMuted(cinema.slug) && (
                        <Text style={styles.empty}>(nessun orario)</Text>
                      )}
                    </View>
                    <Text style={styles.rowCity}>{cinema.city}</Text>
                  </View>
                  {isSelected && (
                    <Ionicons
                      name="checkmark"
                      size={20}
                      color={Colors.primaryText}
                    />
                  )}
                </TouchableOpacity>
              );
            })}
          </ScrollView>
        </View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  overlay: {
    flex: 1,
    backgroundColor: 'rgba(0,0,0,0.7)',
    justifyContent: 'flex-end',
  },
  panel: {
    backgroundColor: Colors.surface,
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    height: '85%',
    width: '100%',
    overflow: 'hidden',
    ...(Platform.OS === 'web'
      ? { maxWidth: WEB_MAX_WIDTH, alignSelf: 'center' }
      : null),
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    minHeight: ROW_MIN_HEIGHT,
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderBottomWidth: 1,
    borderBottomColor: Colors.border,
  },
  title: {
    color: Colors.white,
    fontSize: 18,
    fontWeight: 'bold',
  },
  closeButton: {
    minWidth: CLOSE_TOUCH_SIZE,
    minHeight: CLOSE_TOUCH_SIZE,
    alignItems: 'center',
    justifyContent: 'center',
  },
  search: {
    margin: 16,
    paddingHorizontal: 12,
    paddingVertical: 10,
    borderRadius: 10,
    backgroundColor: Colors.card,
    color: Colors.white,
    fontSize: 15,
    minHeight: 44,
  },
  list: {
    flex: 1,
  },
  listContent: {
    paddingBottom: 24,
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    minHeight: ROW_MIN_HEIGHT,
    paddingVertical: 12,
    paddingHorizontal: 16,
    gap: 12,
    borderBottomWidth: 1,
    borderBottomColor: Colors.border,
  },
  rowActive: {
    backgroundColor: Colors.card,
  },
  labelGroup: {
    flex: 1,
  },
  nameLine: {
    flexDirection: 'row',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: 8,
  },
  rowName: {
    color: Colors.white,
    fontSize: 16,
  },
  rowNameActive: {
    color: Colors.primaryText,
    fontWeight: '600',
  },
  rowCity: {
    color: Colors.gray,
    fontSize: 13,
    marginTop: 2,
  },
  empty: {
    color: Colors.gray,
    fontSize: 13,
  },
});


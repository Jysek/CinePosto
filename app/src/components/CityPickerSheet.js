// Bottom sheet di scelta della città, sul modello di CinemaFilterSheet.
// Le città arrivano dal catalogo cinema di CityContext, raggruppate per
// regione: dentro ogni gruppo una riga "Tutta la regione" e poi le città.
// In cima la riga "Usa la mia posizione", che delega il calcolo al contesto
// (le coordinate non escono mai dal dispositivo).
import React, { useMemo, useState } from 'react';
import {
  ActivityIndicator,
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
import Colors from '../constants/colors';
import { matchesQuery } from '../utils/search';

const WEB_MAX_WIDTH = 560;
const ROW_MIN_HEIGHT = 48;
const CLOSE_TOUCH_SIZE = 44;
const CHEVRON_SIZE = 18;

// Messaggi dell'esito "posizione": un permesso negato non è un errore da
// mostrare come guasto, è un'informazione con la via d'uscita.
const LOCATE_DENIED = 'Posizione non disponibile: scegli la città dall\u2019elenco.';
const LOCATE_FAILED = 'Non riesco a leggere la posizione: scegli la città dall\u2019elenco.';

// Raggruppa le città per regione mantenendo l'ordine di listCities (regione,
// poi città). La ricerca filtra città e regione: "umbria" tiene il gruppo.
function groupByRegion(cities, query) {
  const groups = new Map();
  cities
    .filter(
      (entry) =>
        matchesQuery(entry.city, query) || matchesQuery(entry.region || '', query)
    )
    .forEach((entry) => {
      const region = entry.region || 'Altre regioni';
      if (!groups.has(region)) groups.set(region, []);
      groups.get(region).push(entry);
    });
  return [...groups.entries()].map(([region, rows]) => ({ region, cities: rows }));
}

export default function CityPickerSheet({
  visible,
  cities = [],
  selected = { city: null, region: null },
  locating = false,
  catalogStatus = 'ready',
  onSelect,
  onLocate,
  onRetry,
  onClose,
}) {
  const [query, setQuery] = useState('');
  const [locateMessage, setLocateMessage] = useState(null);

  const groups = useMemo(() => groupByRegion(cities, query), [cities, query]);

  const handleLocate = async () => {
    if (!onLocate) return;
    setLocateMessage(null);
    const result = await onLocate();
    if (result?.ok) {
      onClose?.();
      return;
    }
    setLocateMessage(result?.reason === 'denied' ? LOCATE_DENIED : LOCATE_FAILED);
  };

  const renderGroup = ({ region, cities: rows }) => {
    const regionSelected = !selected.city && selected.region === region;
    return (
      <View key={region}>
        <Text style={styles.regionTitle}>{region}</Text>
        <TouchableOpacity
          testID="city-picker-region-row"
          style={[styles.row, regionSelected && styles.rowActive]}
          onPress={() => {
            onSelect?.({ city: null, region });
            onClose?.();
          }}
          accessibilityRole="button"
          accessibilityLabel={`Tutta la regione ${region}`}
          accessibilityState={{ selected: regionSelected }}
        >
          <Ionicons name="map-outline" size={CHEVRON_SIZE} color={Colors.primaryText} />
          <Text style={[styles.rowName, regionSelected && styles.rowNameActive]}>
            Tutta la regione
          </Text>
          {regionSelected && (
            <Ionicons name="checkmark" size={20} color={Colors.primaryText} />
          )}
        </TouchableOpacity>
        {rows.map((entry) => {
          const isSelected = selected.city === entry.city;
          return (
            <TouchableOpacity
              key={`${entry.region || ''}-${entry.city}`}
              testID="city-picker-row"
              style={[styles.row, isSelected && styles.rowActive]}
              onPress={() => {
                onSelect?.({ city: entry.city, region: entry.region || region });
                onClose?.();
              }}
              accessibilityRole="button"
              accessibilityLabel={entry.city}
              accessibilityState={{ selected: isSelected }}
            >
              <View style={styles.labelGroup}>
                <Text style={[styles.rowName, isSelected && styles.rowNameActive]}>
                  {entry.city}
                </Text>
                <Text style={styles.rowCount}>
                  {entry.count === 1 ? '1 cinema' : `${entry.count} cinema`}
                </Text>
              </View>
              {isSelected && (
                <Ionicons name="checkmark" size={20} color={Colors.primaryText} />
              )}
            </TouchableOpacity>
          );
        })}
      </View>
    );
  };

  return (
    <Modal visible={visible} transparent animationType="slide" onRequestClose={onClose}>
      <View style={styles.overlay}>
        <View style={styles.panel}>
          <View style={styles.header}>
            <Text style={styles.title}>Scegli la città</Text>
            <TouchableOpacity
              style={styles.closeButton}
              onPress={onClose}
              accessibilityRole="button"
              accessibilityLabel="Chiudi"
            >
              <Ionicons name="close" size={24} color={Colors.white} />
            </TouchableOpacity>
          </View>

          <TouchableOpacity
            testID="city-picker-locate"
            style={styles.row}
            onPress={handleLocate}
            disabled={locating}
            accessibilityRole="button"
            accessibilityLabel="Usa la mia posizione"
            accessibilityState={{ disabled: locating }}
          >
            {locating ? (
              <ActivityIndicator size="small" color={Colors.primaryText} />
            ) : (
              <Ionicons name="locate" size={20} color={Colors.primaryText} />
            )}
            <Text style={[styles.rowName, styles.locateText]}>Usa la mia posizione</Text>
          </TouchableOpacity>
          {locateMessage && <Text style={styles.message}>{locateMessage}</Text>}

          <TextInput
            testID="city-picker-search"
            style={styles.search}
            placeholder="Cerca una città o una regione"
            placeholderTextColor={Colors.gray}
            value={query}
            onChangeText={setQuery}
            autoCorrect={false}
            autoCapitalize="none"
            accessibilityLabel="Cerca una città o una regione"
          />

          <ScrollView style={styles.list} contentContainerStyle={styles.listContent}>
            {catalogStatus === 'loading' && (
              <ActivityIndicator size="small" color={Colors.primaryText} style={styles.spinner} />
            )}
            {catalogStatus === 'error' && (
              <View style={styles.errorBox}>
                <Text style={styles.message}>Elenco delle città non disponibile.</Text>
                <TouchableOpacity
                  testID="city-picker-retry"
                  style={styles.retryButton}
                  onPress={onRetry}
                  accessibilityRole="button"
                >
                  <Ionicons name="refresh" size={16} color={Colors.dark} />
                  <Text style={styles.retryText}>Riprova</Text>
                </TouchableOpacity>
              </View>
            )}
            {catalogStatus === 'ready' && groups.length === 0 && (
              <Text style={styles.message}>Nessuna città trovata.</Text>
            )}
            {catalogStatus === 'ready' && groups.map(renderGroup)}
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
    fontSize: 20,
    fontWeight: '700',
  },
  closeButton: {
    minWidth: CLOSE_TOUCH_SIZE,
    minHeight: CLOSE_TOUCH_SIZE,
    alignItems: 'center',
    justifyContent: 'center',
  },
  search: {
    marginHorizontal: 16,
    marginBottom: 8,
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
  regionTitle: {
    color: Colors.lightGray,
    fontSize: 13,
    fontWeight: '600',
    marginTop: 16,
    marginBottom: 4,
    marginHorizontal: 16,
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
  rowName: {
    color: Colors.white,
    fontSize: 16,
    flex: 1,
  },
  rowNameActive: {
    color: Colors.primaryText,
    fontWeight: '600',
  },
  locateText: {
    color: Colors.primaryText,
  },
  rowCount: {
    color: Colors.gray,
    fontSize: 12,
    marginTop: 2,
  },
  message: {
    color: Colors.lightGray,
    fontSize: 13,
    marginHorizontal: 16,
    marginVertical: 8,
  },
  spinner: {
    marginTop: 24,
  },
  errorBox: {
    marginTop: 8,
  },
  retryButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    alignSelf: 'flex-start',
    backgroundColor: Colors.white,
    paddingHorizontal: 16,
    minHeight: 44,
    borderRadius: 10,
    marginHorizontal: 16,
    gap: 6,
  },
  retryText: {
    color: Colors.dark,
    fontSize: 14,
    fontWeight: '700',
  },
});



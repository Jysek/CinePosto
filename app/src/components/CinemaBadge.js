import React from 'react';
import { Image, StyleSheet, Text, View } from 'react-native';
import Colors from '../constants/colors';
import { CINEMA_LOGOS, cinemaColor, cinemaInitials } from '../constants/cinemas';

// Badge riusabile di un cinema: mostra il logo quando esiste, altrimenti un
// cerchio con le iniziali nel colore della sala. Centralizzarlo qui evita che
// dettaglio, filtro e lista Localita' divergano nel tempo.
//
// La proporzione del font e' un rapporto sul diametro, non un pixel fisso: cosi
// il badge resta leggibile sia a 28 px nel dettaglio sia a 40 px nella lista.

const FONT_SIZE_RATIO = 0.42;

export default function CinemaBadge({
  slug,
  name,
  size = 32,
  accessibilityLabel,
  style,
}) {
  const label = accessibilityLabel || name;
  const radius = size / 2;
  const logo = CINEMA_LOGOS[slug];

  if (logo) {
    return (
      <Image
        source={logo}
        style={[
          { width: size, height: size, borderRadius: radius, borderWidth: 1, borderColor: Colors.border },
          style,
        ]}
        resizeMode="cover"
        accessibilityRole="image"
        accessibilityLabel={label}
      />
    );
  }

  return (
    <View
      style={[
        styles.badge,
        {
          width: size,
          height: size,
          borderRadius: radius,
          backgroundColor: Colors.white,
          borderColor: cinemaColor(slug),
        },
        style,
      ]}
      accessibilityRole="image"
      accessibilityLabel={label}
    >
      <Text style={[styles.initials, { fontSize: size * FONT_SIZE_RATIO }]}>
        {cinemaInitials(name)}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: {
    alignItems: 'center',
    justifyContent: 'center',
    overflow: 'hidden',
    borderWidth: 2,
  },
  initials: {
    color: Colors.dark,
    fontWeight: '800',
  },
});

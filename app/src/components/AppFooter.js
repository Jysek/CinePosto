// Footer comune alle pagine web: rende privacy, termini e note legali
// raggiungibili da ogni pagina (home compresa) in due tap, senza menu nascosti.
// Esiste anche su mobile perché è parte dello scroll della home, così il
// percorso verso i testi legali resta identico su web e su dispositivo.
import { View, Text, TouchableOpacity, StyleSheet, Linking } from 'react-native';
import Colors from '../constants/colors';
import { EMAIL_CONTATTO } from '../constants/legal';

// Finché il contatto è un segnaposto mostriamo un testo semplice: un link
// `mailto:` verso un indirizzo inesistente sarebbe un link rotto.
const contattoValido =
  typeof EMAIL_CONTATTO === 'string' && EMAIL_CONTATTO.includes('@');

export default function AppFooter({ onOpenLegal, testID = 'app-footer' }) {
  return (
    <View style={styles.container} testID={testID}>
      <Text style={styles.brand}>CinePosto</Text>
      <Text style={styles.tagline}>Orari dei cinema, senza registrazione.</Text>

      {/* I tre link stanno su una riga finché c'è spazio (su telefono ci
          stanno perché sono corti); altrimenti vanno a capo, mai fuori schermo. */}
      <View style={styles.links}>
        <TouchableOpacity
          style={styles.link}
          accessibilityRole="link"
          activeOpacity={0.7}
          onPress={() => onOpenLegal?.('privacy')}
          testID="footer-link-privacy"
        >
          <Text style={styles.linkText}>Privacy</Text>
        </TouchableOpacity>

        <TouchableOpacity
          style={styles.link}
          accessibilityRole="link"
          activeOpacity={0.7}
          onPress={() => onOpenLegal?.('termini')}
          testID="footer-link-termini"
        >
          <Text style={styles.linkText}>Termini</Text>
        </TouchableOpacity>

        <TouchableOpacity
          style={styles.link}
          accessibilityRole="link"
          activeOpacity={0.7}
          onPress={() => onOpenLegal?.('note')}
          testID="footer-link-note"
        >
          <Text style={styles.linkText}>Note legali</Text>
        </TouchableOpacity>
      </View>

      <View style={styles.contact} testID="footer-contact">
        {contattoValido ? (
          <TouchableOpacity
            accessibilityRole="link"
            activeOpacity={0.7}
            style={styles.contactLink}
            onPress={() => Linking.openURL(`mailto:${EMAIL_CONTATTO}`)}
          >
            <Text style={styles.linkText}>{`Contatto: ${EMAIL_CONTATTO}`}</Text>
          </TouchableOpacity>
        ) : (
          <Text style={styles.contactText}>Contatto: da definire</Text>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    marginTop: 32,
    paddingVertical: 24,
    paddingHorizontal: 16,
    backgroundColor: Colors.surface,
    borderTopWidth: 1,
    borderTopColor: Colors.border,
    alignItems: 'center',
    gap: 6,
  },
  brand: {
    color: Colors.white,
    fontSize: 15,
    fontWeight: '800',
  },
  tagline: {
    color: Colors.lightGray,
    fontSize: 13,
    textAlign: 'center',
  },
  links: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'center',
    alignItems: 'center',
    gap: 16,
    marginTop: 6,
    width: '100%',
  },
  // Area di tocco minima di 44 px, centrata in verticale.
  link: {
    minHeight: 44,
    justifyContent: 'center',
  },
  linkText: {
    color: Colors.primaryText,
    fontSize: 14,
    fontWeight: '600',
  },
  contact: {
    minHeight: 44,
    justifyContent: 'center',
    marginTop: 4,
  },
  contactText: {
    color: Colors.lightGray,
    fontSize: 13,
  },
  contactLink: {
    minHeight: 44,
    justifyContent: 'center',
  },
});

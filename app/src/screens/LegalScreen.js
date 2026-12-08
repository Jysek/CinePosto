// Schermata legale: rende privacy policy, termini d'uso e note legali a partire
// dai dati strutturati di legal.js. Una sola schermata per le tre pagine, scelta
// dal parametro di rotta `section`. Funziona identica su web e su mobile.
import {
  View,
  Text,
  ScrollView,
  TouchableOpacity,
  StyleSheet,
  StatusBar,
  Linking,
} from 'react-native';
import Ionicons from '@react-native-vector-icons/ionicons';
import Colors from '../constants/colors';
import {
  PRIVACY_SECTIONS,
  TERMS_SECTIONS,
  LEGAL_NOTES_SECTIONS,
  PRIVACY_VERSION,
  TERMS_VERSION,
  LEGAL_LAST_UPDATED,
  TITOLARE,
  TITOLARE_CITTA,
  EMAIL_CONTATTO,
} from '../constants/legal';

// Chiave di ripiego quando la rotta chiede un documento che non esiste.
const DEFAULT_SECTION = 'privacy';

// I documenti legali indicizzati per chiave di rotta. `key` ripete la chiave
// dell'oggetto perché la schermata la usa per il testID di sezione.
export const LEGAL_DOCUMENTS = {
  privacy: {
    key: 'privacy',
    title: 'Privacy policy',
    version: PRIVACY_VERSION,
    sections: PRIVACY_SECTIONS,
  },
  termini: {
    key: 'termini',
    title: "Termini d'uso",
    version: TERMS_VERSION,
    sections: TERMS_SECTIONS,
  },
  note: {
    key: 'note',
    title: 'Note legali',
    // Le note legali seguono la stessa versione della privacy: condividono
    // titolare e contatto, quindi si aggiornano insieme.
    version: PRIVACY_VERSION,
    sections: LEGAL_NOTES_SECTIONS,
  },
};

// Mesi in italiano scritti a mano: toLocaleDateString dipende dalla locale
// dell'ambiente (web, Android, iOS) e produrrebbe output diversi.
const MESI = [
  'gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno',
  'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre',
];

const ISO_DATE_PATTERN = /^(\d{4})-(\d{2})-(\d{2})$/;
const GIORNI_MASSIMI = 31;

// Da 'YYYY-MM-DD' a data scritta in italiano: '2026-12-08' -> '8 dicembre 2026'.
// Se l'input non è una data ISO valida restituisce la stringa originale, così la
// schermata non mostra mai 'undefined'.
export function formatLegalDate(iso) {
  if (typeof iso !== 'string') {
    return iso;
  }
  const match = ISO_DATE_PATTERN.exec(iso);
  if (!match) {
    return iso;
  }
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  const mese = MESI[month - 1];
  if (!mese || day < 1 || day > GIORNI_MASSIMI) {
    return iso;
  }
  return `${day} ${mese} ${year}`;
}

// Un indirizzo è valido ai fini della schermata se contiene '@' e non è il
// segnaposto usato finché l'utente non comunica l'indirizzo vero.
export function isValidEmail(value) {
  return typeof value === 'string' && value.includes('@') && value !== 'da-definire';
}

export default function LegalScreen({ route, navigation }) {
  const richiesta = route?.params?.section;
  const sezione =
    typeof richiesta === 'string' && LEGAL_DOCUMENTS[richiesta]
      ? richiesta
      : DEFAULT_SECTION;
  const documento = LEGAL_DOCUMENTS[sezione];
  const contattoValido = isValidEmail(EMAIL_CONTATTO);

  return (
    <View style={styles.container}>
      <StatusBar barStyle="light-content" />
      <View style={styles.headerBar}>
        <View style={styles.headerInner}>
          <TouchableOpacity
            style={styles.backButton}
            onPress={() => navigation?.goBack?.()}
            accessibilityRole="button"
            accessibilityLabel="Torna indietro"
            activeOpacity={0.7}
          >
            <Ionicons name="arrow-back" size={22} color={Colors.white} />
          </TouchableOpacity>
          <View style={styles.headerText}>
            <Text style={styles.title} testID="legal-title">
              {documento.title}
            </Text>
            <Text style={styles.version} testID="legal-version">
              {`Versione ${documento.version} · in vigore dal ${formatLegalDate(LEGAL_LAST_UPDATED)}`}
            </Text>
          </View>
        </View>
      </View>

      <ScrollView contentContainerStyle={styles.scrollContent}>
        {documento.sections.map((section) => (
          <View
            key={section.id}
            style={styles.section}
            testID={`legal-section-${section.id}`}
          >
            <Text style={styles.sectionTitle} accessibilityRole="header">
              {section.title}
            </Text>
            {section.paragraphs.map((paragraph, index) => (
              <Text key={`${section.id}-${index}`} style={styles.paragraph}>
                {paragraph}
              </Text>
            ))}
          </View>
        ))}

        <View style={styles.contactBlock} testID="legal-contact">
          <Text style={styles.contactLabel}>Contatto</Text>
          {contattoValido ? (
            <TouchableOpacity
              accessibilityRole="link"
              activeOpacity={0.7}
              onPress={() => Linking.openURL(`mailto:${EMAIL_CONTATTO}`)}
            >
              <Text style={styles.contactLink}>{EMAIL_CONTATTO}</Text>
            </TouchableOpacity>
          ) : (
            <Text style={styles.contactValue}>{EMAIL_CONTATTO}</Text>
          )}
          {!contattoValido && (
            <Text style={styles.contactNote}>
              L'indirizzo di contatto sarà pubblicato qui appena disponibile.
            </Text>
          )}
        </View>

        <Text style={styles.titolare} testID="legal-titolare">
          {`Titolare del trattamento: ${TITOLARE} (${TITOLARE_CITTA})`}
        </Text>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  headerBar: {
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: Colors.card,
    backgroundColor: Colors.surface,
  },
  headerInner: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingVertical: 16,
    width: '100%',
    maxWidth: 720,
    alignSelf: 'center',
  },
  backButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: Colors.card,
    marginRight: 12,
  },
  headerText: {
    flex: 1,
  },
  title: {
    color: Colors.white,
    fontSize: 22,
    fontWeight: 'bold',
  },
  version: {
    color: Colors.lightGray,
    fontSize: 13,
    marginTop: 4,
  },
  scrollContent: {
    paddingHorizontal: 20,
    paddingTop: 20,
    paddingBottom: 40,
    width: '100%',
    maxWidth: 720,
    alignSelf: 'center',
  },
  section: {
    marginBottom: 24,
  },
  sectionTitle: {
    color: Colors.white,
    fontSize: 18,
    fontWeight: 'bold',
    marginBottom: 8,
  },
  paragraph: {
    color: Colors.lightGray,
    fontSize: 15,
    lineHeight: 23,
    marginBottom: 10,
  },
  contactBlock: {
    marginTop: 8,
    padding: 16,
    borderRadius: 12,
    backgroundColor: Colors.surface,
    borderWidth: StyleSheet.hairlineWidth,
    borderColor: Colors.card,
  },
  contactLabel: {
    color: Colors.white,
    fontSize: 16,
    fontWeight: 'bold',
    marginBottom: 6,
  },
  contactValue: {
    color: Colors.lightGray,
    fontSize: 15,
  },
  contactLink: {
    color: Colors.primary,
    fontSize: 15,
    fontWeight: '600',
  },
  contactNote: {
    color: Colors.gray,
    fontSize: 13,
    lineHeight: 19,
    marginTop: 6,
  },
  titolare: {
    color: Colors.lightGray,
    fontSize: 14,
    marginTop: 20,
  },
});

// Presentazione dei cinema: colori e loghi non sono dati di dominio (nome,
// indirizzo e coordinate arrivano dall'API via `getCinemas()`), ma scelte
// grafiche, quindi vivono qui.
//
// Nota sui loghi: ogni sala mappata ha il marchio del proprio sito ufficiale,
// così i marker della mappa e i badge di elenco, filtro e dettaglio sono
// riconoscibili a colpo d'occhio. Le immagini sono i loghi pubblicati dalle
// sale. Due sale non hanno un marchio ufficiale e restano a iniziali (Cinema
// Mario Monicelli, Cinema Don Bosco); ad Astra San Giustino il marchio è solo
// bianco e non si legge su tela bianca, quindi anche lì arrivano le iniziali.
// `16noni.png` si chiama così perché è il marchio "Sedici Noni". `cinemaInitials`
// resta come ripiego per un cinema nuovo, non ancora mappato: nessun marker
// senza immagine (vedi `mapHtml.js`).

const SPACE_LOGO = require('../../assets/the-space.jpg');
const UCI_LOGO = require('../../assets/uci.png');
const POST_LOGO = require('../../assets/post.jpg');
// Loghi dei siti ufficiali delle sale (scaricati il 2026-09-21).
const ZENITH_LOGO = require('../../assets/zenith.png');
const CASTELLO_LOGO = require('../../assets/castello.png');
const CONCORDIA_LOGO = require('../../assets/concordia.png');
const METROPOLIS_LOGO = require('../../assets/metropolis.png');

// Loghi dei siti ufficiali delle nuove sale (scaricati il 2026-12-05).
const ESPERIA_LOGO = require('../../assets/loghi/esperia.png');
const NIDO_DELL_AQUILA_LOGO = require('../../assets/loghi/nido-dell-aquila.png');
const CINEGATTI_LOGO = require('../../assets/loghi/cinegatti.png');
const CLARICI_LOGO = require('../../assets/loghi/clarici.png');
const ASTRA_GUBBIO_LOGO = require('../../assets/loghi/astra-gubbio.png');
const CAPORALI_LOGO = require('../../assets/loghi/caporali.png');
const SALA_FRAU_LOGO = require('../../assets/loghi/sala-frau.png');
const SALA_PEGASUS_LOGO = require('../../assets/loghi/sala-pegasus.png');
const POLITEAMA_LUCIOLI_LOGO = require('../../assets/loghi/politeama-lucioli.png');
const CINETUSCIA_LOGO = require('../../assets/loghi/cinetuscia.png');
const MONTONEIN_LOGO = require('../../assets/loghi/montonein.png');
const SEDICI_NONI_LOGO = require('../../assets/loghi/16noni.png');

// Mappa slug -> presentazione. `color` distingue i cinema (non è il colore del
// marchio); `logo` è l'immagine mostrata su mappa ed elenco del dettaglio.
const CINEMA_PRESENTATION = {
  'the-space-corciano': { color: '#1E90FF', logo: SPACE_LOGO },
  // Stesso marchio di Corciano: il logo non va scaricato di nuovo.
  'the-space-terni': { color: '#1E90FF', logo: SPACE_LOGO },
  'uci-perugia': { color: '#FFA500', logo: UCI_LOGO },
  postmodernissimo: { color: '#E50914', logo: POST_LOGO },
  'cinema-zenith': { color: '#FFA500', logo: ZENITH_LOGO },
  'nuovo-cinema-castello': { color: '#1E90FF', logo: CASTELLO_LOGO },
  'cinema-teatro-concordia': { color: '#FFA500', logo: CONCORDIA_LOGO },
  'cinema-metropolis': { color: '#E50914', logo: METROPOLIS_LOGO },
  // Il colore non è mappato: arriva dall'hash deterministico di `cinemaColor`.
  'cinema-esperia': { logo: ESPERIA_LOGO },
  'cinema-nido-dell-aquila': { logo: NIDO_DELL_AQUILA_LOGO },
  // Stesso marchio del circuito Cinegatti per le tre sale.
  'cinema-melies': { logo: CINEGATTI_LOGO },
  'sant-angelo-cinematografo': { logo: CINEGATTI_LOGO },
  'nuovo-cinema-carpine': { logo: CINEGATTI_LOGO },
  // Stesso marchio del circuito Clarici per le due sale.
  'multisala-politeama-clarici': { logo: CLARICI_LOGO },
  'multisala-supercinema-clarici': { logo: CLARICI_LOGO },
  'cinema-astra-gubbio': { logo: ASTRA_GUBBIO_LOGO },
  'cinema-caporali': { logo: CAPORALI_LOGO },
  'cinema-sala-frau': { logo: SALA_FRAU_LOGO },
  'cinema-sala-pegasus': { logo: SALA_PEGASUS_LOGO },
  'politeama-lucioli': { logo: POLITEAMA_LUCIOLI_LOGO },
  'multisala-corso': { logo: CINETUSCIA_LOGO },
  'cinema-ed-lewis': { logo: MONTONEIN_LOGO },
  'cinema-ridotto-assisi': { logo: SEDICI_NONI_LOGO },
};

// Palette dei 3 colori storici, riusata per generare un colore stabile
// dagli slug non mappati: un cinema nuovo resta distinguibile senza config.
const FALLBACK_COLORS = ['#1E90FF', '#FFA500', '#E50914'];

// Hash semplice e deterministico: lo stesso slug ottiene sempre lo stesso
// colore, in ogni schermata e a ogni avvio.
function hashSlug(slug) {
  let hash = 0;
  for (let i = 0; i < slug.length; i += 1) {
    hash = (hash * 31 + slug.charCodeAt(i)) % 100000;
  }
  return hash;
}

// Colore di presentazione: quello mappato, o uno deterministico dalla palette.
export function cinemaColor(slug) {
  if (!slug) return FALLBACK_COLORS[0];
  const mapped = CINEMA_PRESENTATION[slug]?.color;
  return mapped || FALLBACK_COLORS[hashSlug(slug) % FALLBACK_COLORS.length];
}

// Iniziali (max 2 lettere) usate al posto del logo quando questo manca.
export function cinemaInitials(name) {
  const words = (name || '').trim().split(/\s+/).filter(Boolean);
  if (words.length === 0) return '?';
  if (words.length === 1) return words[0].slice(0, 2).toUpperCase();
  return (words[0][0] + words[1][0]).toUpperCase();
}

// Solo i cinema con un marchio disponibile (per tutti quelli mappati).
export const CINEMA_LOGOS = Object.fromEntries(
  Object.entries(CINEMA_PRESENTATION)
    .filter(([, presentation]) => presentation.logo)
    .map(([slug, presentation]) => [slug, presentation.logo])
);

// Funzionale, non di presentazione: la URL di Google Maps di un cinema è logica,
// non scelta grafica. Riesportata solo per comodità (mapHtml.js beve da constants
// come per colori e loghi): la fonte di verità resta utils/mapsUrl.js.
export { cinemaMapsUrl } from '../utils/mapsUrl';

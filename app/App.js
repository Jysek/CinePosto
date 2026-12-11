// Root dell'app: splash iniziale + navigazione. Bottom-tab (Films, Cerca,
// Località) con stack annidati per Films e Cerca, così il dettaglio film si
// apre mantenendo la barra di navigazione visibile.
import React, { lazy, Suspense, useEffect, useState } from 'react';
import { Platform, View } from 'react-native';
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import Ionicons from '@react-native-vector-icons/ionicons';
import SplashScreen from './src/components/SplashScreen';
import Skeleton from './src/components/Skeleton';
import FilmsTab from './src/screens/FilmsTab';
import { CityProvider } from './src/context/CityContext';
import { WEB_BASE } from './src/utils/share';
import { installFocusStyles } from './src/utils/focusStyles';
import { installInertGuard } from './src/utils/webA11y';
import Colors from './src/constants/colors';

// Il TTF completo di Ionicons pesa 390 KB (210 KB gzip) e l'app usa 27 glifi.
// Sul web registriamo subito il subset sotto lo stesso nome di famiglia: il
// caricatore dinamico del pacchetto icone lo trova già presente e non scarica
// il font completo, che sarebbe il singolo asset più pesante del primo load.
// Su nativo restano il font incorporato (iOS) e il caricamento del pacchetto.
// Questo è l'unico punto in cui il font viene registrato: le schermate
// importano Ionicons e trovano la famiglia già pronta.
export function loadIconFontForWeb(platform, loadFonts, source) {
  if (platform !== 'web') return undefined;
  return loadFonts({ Ionicons: source });
}

if (Platform.OS === 'web') {
  const { loadAsync: loadFonts } = require('expo-font');
  Promise.resolve(
    loadIconFontForWeb(Platform.OS, loadFonts, require('./assets/fonts/Ionicons-subset.ttf'))
  ).catch((error) => console.warn('Font icone non caricato:', error.message));
}

// Schermate non iniziali: caricate a chunk separato. La Home resta il primo
// paint; Cerca, Località, dettaglio e legale arrivano solo quando servono.
const SearchTab = lazy(() => import('./src/screens/SearchTab'));
const LocationTab = lazy(() => import('./src/screens/LocationTab'));
const MovieDetailScreen = lazy(() => import('./src/screens/MovieDetailScreen'));
const LegalScreen = lazy(() => import('./src/screens/LegalScreen'));

function ScreenFallback() {
  return (
    <View style={{ flex: 1, backgroundColor: Colors.background, paddingTop: 48 }}>
      <Skeleton variant="list" count={4} />
    </View>
  );
}

function lazyScreen(Component) {
  return function LazyScreen(props) {
    return (
      <Suspense fallback={<ScreenFallback />}>
        <Component {...props} />
      </Suspense>
    );
  };
}

const LazySearchTab = lazyScreen(SearchTab);
const LazyLocationTab = lazyScreen(LocationTab);
const LazyMovieDetailScreen = lazyScreen(MovieDetailScreen);
const LazyLegalScreen = lazyScreen(LegalScreen);

const Stack = createNativeStackNavigator();
const Tab = createBottomTabNavigator();

const stackScreenOptions = {
  headerShown: false,
  contentStyle: { backgroundColor: Colors.background },
  animation: 'slide_from_right',
};

// Deep linking (passo 9): /film/:id apre il dettaglio, /cinema/:slug la mappa
// sulla sala, /oggi/:data la home su quella data. Il dettaglio esiste in due
// stack: la rotta pubblica punta a quello della tab Films, la copia dentro
// Cerca resta raggiungibile via /cerca/film/:id.
//
// La Home ha due rotte per lo stesso componente: FilmsHome sulla radice (nessun
// parametro, nessun `/oggi/undefined` nell'URL) e FilmsDate sul deep link datato.
// La data resta opzionale nel senso di "rotta propria senza data", non un
// parametro inventato.
export const linking = {
  prefixes: [WEB_BASE, 'cineposto://'],
  config: {
    screens: {
      Films: {
        screens: {
          FilmsHome: '',
          FilmsDate: 'oggi/:date',
          MovieDetail: 'film/:id',
          Legal: 'legal/:section',
        },
      },
      Cerca: {
        screens: {
          SearchHome: 'cerca',
          MovieDetail: 'cerca/film/:id',
          Legal: 'cerca/legal/:section',
        },
      },
      'Località': {
        screens: {
          LocationHome: 'cinema/:slug',
          Legal: 'localita/legal/:section',
        },
      },
    },
  },
};

// Films e Cerca sono piccoli stack (lista → dettaglio) DENTRO le tab:
// così il dettaglio film si apre con la barra di navigazione sempre visibile.
function FilmsStack() {
  return (
    <Stack.Navigator screenOptions={stackScreenOptions}>
      <Stack.Screen name="FilmsHome" component={FilmsTab} />
      <Stack.Screen name="FilmsDate" component={FilmsTab} />
      <Stack.Screen name="MovieDetail" component={LazyMovieDetailScreen} />
      <Stack.Screen name="Legal" component={LazyLegalScreen} />
    </Stack.Navigator>
  );
}

function SearchStack() {
  return (
    <Stack.Navigator screenOptions={stackScreenOptions}>
      <Stack.Screen name="SearchHome" component={LazySearchTab} />
      <Stack.Screen name="MovieDetail" component={LazyMovieDetailScreen} />
      <Stack.Screen name="Legal" component={LazyLegalScreen} />
    </Stack.Navigator>
  );
}

// Anche Località ha uno stack: la rotta Legal è sorella della mappa, così il
// footer del pannello elenco apre i testi legali senza cambiare tab.
function LocationStack() {
  return (
    <Stack.Navigator screenOptions={stackScreenOptions}>
      <Stack.Screen name="LocationHome" component={LazyLocationTab} />
      <Stack.Screen name="Legal" component={LazyLegalScreen} />
    </Stack.Navigator>
  );
}

function HomeTabs() {
  return (
    <Tab.Navigator
      screenOptions={({ route }) => ({
        headerShown: false,
        tabBarStyle: {
          backgroundColor: Colors.surface,
          borderTopColor: Colors.card,
          borderTopWidth: 1,
          paddingBottom: 8,
          paddingTop: 6,
          height: 68,
        },
        tabBarLabelStyle: {
          fontSize: 12,
          fontWeight: '600',
        },
        tabBarActiveTintColor: Colors.white,
        tabBarInactiveTintColor: Colors.gray,
        tabBarIconStyle: {
          marginBottom: 2,
        },
        tabBarIcon: ({ focused, color, size }) => {
          let iconName;
          if (route.name === 'Films') {
            iconName = focused ? 'film' : 'film-outline';
          } else if (route.name === 'Cerca') {
            iconName = focused ? 'search' : 'search-outline';
          } else if (route.name === 'Località') {
            iconName = focused ? 'map' : 'map-outline';
          }
          return <Ionicons name={iconName} size={size} color={color} />;
        },
      })}
    >
      <Tab.Screen
        name="Films"
        component={FilmsStack}
        options={{ tabBarLabel: 'Films' }}
      />
      <Tab.Screen
        name="Cerca"
        component={SearchStack}
        options={{ tabBarLabel: 'Cerca' }}
      />
      <Tab.Screen
        name="Località"
        component={LocationStack}
        options={{ tabBarLabel: 'Località' }}
      />
    </Tab.Navigator>
  );
}

export default function App() {
  // Sul web lo splash è un lusso che si paga in LCP: la prima schermata è
  // subito quella vera. Su telefono resta l'animazione del logo.
  const [showSplash, setShowSplash] = useState(Platform.OS !== 'web');

  // Sul web il focus da tastiera non esiste di default in react-native-web:
  // il foglio di stile lo rende visibile su ogni controllo. Le schermate
  // inattive restano montate: `inert` impedisce di tabulare dentro quelle
  // nascoste.
  useEffect(() => {
    if (Platform.OS !== 'web') return undefined;
    // L'export di Expo scrive `lang="en"` se app.json non lo dichiara e il
    // backend può servire l'HTML da una build diversa: la lingua va affermata
    // qui, al mount, così screen reader e motori leggono sempre l'italiano.
    // app.json (web.lang) copre anche l'HTML statico, questo ramo copre il runtime.
    document.documentElement.lang = 'it';
    const removeFocusStyles = installFocusStyles();
    const stopInertGuard = installInertGuard();
    return () => {
      removeFocusStyles();
      stopInertGuard();
    };
  }, []);

  if (showSplash) {
    return <SplashScreen onAnimationEnd={() => setShowSplash(false)} />;
  }

  // Sul web il <title> arriva dal server (meta SEO iniettati a runtime): React
  // Navigation di default lo sostituisce con il nome della rotta («FilmsHome»).
  // L'override resta spento così browser e crawler leggono il titolo della pagina.
  return (
    <SafeAreaProvider>
      <CityProvider>
        <View style={{ flex: 1 }} {...(Platform.OS === 'web' ? { role: 'main' } : null)}>
          <NavigationContainer linking={linking} documentTitle={{ enabled: false }}>
            <HomeTabs />
          </NavigationContainer>
        </View>
      </CityProvider>
    </SafeAreaProvider>
  );
}

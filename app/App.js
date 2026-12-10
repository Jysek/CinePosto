// Root dell'app: splash iniziale + navigazione. Bottom-tab (Films, Cerca,
// Località) con stack annidati per Films e Cerca, così il dettaglio film si
// apre mantenendo la barra di navigazione visibile.
import React, { useEffect, useState } from 'react';
import { Platform, View } from 'react-native';
import { NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import Ionicons from '@react-native-vector-icons/ionicons';
import SplashScreen from './src/components/SplashScreen';
import FilmsTab from './src/screens/FilmsTab';
import SearchTab from './src/screens/SearchTab';
import LocationTab from './src/screens/LocationTab';
import MovieDetailScreen from './src/screens/MovieDetailScreen';
import LegalScreen from './src/screens/LegalScreen';
import { CityProvider } from './src/context/CityContext';
import { WEB_BASE } from './src/utils/share';
import { installFocusStyles } from './src/utils/focusStyles';
import { installInertGuard } from './src/utils/webA11y';
import Colors from './src/constants/colors';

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
const linking = {
  prefixes: [WEB_BASE, 'cineposto://'],
  config: {
    screens: {
      Films: {
        screens: {
          FilmsHome: 'oggi/:date',
          MovieDetail: 'film/:id',
          Legal: 'legal/:section',
        },
      },
      Cerca: {
        screens: {
          SearchHome: 'cerca',
          MovieDetail: 'cerca/film/:id',
        },
      },
      'Località': 'cinema/:slug',
    },
  },
};

// Films e Cerca sono piccoli stack (lista → dettaglio) DENTRO le tab:
// così il dettaglio film si apre con la barra di navigazione sempre visibile.
function FilmsStack() {
  return (
    <Stack.Navigator screenOptions={stackScreenOptions}>
      <Stack.Screen name="FilmsHome" component={FilmsTab} />
      <Stack.Screen name="MovieDetail" component={MovieDetailScreen} />
      <Stack.Screen name="Legal" component={LegalScreen} />
    </Stack.Navigator>
  );
}

function SearchStack() {
  return (
    <Stack.Navigator screenOptions={stackScreenOptions}>
      <Stack.Screen name="SearchHome" component={SearchTab} />
      <Stack.Screen name="MovieDetail" component={MovieDetailScreen} />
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
        component={LocationTab}
        options={{ tabBarLabel: 'Località' }}
      />
    </Tab.Navigator>
  );
}

export default function App() {
  const [showSplash, setShowSplash] = useState(true);

  // Sul web il focus da tastiera non esiste di default in react-native-web:
  // il foglio di stile lo rende visibile su ogni controllo. Le schermate
  // inattive restano montate: `inert` impedisce di tabulare dentro quelle
  // nascoste.
  useEffect(() => {
    if (Platform.OS !== 'web') return undefined;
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

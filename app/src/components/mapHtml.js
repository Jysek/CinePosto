import { cinemaInitials, cinemaMapsUrl } from '../constants/cinemas';
import Colors from '../constants/colors';

// Genera l'HTML della mappa (OpenFreeMap + MapLibre GL JS) con i cinema.
// Usato sia dalla WebView nativa che dall'iframe sul web: è una pagina isolata, quindi
// tutto ciò che serve (CSS e script) deve stare dentro questa stringa.
//
// Due modalità:
// - poche sale: marker DOM con logo o iniziali (belli da vedere e cliccabili);
// - molte sale: GeoJSON con clustering nativo di MapLibre, così non si creano
//   400 nodi DOM (rischio dichiarato nel brief). Il passaggio è automatico.
//
// Perché la versione è pinnata: il bundle arriva da CDN, e un aggiornamento maggiore
// non deve cambiare la mappa sotto i piedi. La 5 è l'ultima con bundle UMD caricabile
// da <script src> e con fallback WebGL1 (la 6 è ESM-only e pretende WebGL2); è anche
// la versione documentata dalla quick start di OpenFreeMap.
const MAPLIBRE_VERSION = '5.24.0';
const MAPLIBRE_CDN = `https://unpkg.com/maplibre-gl@${MAPLIBRE_VERSION}/dist`;

// Stile "dark": la mappa sta dentro un'app nera e non deve staccare.
// L'attribuzione obbligatoria (OpenFreeMap / OpenMapTiles / OpenStreetMap)
// arriva dal foglio di stile.
const STYLE_URL = 'https://tiles.openfreemap.org/styles/dark';

// Geometria e inquadratura: valori nominati, niente numeri sparsi nell'HTML.
// Il brief chiede target tattili di almeno 44 px su mobile: il marker ha 44 px
// di lato (piu' il bordo decorativo), quindi 44 px di diametro per cluster e
// punti del ramo GeoJSON (raggio 22).
const MARKER_SIZE_PX = 44;
const MARKER_INITIALS_PX = 13;
const MARKER_BORDER_PX = 3;
const POPUP_PADDING_PX = 10;
const POPUP_OFFSET_PX = 20;
const FIT_BOUNDS_PADDING_PX = 40;
// MapLibre usa [longitudine, latitudine] (l'opposto di Leaflet): centro sull'Umbria.
const UMBRIA_CENTER = [12.33, 43.105];
const UMBRIA_ZOOM = 10;

// Soglia di clustering: sotto restano i marker con logo, sopra si raggruppa.
const CLUSTER_THRESHOLD = 60;
const CLUSTER_RADIUS_PX = 50;
const CLUSTER_MAX_ZOOM = 14;
export const MAP_ZOOM_CITY = 11;
export const MAP_ZOOM_REGION = 8;
// MapLibre interpreta i valori come raggi: 22 px di raggio = 44 px di diametro,
// il minimo richiesto dal brief per i target tattili su mobile.
const CLUSTER_CIRCLE_MIN_PX = 22;
const CLUSTER_CIRCLE_MAX_PX = 30;
const POINT_RADIUS_PX = 22;

// Testi del fallback senza WebGL: stesso tono dello stato di errore di LocationTab.
const FALLBACK_ICON = '!';
const FALLBACK_TITLE = 'Mappa non disponibile';
const FALLBACK_HINT = "Questo dispositivo non supporta la grafica della mappa: usa l'elenco dei cinema qui sotto.";

export default function buildMapHtml(cinemas, options = {}) {
  const markers = cinemas.map((c) => ({
    slug: c.slug,
    name: c.name,
    address: c.address,
    color: c.color,
    logo: c.logoDataUri,
    initials: cinemaInitials(c.name),
    lat: c.coords.latitude,
    lon: c.coords.longitude,
    // URL di Google Maps, la stessa dell'elenco in schermata: unica fonte è
    // cinemaMapsUrl in utils/mapsUrl.js (bersaglio della fase-19 se cambia).
    mapsUrl: cinemaMapsUrl(c),
  }));

  // Inquadratura: se la schermata passa il centro della città/regione scelta
  // la mappa parte da lì; senza contesto resta l'Umbria intera.
  const hasCenter =
    options.center &&
    Number.isFinite(options.center.lat) &&
    Number.isFinite(options.center.lon);
  const center = hasCenter ? [options.center.lon, options.center.lat] : UMBRIA_CENTER;
  const zoom = Number.isFinite(options.zoom) ? options.zoom : UMBRIA_ZOOM;
  // Clustering automatico: mai centinaia di marker DOM.
  const clustered =
    typeof options.cluster === 'boolean'
      ? options.cluster
      : cinemas.length > CLUSTER_THRESHOLD;

  return `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <link rel="stylesheet" href="${MAPLIBRE_CDN}/maplibre-gl.css" />
  <script src="${MAPLIBRE_CDN}/maplibre-gl.js"></script>
  <style>
    html, body { margin: 0; padding: 0; height: 100%; }
    #map { width: 100%; height: 100vh; }

    /* Marker: cerchio bianco con bordo del colore del cinema, dentro il logo
       (o le iniziali scure). I marker sono elementi DOM sopra il canvas, quindi
       i data URI dei loghi si vedono senza passare per le texture WebGL. */
    .cinema-marker {
      width: ${MARKER_SIZE_PX}px;
      height: ${MARKER_SIZE_PX}px;
      border-radius: 50%;
      overflow: hidden;
      background: #ffffff;
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.5);
    }
    .cinema-marker img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .cinema-initials {
      width: 100%;
      height: 100%;
      display: flex;
      align-items: center;
      justify-content: center;
      font-family: sans-serif;
      font-weight: 700;
      font-size: ${MARKER_INITIALS_PX}px;
      color: #0B0B0D;
    }

    /* Fallback senza WebGL: stesso tema scuro dell'app (constants/colors.js). */
    .map-fallback {
      height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 8px;
      padding: 24px;
      text-align: center;
      background: ${Colors.background};
    }
    .map-fallback-icon {
      width: 44px;
      height: 44px;
      border-radius: 22px;
      display: flex;
      align-items: center;
      justify-content: center;
      background: ${Colors.card};
      color: ${Colors.primaryText};
      font: 700 22px sans-serif;
    }
    .map-fallback-title { color: ${Colors.white}; font: 700 16px sans-serif; }
    .map-fallback-hint { color: ${Colors.lightGray}; font: 400 14px sans-serif; }

    /* Popup scuro: il contenuto è un link a Google Maps. */
    .maplibregl-popup-content {
      background: ${Colors.surface};
      color: ${Colors.white};
      border-radius: 10px;
      padding: 0;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
    }
    .maplibregl-popup-content strong { color: ${Colors.white}; }
    .maplibregl-popup-content div { color: ${Colors.lightGray}; }
    .maplibregl-popup-tip { border-top-color: ${Colors.surface}; }

    /* Popup cliccabile: tutta l'area del contenuto è un link a Google Maps.
      I margini negativi compensano il padding dell'HTML di default di MapLibre
      (senza, i bordi del rettangolo bianco resterebbero zone "morte" da clic). */
    .cinema-popup { display: block; color: inherit; text-decoration: none; margin: -${POPUP_PADDING_PX}px; padding: ${POPUP_PADDING_PX}px; cursor: pointer; }
  </style>
</head>
<body>
  <div id="map"></div>
  <script>
    (function () {
      var cinemas = ${JSON.stringify(markers)};
      var CLUSTERED = ${clustered};
      var MARKER_BORDER = ${MARKER_BORDER_PX};
      var FIT_PADDING = ${FIT_BOUNDS_PADDING_PX};
      var CENTER = ${JSON.stringify(center)};
      var ZOOM = ${zoom};
      var CLUSTER_RADIUS = ${CLUSTER_RADIUS_PX};
      var CLUSTER_MAX_ZOOM = ${CLUSTER_MAX_ZOOM};
      var CLUSTER_MIN_PX = ${CLUSTER_CIRCLE_MIN_PX};
      var CLUSTER_MAX_PX = ${CLUSTER_CIRCLE_MAX_PX};
      var POINT_RADIUS = ${POINT_RADIUS_PX};
      var PRIMARY = ${JSON.stringify(Colors.primary)};
      var WHITE = '#ffffff';
      var FALLBACK_ICON = ${JSON.stringify(FALLBACK_ICON)};
      var FALLBACK_TITLE = ${JSON.stringify(FALLBACK_TITLE)};
      var FALLBACK_HINT = ${JSON.stringify(FALLBACK_HINT)};

      // Senza WebGL MapLibre non può disegnare: al posto della mappa si mostra un
      // avviso coerente col tema dell'app. L'elenco dei cinema resta sotto, in schermata.
      function showFallback() {
        var host = document.getElementById('map');
        while (host.firstChild) host.removeChild(host.firstChild);
        host.className = 'map-fallback';

        var icon = document.createElement('div');
        icon.className = 'map-fallback-icon';
        icon.textContent = FALLBACK_ICON;

        var title = document.createElement('div');
        title.className = 'map-fallback-title';
        title.textContent = FALLBACK_TITLE;

        var hint = document.createElement('div');
        hint.className = 'map-fallback-hint';
        hint.textContent = FALLBACK_HINT;

        host.appendChild(icon);
        host.appendChild(title);
        host.appendChild(hint);
      }

      // Logo del cinema se disponibile, altrimenti le iniziali nel colore del cinema,
      // dentro lo stesso cerchio con bordo (nessun pin rotto). Il testo arriva dall'API:
      // lo si scrive con textContent, mai interpretato come markup.
      function createMarkerElement(cinema) {
        var el = document.createElement('div');
        el.className = 'cinema-marker';
        el.style.border = MARKER_BORDER + 'px solid ' + cinema.color;
        el.setAttribute('role', 'img');
        el.setAttribute('aria-label', cinema.name);

        if (cinema.logo) {
          var img = document.createElement('img');
          img.src = cinema.logo;
          img.alt = '';
          el.appendChild(img);
        } else {
          var initials = document.createElement('div');
          initials.className = 'cinema-initials';
          initials.style.color = cinema.color;
          initials.textContent = cinema.initials;
          el.appendChild(initials);
        }
        return el;
      }

      function createPopupContent(cinema) {
        // Rettangolo bianco interamente cliccabile: il contenuto (nome + indirizzo)
        // è dentro un <a> che apre Google Maps. I lati restano DOM puro: i testi con
        // textContent (dati dell'API, mai markup), l'href con setAttribute.
        var link = document.createElement('a');
        link.className = 'cinema-popup';
        link.setAttribute('href', cinema.mapsUrl);
        link.setAttribute('aria-label', 'Apri ' + cinema.name + ' su Google Maps');
        link.setAttribute('target', '_blank');
        link.setAttribute('rel', 'noopener');

        var name = document.createElement('strong');
        name.textContent = cinema.name;
        var address = document.createElement('div');
        address.textContent = cinema.address;
        link.appendChild(name);
        link.appendChild(address);

        // Comportamento doppio: dentro la WebView nativa il bridge c'è e la pagina
        // devolve l'apertura al contenitore RN (Linking, che passa per l'app Maps);
        // dentro l'iframe web non c'è bridge e basta la nuova scheda dell'href
        // (equivalente a window.open: è il browser a seguire target="_blank").
        link.addEventListener('click', function (event) {
          if (window.ReactNativeWebView && window.ReactNativeWebView.postMessage) {
            event.preventDefault();
            window.ReactNativeWebView.postMessage(
              JSON.stringify({ type: 'openMaps', url: cinema.mapsUrl })
            );
          }
          // senza bridge non preventDefault: il browser segue l'href (target=_blank)
        });

        return link;
      }

      function newPopup(cinema) {
        return new maplibregl.Popup({ offset: ${POPUP_OFFSET_PX} }).setDOMContent(
          createPopupContent(cinema)
        );
      }

      // Indice per slug: il click sui punti clusterizzati torna al cinema con
      // logo, indirizzo e URL della mappa.
      var bySlug = {};
      cinemas.forEach(function (cinema) {
        bySlug[cinema.slug] = cinema;
      });

      var map;
      try {
        map = new maplibregl.Map({
          container: 'map',
          style: ${JSON.stringify(STYLE_URL)},
          center: CENTER,
          zoom: ZOOM,
          // Attribuzione sempre visibile e senza prefisso "MapLibre", come la versione
          // Leaflet nascondeva il link "Leaflet": il credito obbligatorio resta.
          attributionControl: { compact: false, customAttribution: '' },
          // La mappa resta 2D come prima: niente rotazione né inclinazione involontarie.
          dragRotate: false,
          pitchWithRotate: false,
          touchPitch: false
        });
      } catch (error) {
        // MapLibre lancia in modo sincrono se non riesce a creare il contesto WebGL.
        showFallback();
        return;
      }

      // Pinch per lo zoom, ma niente rotazione a due dita (Leaflet non ruotava).
      map.touchZoomRotate.disableRotation();

      // Gli errori dopo l'avvio (per esempio una tile non scaricata) non devono
      // sostituire la mappa: si registrano soltanto, per la diagnostica.
      map.on('error', function (event) {
        console.error('Errore mappa:', event && event.error ? event.error : event);
      });

      if (CLUSTERED) {
        // Molte sale: un solo GeoJSON con clustering nativo. I punti non
        // raggruppati restano tondini colorati, senza creare nodi DOM.
        map.on('load', function () {
          map.addSource('cinemas', {
            type: 'geojson',
            data: {
              type: 'FeatureCollection',
              features: cinemas.map(function (cinema) {
                return {
                  type: 'Feature',
                  properties: { slug: cinema.slug },
                  geometry: { type: 'Point', coordinates: [cinema.lon, cinema.lat] }
                };
              })
            },
            // Clustering nativo: i marker si fondono quando sono vicini.
            cluster: true,
            clusterMaxZoom: CLUSTER_MAX_ZOOM,
            clusterRadius: CLUSTER_RADIUS
          });

          map.addLayer({
            id: 'cinema-clusters',
            type: 'circle',
            source: 'cinemas',
            filter: ['has', 'point_count'],
            paint: {
              'circle-color': PRIMARY,
              'circle-radius': ['step', ['get', 'point_count'], CLUSTER_MIN_PX, 10, 24, 50, CLUSTER_MAX_PX],
              'circle-stroke-width': 2,
              'circle-stroke-color': WHITE
            }
          });

          map.addLayer({
            id: 'cinema-cluster-count',
            type: 'symbol',
            source: 'cinemas',
            filter: ['has', 'point_count'],
            layout: {
              'text-field': ['get', 'point_count_abbreviated'],
              'text-size': 12,
              // Font ospitato dallo stile OpenFreeMap dark: senza questa riga
              // MapLibre chiede il default Open Sans Regular e i glyph vanno in 404,
              // quindi il numero dentro i cluster non viene disegnato.
              'text-font': ['Noto Sans Regular']
            },
            paint: { 'text-color': WHITE }
          });

          map.addLayer({
            id: 'cinema-points',
            type: 'circle',
            source: 'cinemas',
            filter: ['!', ['has', 'point_count']],
            paint: {
              'circle-color': ['get', 'color'],
              'circle-radius': POINT_RADIUS,
              'circle-stroke-width': 2,
              'circle-stroke-color': WHITE
            }
          });

          map.on('click', 'cinema-points', function (event) {
            var feature = event.features && event.features[0];
            if (!feature) return;
            var cinema = bySlug[feature.properties.slug];
            if (!cinema) return;
            newPopup(cinema).setLngLat(feature.geometry.coordinates).addTo(map);
          });

          map.on('click', 'cinema-clusters', function (event) {
            var feature = event.features && event.features[0];
            if (!feature) return;
            map.getSource('cinemas').getClusterExpansionZoom(
              feature.properties.cluster_id,
              function (error, expansionZoom) {
                if (error) {
                  console.error('Zoom del gruppo non riuscito:', error);
                  return;
                }
                map.easeTo({
                  center: feature.geometry.coordinates,
                  zoom: expansionZoom
                });
              }
            );
          });

          map.on('mouseenter', 'cinema-points', function () {
            map.getCanvas().style.cursor = 'pointer';
          });
          map.on('mouseleave', 'cinema-points', function () {
            map.getCanvas().style.cursor = '';
          });
        });
      } else {
        cinemas.forEach(function (cinema) {
          // Attenzione: MapLibre vuole [longitudine, latitudine].
          new maplibregl.Marker({ element: createMarkerElement(cinema) })
            .setLngLat([cinema.lon, cinema.lat])
            .setPopup(newPopup(cinema))
            .addTo(map);
        });

        // fitBounds solo con inquadratura automatica: con una città scelta il
        // centro passato dalla schermata vince sull'adattamento ai marker.
        if (cinemas.length > 0 && !${hasCenter}) {
          var bounds = new maplibregl.LngLatBounds();
          cinemas.forEach(function (cinema) {
            bounds.extend([cinema.lon, cinema.lat]);
          });
          // fitBounds solo a stile caricato: prima il canvas non ha dimensioni.
          map.on('load', function () {
            map.fitBounds(bounds, { padding: FIT_PADDING, duration: 0 });
          });
        }
      }

      // Se la WebView cambia dimensione (rotazione, tastiera) il canvas va riallineato.
      window.addEventListener('resize', function () {
        map.resize();
      });
    })();
  </script>
</body>
</html>`;
}

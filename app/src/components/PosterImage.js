import React, { useState } from 'react';
import { View, Image, StyleSheet, Platform } from 'react-native';
import Colors from '../constants/colors';

const IS_WEB = Platform.OS === 'web';

// react-native-web rende <Image> come un div con background-image e un <img>
// nascosto: le prop `loading`/`decoding` non arrivano all'immagine vera. Sul
// web usiamo quindi un <img> nativo, che il browser può caricare in lazy fuori
// schermo e decodificare in async. Su nativo resta <Image>.
function WebImage({ uri, style, resizeMode = 'cover', blurRadius, onLoad }) {
  const flatStyle = StyleSheet.flatten(style) || {};
  return React.createElement('img', {
    src: uri,
    alt: '',
    loading: 'lazy',
    decoding: 'async',
    draggable: false,
    onLoad,
    style: {
      ...flatStyle,
      display: 'block',
      objectFit: resizeMode,
      ...(blurRadius ? { filter: `blur(${blurRadius}px)` } : null),
    },
  });
}

// Legge le dimensioni naturali dall'evento di load: su nativo arrivano in
// `nativeEvent.source`, sul web (react-native-web o <img>) nell'elemento
// immagine. Evita Image.getSize, che duplicherebbe il download del poster.
function readNaturalSize(event) {
  const nativeEvent = event?.nativeEvent || {};
  const source = nativeEvent.source;
  if (source && source.width > 0 && source.height > 0) {
    return { width: source.width, height: source.height };
  }
  const target = nativeEvent.target || event?.target;
  if (target && target.naturalWidth > 0 && target.naturalHeight > 0) {
    return { width: target.naturalWidth, height: target.naturalHeight };
  }
  return null;
}

// Mostra una locandina nel riquadro verticale dato.
// Alcuni cinema (es. PostModernissimo) non forniscono veri poster ma
// immagini panoramiche 16:9: ritagliarle nel formato 2:3 le rovina.
// Qui le rileviamo al caricamento e le mostriamo intere, sopra una
// versione sfocata e scurita di sé stesse che riempie il riquadro.
export default function PosterImage({ uri, style }) {
  const [isLandscape, setIsLandscape] = useState(false);

  const handleLoad = (event) => {
    const size = readNaturalSize(event);
    if (size) setIsLandscape(size.width > size.height);
  };

  if (!isLandscape) {
    if (IS_WEB) {
      return <WebImage uri={uri} style={style} resizeMode="cover" onLoad={handleLoad} />;
    }
    return (
      <Image
        testID="poster-image"
        source={{ uri }}
        style={style}
        resizeMode="cover"
        onLoad={handleLoad}
      />
    );
  }

  return (
    <View style={[style, styles.frame]}>
      {IS_WEB ? (
        <>
          <WebImage
            uri={uri}
            style={StyleSheet.absoluteFill}
            resizeMode="cover"
            blurRadius={14}
          />
          <View style={[StyleSheet.absoluteFill, styles.dim]} />
          <WebImage uri={uri} style={StyleSheet.absoluteFill} resizeMode="contain" />
        </>
      ) : (
        <>
          <Image
            testID="poster-image-background"
            source={{ uri }}
            style={StyleSheet.absoluteFill}
            resizeMode="cover"
            blurRadius={14}
          />
          <View style={[StyleSheet.absoluteFill, styles.dim]} />
          <Image
            testID="poster-image-foreground"
            source={{ uri }}
            style={StyleSheet.absoluteFill}
            resizeMode="contain"
          />
        </>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  frame: {
    overflow: 'hidden',
  },
  dim: {
    backgroundColor: Colors.overlay,
  },
});

// Mock in-memory fornito dal pacchetto: nei test non esiste storage nativo.
jest.mock('@react-native-async-storage/async-storage', () =>
  require('@react-native-async-storage/async-storage/jest/async-storage-mock')
);

// Le icone native non sono disponibili in Jest: si sostituiscono con un
// componente che rende solo il nome, cosi gli alberi restano ispezionabili.
jest.mock('@react-native-vector-icons/ionicons', () => {
  const React = require('react');
  const { Text } = require('react-native');
  const IconMock = ({ name, ...props }) => React.createElement(Text, props, name);
  return { __esModule: true, default: IconMock };
});

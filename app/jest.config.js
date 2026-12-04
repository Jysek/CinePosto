// Configurazione Jest per Expo SDK 58: il preset jest-expo fornisce i transform
// e i mock nativi necessari ai componenti React Native.
module.exports = {
  preset: 'jest-expo',
  // Gli E2E sono di Playwright, non di Jest: escluderli evita che `npm test`
  // provi a eseguire i file .spec dentro e2e/.
  testPathIgnorePatterns: ['/node_modules/', '<rootDir>/e2e/'],
  // I mock condivisi (AsyncStorage e Ionicons) vanno registrati dopo
  // l'ambiente di test, prima dell'esecuzione dei singoli file.
  setupFilesAfterEnv: ['<rootDir>/jest.setup.js'],
};

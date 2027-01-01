const path = require('path');
const { getDefaultConfig, mergeConfig } = require('@react-native/metro-config');

// The offline outbox lives in ../mobile-core so it can be tested on its own.
module.exports = mergeConfig(getDefaultConfig(__dirname), {
  watchFolders: [path.resolve(__dirname, '../mobile-core/src')],
  resolver: { nodeModulesPaths: [path.resolve(__dirname, 'node_modules')] },
});

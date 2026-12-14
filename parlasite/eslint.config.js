const { defineConfig } = require('eslint/config');
const js = require('@eslint/js');
const globals = require('globals');
const pluginImportX = require('eslint-plugin-import-x');
const pluginPrettierRecommended = require('eslint-plugin-prettier/recommended');

module.exports = defineConfig([
  js.configs.recommended,
  pluginImportX.flatConfigs.recommended,
  {
    languageOptions: {
      ecmaVersion: 'latest',
      globals: {
        ...globals.node,
      },
    },
    rules: {
      'no-console': 'warn',
      'no-alert': 'warn',
    },
  },
  pluginPrettierRecommended,
]);

import { defineConfig, globalIgnores } from 'eslint/config';
import js from '@eslint/js';
import globals from 'globals';
import { flatConfigs as importXFlatConfigs } from 'eslint-plugin-import-x';
import { viteConfigObj } from './build/vite.config.dev.js';
import pluginPrettierRecommended from 'eslint-plugin-prettier/recommended';
import pluginVue from 'eslint-plugin-vue';

export default defineConfig([
  js.configs.recommended,
  importXFlatConfigs.recommended,
  ...pluginVue.configs['flat/recommended'],
  globalIgnores(['dist/']),
  {
    languageOptions: {
      ecmaVersion: 'latest',
      sourceType: 'module',
      globals: {
        ...globals.browser,
        ...globals.node,
      },
    },
    rules: {
      'no-console': 'warn',
      'no-alert': 'warn',
      'vue/multi-word-component-names': ['off'],
      'import-x/extensions': ['error', 'always', { ignorePackages: true }],
      'import-x/no-extraneous-dependencies': [
        'error',
        {
          optionalDependencies: false,
          devDependencies: ['build/**', 'eslint.config.js'],
        },
      ],
    },
    settings: {
      'import-x/resolver': {
        node: {},
        vite: {
          viteConfig: viteConfigObj,
        },
      },
    },
  },
  pluginPrettierRecommended,
]);

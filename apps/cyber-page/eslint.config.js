import js from '@eslint/js'
import globals from 'globals'
import reactHooks from 'eslint-plugin-react-hooks'
import reactRefresh from 'eslint-plugin-react-refresh'
import tseslint from 'typescript-eslint'
import { defineConfig, globalIgnores } from 'eslint/config'

export default defineConfig([
  globalIgnores(['dist']),
  
  // 1. REGLAS GENERALES: Aplican a todo tu código (.ts y .tsx)
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      js.configs.recommended,
      tseslint.configs.recommended,
      reactHooks.configs.flat.recommended,
      reactRefresh.configs.vite,
    ],
    languageOptions: {
      ecmaVersion: 2020,
      globals: globals.browser,
    },
    rules: {
      // Aquí van tus reglas generales
      'no-console': 'warn',
      '@typescript-eslint/no-unused-vars': 'warn',
      'react-refresh/only-export-components': [
        'warn',
        { allowConstantExport: true },
      ],
    },
  },

  // 2. REGLAS INDIVIDUALES / ESPECÍFICAS: Aplican solo a ciertas carpetas o archivos
  {
    // Ejemplo: Reglas solo para la carpeta de componentes UI
    files: ['src/components/ui/**/*.{ts,tsx}'],
    rules: {
      // Por ejemplo, apagar ciertas advertencias estrictas en componentes UI generados (como los de shadcn)
      '@typescript-eslint/no-empty-interface': 'off',
      '@typescript-eslint/no-explicit-any': 'off',
      'react-refresh/only-export-components': 'off',
    },
  },
  
  {
    // Ejemplo: Reglas individuales solo para archivos de utilidades
    files: ['src/lib/utils.ts'],
    rules: {
      // Reglas específicas para este archivo
      '@typescript-eslint/explicit-module-boundary-types': 'off',
    },
  }
])

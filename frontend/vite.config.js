import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tsconfigPaths from 'vite-tsconfig-paths';
import { resolve } from 'path';

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => {
  const isProd = mode === 'prod' || mode === 'production';

  return {
    base: '/',

    server: {
      host: '0.0.0.0',
      port: 5173,
      open: false,
      historyApiFallback: true,
      proxy: (() => {
        const createProxy = (target = 'http://localhost:8000') => ({
          target,
          changeOrigin: true,
          secure: false,
          bypass: (req) => {
            // When user refreshes page in browser, headers accept text/html -> serve index.html for SPA router
            if (req.headers.accept && req.headers.accept.includes('text/html')) {
              return '/index.html';
            }
          },
        });

        return {
          '/api': createProxy(),
          '/applications': createProxy(),
          '/get-all-applications': createProxy(),
          '/get-single-applications': createProxy(),
          '/all-manage-aggregator': createProxy(),
          '/single-manage-aggregator': createProxy(),
          '/manage-aggregator': createProxy(),
          '/all-payment-aggregator': createProxy(),
          '/single-payment-aggregator': createProxy(),
          '/payment-aggregator': createProxy(),
          '/locations': createProxy(),
          '/zones': createProxy(),
          '/regions': createProxy(),
          '/branches': createProxy(),
          '/files': createProxy(),
          '/helpdesk': createProxy(),
          '/auth': createProxy(),
          '/token': createProxy(),
          '/health': createProxy(),
          '/application-notifications': createProxy(),
          '/generate-purchase-order': createProxy(),
        };
      })(),
    },

    plugins: [
      react({
        jsxImportSource: '@emotion/react',
        babel: {
          plugins: ['@emotion/babel-plugin'],
        },
      }),
      tsconfigPaths(),
    ],

    resolve: {
      alias: {
        '&src': resolve(__dirname, 'src'),
      },
    },

    clearScreen: false,

    build: {
      outDir: 'dist',
      assetsDir: 'assets',
      sourcemap: !isProd,
      chunkSizeWarningLimit: 1500,
      rollupOptions: {
        output: {
          manualChunks: {
            'vendor-react': ['react', 'react-dom', 'react-router-dom'],
            'vendor-ui': [
              '@mui/material',
              '@mui/icons-material',
              '@emotion/react',
              '@emotion/styled',
            ],
            'vendor-redux': ['@reduxjs/toolkit', 'react-redux'],
            'vendor-utils': ['axios', 'dayjs', 'xlsx', 'file-saver'],
          },
        },
      },
    },

    optimizeDeps: {
      include: [
        '@emotion/react',
        '@emotion/styled',
        '@mui/system',
        '@mui/material',
        '@mui/icons-material',
        '@mui/x-data-grid',
        '@mui/x-date-pickers',
        '@reduxjs/toolkit',
        'react',
        'react-dom',
        'react-redux',
        'react-router-dom',
        'axios',
        'dayjs',
        'formik',
        'yup',
        'file-saver',
        'xlsx',
      ],
    },

    esbuild: {
      drop: isProd ? ['console', 'debugger'] : [],
    },

    test: {
      globals: true,
      environment: 'jsdom',
      setupFiles: './src/test/setup.js',
      include: ['src/**/*.{test,spec}.{js,jsx}'],
    },

    define: {
      __APP_ENV__: JSON.stringify(mode),
    },
  };
});

import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';

export default defineConfig(({command}) => ({
  base: command === 'serve' ? '/' : '/account/',
  plugins: [vue()],
  server: {
    proxy: {
      '/api': {target: 'http://127.0.0.1:8501', changeOrigin: false},
      '/auth/google': {target: 'http://127.0.0.1:8501', changeOrigin: false},
    },
  },
}));

import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';
import {cpSync} from 'node:fs';
import {resolve} from 'node:path';

// Keep PDF fonts and decoders on this origin, including for offline/private deployments.
const pdfAssets = {
  name:'pdf-assets',
  apply:'build',
  writeBundle({dir}) {
    for (const part of ['cmaps','standard_fonts','wasm','LICENSE']) {
      cpSync(resolve('node_modules/pdfjs-dist',part),resolve(dir,'pdfjs',part),{recursive:true});
    }
  }
};

export default defineConfig(({command}) => ({
  base: command === 'serve' ? '/' : '/account/',
  plugins: [vue(), pdfAssets],
  build: {
    rollupOptions: {
      preserveEntrySignatures:'exports-only',
      input: {'note-editor':'src/note-editor.js', 'note-preview':'src/note-preview.js', main:'index.html', navigation:'src/navigation.js', practice:'src/practice.js'},
      output: {entryFileNames: entry => ['navigation','practice','note-preview','note-editor'].includes(entry.name) ? entry.name + '.js' : 'assets/[name]-[hash].js'},
    },
  },
  server: {
    proxy: {
      '/api': {target: 'http://127.0.0.1:8501', changeOrigin: false},
      '/auth/google': {target: 'http://127.0.0.1:8501', changeOrigin: false},
    },
  },
}));

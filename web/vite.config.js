import { defineConfig } from 'vite';
// Relative paths, so the built folder works from any address. three.js itself is about 600 kB, hence the higher warning limit.
export default defineConfig({ base: './', build: { chunkSizeWarningLimit: 900 } });

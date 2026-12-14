import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// base './' so the site works under https://<user>.github.io/japan-it-jobs/
export default defineConfig({ base: './', plugins: [react()] });

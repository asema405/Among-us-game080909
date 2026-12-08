import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  // host: true — чтобы сайт открывался с других компьютеров в локальной сети
  server: { host: true, port: 5173 },
});

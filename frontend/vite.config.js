import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: true,
    // The browser calls /api/... and Vite forwards it to Srushti's backend WITHOUT the /api prefix
    // (/api/auth/login -> http://127.0.0.1:8000/auth/login). No CORS problems in development.
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
});

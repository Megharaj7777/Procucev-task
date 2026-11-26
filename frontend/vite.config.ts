import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
  ],
  server: {
    port: 5173,
    proxy: {
      // Route CRUD & Analytics to Microservice 2 (dashboard-service on 8002)
      '/api': {
        target: 'http://localhost:8002',
        changeOrigin: true,
      },
      // Route Real-time Audio WebSocket to Microservice 1 (speech-service on 8001)
      '/ws': {
        target: 'ws://localhost:8001',
        ws: true,
      },
    },
  },
})

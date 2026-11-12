import react from '@vitejs/plugin-react'
import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  server: {
    // Docker Desktop (Windows) não propaga eventos de arquivo para o container:
    // sem polling o hot reload não percebe as alterações.
    watch: { usePolling: true, interval: 300 },
  },
})

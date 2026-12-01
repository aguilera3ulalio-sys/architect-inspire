import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Vite config: the React plugin adds JSX support and fast refresh (the page updates
// on save without losing state). Dev server runs on port 5173 by default.
// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
})

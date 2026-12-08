// Vite build/dev-server config: wires up the React and Tailwind plugins.
// Belongs to: shared infrastructure (frontend build tooling).

import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
})

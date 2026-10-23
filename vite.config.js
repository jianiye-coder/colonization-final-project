import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// node_modules is a symlink to node_modules.nosync (keeps iCloud from evicting it). preserveSymlinks keeps
// dependency paths under "node_modules/" so Vite still pre-bundles CommonJS deps (use-sync-external-store).
export default defineConfig({
  plugins: [react()],
  base: './',
  resolve: { dedupe: ['three'], preserveSymlinks: true },
})

import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { rmSync } from 'node:fs'
import { resolve } from 'node:path'

// Art-direction trials (?people=comic|ink, and the unused manhua set) only work in dev, as does ?people=native; keep their ~30 MB of
// models out of the deployed site.
const TRIALS = ['people_comic', 'people_ink', 'people_manhua', 'people_native']
const dropTrials = {
  name: 'drop-trial-models',
  apply: 'build',
  closeBundle() { for (const d of TRIALS) rmSync(resolve('dist/models', d), { recursive: true, force: true }) },
}

// node_modules is a symlink to node_modules.nosync (keeps iCloud from evicting it). preserveSymlinks keeps
// dependency paths under "node_modules/" so Vite still pre-bundles CommonJS deps (use-sync-external-store).
export default defineConfig({
  plugins: [react(), dropTrials],
  base: './',
  resolve: { dedupe: ['three'], preserveSymlinks: true },
})

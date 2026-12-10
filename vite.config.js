import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// En GitHub Pages el sitio vive en /transmilenio/; en local, en la raíz.
export default defineConfig({
  base: process.env.GITHUB_ACTIONS ? '/transmilenio/' : '/',
  plugins: [vue()],
})

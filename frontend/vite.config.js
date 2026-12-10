import { svelte } from '@sveltejs/vite-plugin-svelte'
import { defineConfig } from 'vite'
import { functionsMixins } from 'vite-plugin-functions-mixins'

// `cssTarget: 'esnext'` evita que el minificador reescriba `light-dark()` y las
// funciones CSS de m3-svelte (ver node_modules/m3-svelte/llms/getting-started.md).
export default defineConfig({
  build: {
    cssTarget: 'esnext',
  },
  devtools: {
    // Remove this `apply` property to enable devtools for build as well
    apply: 'serve',
  },
  plugins: [svelte(), functionsMixins({ deps: ['m3-svelte'] })],
})

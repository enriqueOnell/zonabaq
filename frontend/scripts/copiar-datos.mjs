/**
 * Copia el snapshot generado por el backend (`backend/output/datos_app.json`) a
 * `public/datos_app.json`, que es el respaldo que usa el frontend cuando la API
 * local no está disponible.
 *
 * Se ejecuta automáticamente en `predev` y `prebuild`. Si el pipeline del
 * backend todavía no se ha corrido, el script avisa y deja el archivo previo.
 */
import { copyFile, mkdir, access } from 'node:fs/promises'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const raizFrontend = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const origen = resolve(raizFrontend, '..', 'backend', 'output', 'datos_app.json')
const destino = resolve(raizFrontend, 'public', 'datos_app.json')

try {
  await access(origen)
} catch {
  console.warn(
    `[datos] No se encontró ${origen}. Se usará el snapshot existente en public/.`,
  )
  process.exit(0)
}

await mkdir(dirname(destino), { recursive: true })
await copyFile(origen, destino)
console.log('[datos] Snapshot copiado a public/datos_app.json')

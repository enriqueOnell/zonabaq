/** Formateadores en español (Colombia) y utilidades de presentación. */

const entero = new Intl.NumberFormat('es-CO', { maximumFractionDigits: 0 })
const unDecimal = new Intl.NumberFormat('es-CO', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
})
const dosDecimales = new Intl.NumberFormat('es-CO', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
})

/** @param {unknown} valor */
export function numero(valor) {
  const n = Number(valor)
  return Number.isFinite(n) ? entero.format(n) : '—'
}

/** @param {unknown} valor */
export function puntaje(valor) {
  const n = Number(valor)
  return Number.isFinite(n) ? unDecimal.format(n) : '—'
}

/** @param {unknown} valor */
export function decimal(valor) {
  const n = Number(valor)
  return Number.isFinite(n) ? dosDecimales.format(n) : '—'
}

/** @param {unknown} valor */
export function texto(valor) {
  if (valor === null || valor === undefined) return '—'
  const limpio = String(valor).trim()
  return limpio === '' ? '—' : limpio
}

/** `Localidad Suroccidente` → `Suroccidente` */
export function localidadCorta(localidad) {
  const limpio = texto(localidad)
  return limpio === '—' ? limpio : limpio.replace(/^localidad\s+/i, '')
}

/** @param {unknown} iso */
export function fechaCorta(iso) {
  if (!iso) return '—'
  const fecha = new Date(String(iso).replace(' ', 'T'))
  if (Number.isNaN(fecha.getTime())) return texto(iso)
  return new Intl.DateTimeFormat('es-CO', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  }).format(fecha)
}

/** @param {unknown} iso */
export function fechaHora(iso) {
  if (!iso) return '—'
  const fecha = new Date(String(iso).replace(' ', 'T'))
  if (Number.isNaN(fecha.getTime())) return texto(iso)
  return new Intl.DateTimeFormat('es-CO', {
    day: '2-digit',
    month: 'long',
    hour: '2-digit',
    minute: '2-digit',
  }).format(fecha)
}

/**
 * @param {unknown} valor
 * @param {number} [decimales]
 */
export function milimetros(valor, decimales = 1) {
  const n = Number(valor)
  if (!Number.isFinite(n)) return '—'
  const formateado = decimales === 0 ? entero.format(n) : unDecimal.format(n)
  return `${formateado} mm/h`
}

/** @param {unknown} valor */
export function siNo(valor) {
  return valor ? 'Sí' : 'No'
}

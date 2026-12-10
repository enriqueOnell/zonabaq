/** Catálogos de etiquetas y colores semánticos del dominio. */

export const NIVELES = {
  critico: { clave: 'Crítico', color: '#dc2626', fondo: '#fef2f2', texto: '#991b1b' },
  alto: { clave: 'Alto', color: '#ea580c', fondo: '#fff7ed', texto: '#9a3412' },
  medio: { clave: 'Medio', color: '#ca8a04', fondo: '#fefce8', texto: '#854d0e' },
  bajo: { clave: 'Bajo', color: '#16a34a', fondo: '#f0fdf4', texto: '#166534' },
  sinDato: { clave: 'Sin dato', color: '#64748b', fondo: '#f1f5f9', texto: '#334155' },
}

/** @param {unknown} nivel */
export function nivelNormalizado(nivel) {
  const texto = String(nivel ?? '').trim().toLowerCase()
  if (texto === 'crítico' || texto === 'critico') return 'critico'
  if (texto === 'alto') return 'alto'
  if (texto === 'medio') return 'medio'
  if (texto === 'bajo') return 'bajo'
  return 'sinDato'
}

/** @param {unknown} nivel */
export function estiloNivel(nivel) {
  return NIVELES[nivelNormalizado(nivel)]
}

export const ETIQUETA_AMENAZA = {
  inundacion: 'Inundación por arroyo',
  deslizamiento: 'Remoción en masa',
  incendio_forestal: 'Incendio vegetal',
}

export const AMENAZAS = [
  { valor: 'inundacion', etiqueta: ETIQUETA_AMENAZA.inundacion },
  { valor: 'deslizamiento', etiqueta: ETIQUETA_AMENAZA.deslizamiento },
  { valor: 'incendio_forestal', etiqueta: ETIQUETA_AMENAZA.incendio_forestal },
]

/** @param {unknown} tipo */
export function etiquetaAmenaza(tipo) {
  return ETIQUETA_AMENAZA[String(tipo ?? '').toLowerCase()] ?? 'Sin clasificar'
}

/** Color del polígono según el nivel de amenaza del GeoJSON. */
export const COLOR_NIVEL_AMENAZA = {
  alta: '#dc2626',
  media: '#ea580c',
  baja: '#ca8a04',
}

const MEDIDAS = [
  { valor: 'todas', etiqueta: 'Todas' },
  { valor: 'Reubicar', etiqueta: 'Reubicar' },
  { valor: 'Mitigar', etiqueta: 'Mitigar' },
  { valor: 'Vigilar', etiqueta: 'Vigilar' },
  { valor: 'Comunicar', etiqueta: 'Comunicar' },
]

export { MEDIDAS }

/**
 * El backend usa `Vigilar y controlar ocupación`; el chip se llama `Vigilar`.
 * @param {unknown} medidaReal
 * @param {string} filtro
 */
export function coincideMedida(medidaReal, filtro) {
  if (!filtro || filtro === 'todas') return true
  const real = String(medidaReal ?? '')
  if (filtro === 'Vigilar') return real.toLowerCase().startsWith('vigilar')
  return real.toLowerCase() === filtro.toLowerCase()
}

/** @param {unknown} medida */
export function estiloMedida(medida) {
  const texto = String(medida ?? '')
  if (texto.toLowerCase().startsWith('reubicar')) return { fondo: '#fef2f2', texto: '#991b1b' }
  if (texto.toLowerCase().startsWith('mitigar')) return { fondo: '#fff7ed', texto: '#9a3412' }
  if (texto.toLowerCase().startsWith('vigilar')) return { fondo: '#fefce8', texto: '#854d0e' }
  if (texto.toLowerCase().startsWith('comunicar')) return { fondo: '#eff6ff', texto: '#1e40af' }
  return { fondo: '#f1f5f9', texto: '#334155' }
}

export const VISTAS = [
  { valor: 'mapa', etiqueta: 'Mapa' },
  { valor: 'plan', etiqueta: 'Plan (14 Zonas)' },
  { valor: 'alertas', etiqueta: 'Alertas y Auditoría' },
]

export const ROLES = [
  { valor: 'funcionario', etiqueta: 'Funcionario' },
  { valor: 'publico', etiqueta: 'Público' },
]

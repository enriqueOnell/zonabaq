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

/** Etiqueta breve para frases agregadas («Inundación, remoción en masa y vegetal»). */
export const ETIQUETA_AMENAZA_CORTA = {
  inundacion: 'inundación',
  deslizamiento: 'remoción en masa',
  incendio_forestal: 'vegetal',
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

/** @param {unknown} tipo */
export function etiquetaAmenazaCorta(tipo) {
  return ETIQUETA_AMENAZA_CORTA[String(tipo ?? '').toLowerCase()] ?? 'sin clasificar'
}

/** Une elementos en una frase natural: «a, b y c». */
export function listaNatural(items) {
  const lista = items.filter(Boolean)
  if (lista.length <= 1) return lista[0] ?? ''
  return `${lista.slice(0, -1).join(', ')} y ${lista.at(-1)}`
}

/** Orientación preventiva ciudadana según el tipo de amenaza. */
const ORIENTACION_PREVENTIVA = {
  inundacion: [
    'No arrojes escombros ni basuras a los cauces y mantén limpios los desagües.',
    'Evita permanecer en zonas bajas o cerca de arroyos durante lluvias intensas.',
    'Reporta cualquier obstrucción del cauce a la línea de emergencias 123.',
  ],
  deslizamiento: [
    'No construyas ni amplíes viviendas en laderas de pendiente pronunciada.',
    'Reporta grietas en el terreno, muros o viviendas a la autoridad local.',
    'Evacúa de forma preventiva ante lluvias prolongadas o movimientos del suelo.',
  ],
  incendio_forestal: [
    'Evita quemas, fogatas y colillas cerca de la cobertura vegetal.',
    'Mantén despejado el acceso para bomberos y organismos de socorro.',
    'Reporta humo o conatos de incendio de inmediato a la línea 119.',
  ],
}

/**
 * @param {unknown} tipo
 * @returns {string[]}
 */
export function orientacionesPreventivas(tipo) {
  return (
    ORIENTACION_PREVENTIVA[String(tipo ?? '').toLowerCase()] ?? [
      'Atiende las recomendaciones de la autoridad local.',
      'Reporta cualquier señal de riesgo a la línea de emergencias 123.',
    ]
  )
}

/** Nombre corto de la medida recomendada («Vigilar y controlar ocupación» → «Vigilar»). */
export function etiquetaMedidaCorta(medida) {
  const texto = String(medida ?? '')
  const normalizado = texto.toLowerCase()
  if (normalizado.startsWith('reubicar')) return 'Reubicar'
  if (normalizado.startsWith('mitigar')) return 'Mitigar'
  if (normalizado.startsWith('vigilar')) return 'Vigilar'
  if (normalizado.startsWith('comunicar')) return 'Comunicar'
  return texto || 'Sin medida'
}

/** Las medidas que exigen intervención prioritaria del territorio. */
export function esMedidaPrioritaria(medida) {
  const corta = etiquetaMedidaCorta(medida)
  return corta === 'Reubicar' || corta === 'Mitigar'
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

export const VISTAS_FUNCIONARIO = [
  { valor: 'mapa', etiqueta: 'Mapa' },
  { valor: 'plan', etiqueta: 'Plan (14 Zonas)' },
  { valor: 'alertas', etiqueta: 'Alertas y Auditoría' },
]

export const VISTAS_PUBLICO = [
  { valor: 'mapa', etiqueta: 'Mapa de Zonas' },
  { valor: 'plan', etiqueta: 'Plan Público (14 Zonas)' },
  { valor: 'alertas', etiqueta: 'Alertas de Lluvia' },
]

/** @param {string} rol */
export function vistasPorRol(rol) {
  return rol === 'consulta_publica' ? VISTAS_PUBLICO : VISTAS_FUNCIONARIO
}

export const ROLES = [
  { valor: 'funcionario', etiqueta: 'Funcionario' },
  { valor: 'consulta_publica', etiqueta: 'Público' },
]

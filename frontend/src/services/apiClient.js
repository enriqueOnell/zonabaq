/**
 * Cliente de la API de ZonaBQuilla.
 *
 * - Habla con el backend FastAPI en `http://127.0.0.1:8000` (configurable con
 *   `VITE_API_BASE`).
 * - Si el servidor local no responde (red, timeout o 5xx) cae al snapshot
 *   `public/datos_app.json` para que la demo nunca se quede en blanco.
 * - Un 403 no se disfraza de respaldo: se reporta como falta de autorización,
 *   aunque se devuelvan los datos locales con un aviso explícito.
 */

const API_BASE = (import.meta.env.VITE_API_BASE ?? 'http://127.0.0.1:8000').replace(/\/+$/, '')
const TIEMPO_LIMITE_MS = 2500
const RUTA_RESPALDO = '/datos_app.json'

/** Error con el tipo de fallo, para decidir si hay respaldo o no. */
export class ErrorApi extends Error {
  /**
   * @param {string} mensaje
   * @param {{ tipo?: 'red' | 'servidor' | 'autorizacion' | 'datos', estado?: number }} [opciones]
   */
  constructor(mensaje, { tipo = 'red', estado } = {}) {
    super(mensaje)
    this.name = 'ErrorApi'
    this.tipo = tipo
    this.estado = estado
  }
}

/**
 * @param {string} ruta
 * @param {{ metodo?: string, apiKey?: string, timeoutMs?: number }} [opciones]
 */
async function peticion(ruta, { metodo = 'GET', apiKey, timeoutMs = TIEMPO_LIMITE_MS } = {}) {
  const controlador = new AbortController()
  const temporizador = setTimeout(() => controlador.abort(), timeoutMs)

  /** @type {Record<string, string>} */
  const cabeceras = { Accept: 'application/json' }
  if (apiKey) cabeceras['X-API-Key'] = apiKey

  try {
    const respuesta = await fetch(`${API_BASE}${ruta}`, {
      method: metodo,
      headers: cabeceras,
      signal: controlador.signal,
    })

    if (respuesta.status === 403) {
      throw new ErrorApi('El servidor exige clave de funcionario para esta consulta.', {
        tipo: 'autorizacion',
        estado: 403,
      })
    }
    if (respuesta.status === 404) {
      throw new ErrorApi('El servidor no encontró el recurso solicitado.', {
        tipo: 'datos',
        estado: 404,
      })
    }
    if (!respuesta.ok) {
      throw new ErrorApi(`El servidor respondió ${respuesta.status}.`, {
        tipo: 'servidor',
        estado: respuesta.status,
      })
    }
    return await respuesta.json()
  } catch (error) {
    if (error instanceof ErrorApi) throw error
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw new ErrorApi('La API no respondió a tiempo.', { tipo: 'red' })
    }
    throw new ErrorApi('No fue posible contactar la API local.', { tipo: 'red' })
  } finally {
    clearTimeout(temporizador)
  }
}

/**
 * Copia pública del reporte de auditoría: elimina listas y claves de IDs
 * individuales (Ley 1581). Se usa tanto con la API como con el snapshot.
 * @param {any} auditoria
 */
function auditoriaPublica(auditoria) {
  if (!auditoria || typeof auditoria !== 'object') return {}
  /** @type {Record<string, any>} */
  const resultado = {}
  for (const [clave, valor] of Object.entries(auditoria)) {
    if (clave.endsWith('_ids') || Array.isArray(valor)) continue
    resultado[clave] = valor
  }
  return resultado
}

/**
 * @param {{ rol?: string, apiKey?: string }} [opciones]
 * @returns {Promise<ReturnType<typeof normalizar>>}
 */
async function cargarDesdeApi({ rol = 'consulta_publica', apiKey } = {}) {
  const [territorio, plan, alertas] = await Promise.all([
    peticion(`/api/territorio?rol=${encodeURIComponent(rol)}`, { apiKey }),
    peticion('/api/plan-prevencion', { apiKey }),
    peticion('/api/alertas-lluvia', { apiKey }),
  ])

  return normalizar(
    {
      rol: territorio?.rol ?? rol,
      aviso_privacidad: territorio?.aviso_privacidad,
      inmuebles: territorio?.inmuebles,
      plan_prevencion: plan?.plan ?? territorio?.plan_prevencion,
      alertas_lluvia: alertas?.alertas ?? territorio?.alertas_lluvia,
      geojson: territorio?.geojson,
      auditoria_limpieza: territorio?.auditoria_limpieza,
    },
    { fuente: 'api', aviso: null },
  )
}

/**
 * Snapshot local: mismo contrato, sin `rol` ni `aviso_privacidad`.
 * En consulta pública se vacían los inmuebles y se depura la auditoría para
 * que el respaldo nunca exponga datos personales.
 * @param {string} motivo
 * @param {string} [rol]
 */
async function cargarDesdeRespaldo(motivo, rol = 'consulta_publica') {
  let respuesta
  try {
    respuesta = await fetch(RUTA_RESPALDO, { headers: { Accept: 'application/json' } })
  } catch {
    throw new ErrorApi('No fue posible cargar los datos locales de respaldo.', { tipo: 'datos' })
  }
  if (!respuesta.ok) {
    throw new ErrorApi('Los datos locales de respaldo no están disponibles.', { tipo: 'datos' })
  }

  const snapshot = await respuesta.json()
  const esPublico = rol !== 'funcionario'
  return normalizar(
    {
      rol: esPublico ? 'consulta_publica' : 'funcionario',
      aviso_privacidad: esPublico
        ? 'Vista agregada por zona conforme a la Ley 1581 de 2012 (Habeas Data).'
        : null,
      inmuebles: esPublico ? [] : snapshot?.inmuebles,
      plan_prevencion: snapshot?.plan_prevencion,
      alertas_lluvia: snapshot?.alertas_lluvia,
      geojson: snapshot?.geojson,
      auditoria_limpieza: snapshot?.auditoria_limpieza,
    },
    { fuente: 'respaldo', aviso: motivo },
  )
}

/**
 * Normaliza cualquiera de las dos fuentes a una sola forma estable.
 * @param {Record<string, any>} crudo
 * @param {{ fuente: 'api' | 'respaldo', aviso: string | null }} meta
 */
function normalizar(crudo, meta) {
  const rol = crudo.rol === 'funcionario' ? 'funcionario' : 'consulta_publica'
  const esPublico = rol !== 'funcionario'
  // Fail-closed: cualquier rol distinto de funcionario entrega cero inmuebles
  // y una auditoría sin listas de IDs, incluso si la fuente trae más datos.
  const inmuebles = !esPublico && Array.isArray(crudo.inmuebles) ? crudo.inmuebles : []
  const plan = Array.isArray(crudo.plan_prevencion) ? crudo.plan_prevencion : []
  const alertas = Array.isArray(crudo.alertas_lluvia) ? crudo.alertas_lluvia : []
  const geojson = crudo.geojson && Array.isArray(crudo.geojson.features)
    ? crudo.geojson
    : { type: 'FeatureCollection', features: [] }
  const auditoria = crudo.auditoria_limpieza && typeof crudo.auditoria_limpieza === 'object'
    ? esPublico
      ? auditoriaPublica(crudo.auditoria_limpieza)
      : crudo.auditoria_limpieza
    : {}

  if (inmuebles.length === 0 && plan.length === 0) {
    throw new ErrorApi('Los datos territoriales llegaron vacíos.', { tipo: 'datos' })
  }

  return {
    rol,
    privacidad: crudo.aviso_privacidad ?? null,
    inmuebles,
    plan,
    alertas,
    geojson,
    auditoria,
    fuente: meta.fuente,
    aviso: meta.aviso,
    generadoEn: new Date().toISOString(),
  }
}

/**
 * Carga el territorio según el rol (`consulta_publica` por defecto).
 * @param {{ rol?: string, apiKey?: string }} [opciones]
 */
export async function cargarTerritorio({ rol = 'consulta_publica', apiKey } = {}) {
  try {
    return await cargarDesdeApi({ rol, apiKey })
  } catch (error) {
    if (!(error instanceof ErrorApi)) throw error

    if (error.tipo === 'autorizacion') {
      return cargarDesdeRespaldo(
        'El servidor exige clave de funcionario; se muestran los datos locales del snapshot.',
        rol,
      )
    }
    return cargarDesdeRespaldo(
      rol === 'funcionario'
        ? 'La API local no está disponible; se muestran los datos del snapshot.'
        : 'La API local no está disponible; se muestran los datos agregados del snapshot.',
      rol,
    )
  }
}

/**
 * Dispara la simulación de notificación para una zona.
 * @param {string} idZona
 * @param {{ incluirDetalle?: boolean, apiKey?: string }} [opciones]
 */
export async function simularNotificacion(idZona, { incluirDetalle = false, apiKey } = {}) {
  const zona = String(idZona).trim().toUpperCase()
  const consulta = incluirDetalle ? '?incluir_detalle=true' : ''
  return peticion(`/api/simular-notificacion/${encodeURIComponent(zona)}${consulta}`, {
    metodo: 'POST',
    apiKey,
    timeoutMs: 6000,
  })
}

export { API_BASE }

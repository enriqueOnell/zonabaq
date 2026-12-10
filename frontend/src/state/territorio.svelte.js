/**
 * Estado centralizado de la vista funcionario (runas de Svelte 5).
 *
 * `datos` se guarda con `$state.raw` porque el snapshot es grande (910 fichas)
 * y nunca se muta en sitio: solo se reemplaza al recargar. Todo lo derivado
 * (filtros, KPIs, agrupaciones) se calcula con `$derived`/`$derived.by`.
 */
import { cargarTerritorio, simularNotificacion, ErrorApi } from '../services/apiClient.js'

/** @typedef {'mapa' | 'plan' | 'alertas'} Vista */

const FILTROS_INICIALES = {
  localidad: '',
  barrio: '',
  idZona: '',
  tipoAmenaza: '',
  soloObras2026: false,
}

const sumar = (lista, selector) =>
  lista.reduce((total, item) => {
    const valor = Number(selector(item))
    return total + (Number.isFinite(valor) ? valor : 0)
  }, 0)

const ordenarTexto = (a, b) => String(a).localeCompare(String(b), 'es')

class EstadoTerritorio {
  /** @type {Vista} */
  vista = $state('mapa')
  /** @type {'funcionario' | 'publico'} */
  rol = $state('funcionario')

  cargando = $state(true)
  /** @type {string | null} */
  error = $state(null)
  /** @type {string | null} */
  aviso = $state(null)
  /** @type {'api' | 'respaldo'} */
  fuente = $state('api')
  /** @type {string | null} */
  generadoEn = $state(null)

  datos = $state.raw(/** @type {any} */ (null))

  filtros = $state({ ...FILTROS_INICIALES })

  /** @type {string | null} */
  seleccionadoId = $state(null)
  /** Contador para recentrar el mapa en el inmueble seleccionado. */
  enfoque = $state(0)

  sim = $state({
    cargando: false,
    /** @type {string | null} */
    idZona: null,
    /** @type {any} */
    resultado: null,
    /** @type {null | { mensaje: string, tipo: string, respaldo: number | null }} */
    error: null,
  })

  inmuebles = $derived(this.datos?.inmuebles ?? [])
  plan = $derived(this.datos?.plan ?? [])
  alertas = $derived(this.datos?.alertas ?? [])
  geojson = $derived(this.datos?.geojson ?? { type: 'FeatureCollection', features: [] })
  auditoria = $derived(this.datos?.auditoria ?? {})

  hayDatos = $derived(this.inmuebles.length > 0)

  planPorZona = $derived.by(() => {
    /** @type {Map<string, any>} */
    const mapa = new Map()
    for (const zona of this.plan) {
      if (zona?.id_zona) mapa.set(zona.id_zona, zona)
    }
    return mapa
  })

  filtrosActivos = $derived(
    Boolean(
      this.filtros.localidad ||
        this.filtros.barrio ||
        this.filtros.idZona ||
        this.filtros.tipoAmenaza ||
        this.filtros.soloObras2026,
    ),
  )

  /** @returns {any[]} */
  filtrados = $derived.by(() => {
    const { localidad, barrio, idZona, tipoAmenaza, soloObras2026 } = this.filtros
    return this.inmuebles
      .filter((inmueble) => {
        if (localidad && inmueble.localidad !== localidad) return false
        if (barrio && inmueble.barrio !== barrio) return false
        if (idZona && inmueble.id_zona !== idZona) return false
        if (tipoAmenaza && inmueble.tipo_amenaza !== tipoAmenaza) return false
        if (soloObras2026 && inmueble.alerta_2026_sin_visita !== true) return false
        return true
      })
      .sort(
        (a, b) =>
          (Number(a.posicion_priorizacion) || Number.MAX_SAFE_INTEGER) -
          (Number(b.posicion_priorizacion) || Number.MAX_SAFE_INTEGER),
      )
  })

  opciones = $derived.by(() => {
    const base = this.inmuebles
    const localidades = [...new Set(base.map((i) => i.localidad).filter(Boolean))].sort(ordenarTexto)

    const porLocalidad = this.filtros.localidad
      ? base.filter((i) => i.localidad === this.filtros.localidad)
      : base
    const barrios = [...new Set(porLocalidad.map((i) => i.barrio).filter(Boolean))].sort(ordenarTexto)

    const porBarrio = this.filtros.barrio
      ? porLocalidad.filter((i) => i.barrio === this.filtros.barrio)
      : porLocalidad
    /** @type {Map<string, { valor: string, etiqueta: string, tipo: string }>} */
    const zonas = new Map()
    for (const inmueble of porBarrio) {
      if (!inmueble.id_zona || zonas.has(inmueble.id_zona)) continue
      zonas.set(inmueble.id_zona, {
        valor: inmueble.id_zona,
        etiqueta: `${inmueble.id_zona} · ${inmueble.nombre_zona ?? ''}`.trim(),
        tipo: inmueble.tipo_amenaza,
      })
    }

    return {
      localidades,
      barrios,
      zonas: [...zonas.values()].sort((a, b) => ordenarTexto(a.valor, b.valor)),
    }
  })

  kpis = $derived.by(() => {
    const lista = this.filtrados
    const criticos = lista.filter((i) => i.nivel === 'Crítico')
    return {
      total: lista.length,
      criticos: criticos.length,
      personasCriticas: sumar(criticos, (i) => i.num_personas),
      vulnerablesCriticos: sumar(
        criticos,
        (i) =>
          (Number(i.menores_5) || 0) +
          (Number(i.adultos_mayores) || 0) +
          (Number(i.personas_discapacidad) || 0),
      ),
      obrasSinVisita: lista.filter((i) => i.alerta_2026_sin_visita === true).length,
      alcance: this.filtrosActivos ? 'en el filtro actual' : 'en el territorio',
    }
  })

  meta = $derived.by(() => {
    const criticosAntes = sumar(this.plan, (z) => z.criticos_antes)
    const criticosDespues = sumar(this.plan, (z) => z.criticos_despues)
    return {
      criticosAntes,
      criticosDespues,
      reduccion: sumar(this.plan, (z) => z.reduccion_criticos),
      personasSalen: sumar(this.plan, (z) => z.personas_salen_critico),
      porcentaje:
        criticosAntes > 0
          ? Math.round(((criticosAntes - criticosDespues) / criticosAntes) * 100)
          : 0,
    }
  })

  seleccionado = $derived(
    this.seleccionadoId
      ? this.inmuebles.find((i) => i.id_inmueble === this.seleccionadoId) ?? null
      : null,
  )

  /** Tarjetas por estación meteorológica (el backend trae 12 zonas / 4 estaciones). */
  estaciones = $derived.by(() => {
    /** @type {Map<string, any[]>} */
    const grupos = new Map()
    for (const alerta of this.alertas) {
      const clave = alerta.id_estacion ?? 'Sin estación'
      if (!grupos.has(clave)) grupos.set(clave, [])
      grupos.get(clave)?.push(alerta)
    }

    return [...grupos.entries()]
      .map(([id, filas]) => {
        const zonas = [...filas].sort(
          (a, b) =>
            Number(b.en_alerta) - Number(a.en_alerta) ||
            (Number(b.exceso_mm_h) || 0) - (Number(a.exceso_mm_h) || 0) ||
            (Number(b.hogares_notificables) || 0) - (Number(a.hogares_notificables) || 0) ||
            ordenarTexto(a.id_zona, b.id_zona),
        )
        const enAlerta = zonas.filter((z) => z.en_alerta === true)
        const umbrales = zonas
          .map((z) => Number(z.umbral_lluvia_mm_h))
          .filter((n) => Number.isFinite(n))
        return {
          id,
          nombre: zonas[0]?.nombre_estacion ?? id,
          zonas,
          maxLluvia: Math.max(...zonas.map((z) => Number(z.max_lluvia_registrada_mm_h) || 0)),
          umbralMin: umbrales.length ? Math.min(...umbrales) : null,
          umbralMax: umbrales.length ? Math.max(...umbrales) : null,
          enAlerta: enAlerta.length > 0,
          zonasEnAlerta: enAlerta.length,
          totalZonas: zonas.length,
          hogares: sumar(zonas, (z) => z.hogares_notificables),
          zonaPrioritaria: enAlerta[0] ?? zonas[0] ?? null,
        }
      })
      .sort((a, b) => ordenarTexto(a.id, b.id))
  })

  alertasActivas = $derived(this.alertas.filter((a) => a.en_alerta === true).length)

  /** @param {string} vista */
  cambiarVista(vista) {
    if (vista !== 'mapa' && vista !== 'plan' && vista !== 'alertas') return
    this.vista = vista
  }

  /**
   * Aplica un filtro manteniendo la cascada localidad → barrio → zona.
   * La validación se hace aquí, no en un `$effect`.
   * @param {keyof typeof FILTROS_INICIALES} clave
   * @param {string | boolean} valor
   */
  fijarFiltro(clave, valor) {
    if (!(clave in this.filtros)) return
    // @ts-expect-error asignación dinámica sobre claves conocidas
    this.filtros[clave] = valor

    if (clave === 'localidad') {
      if (this.filtros.barrio && !this.opciones.barrios.includes(this.filtros.barrio)) {
        this.filtros.barrio = ''
      }
    }
    if (clave === 'localidad' || clave === 'barrio') {
      const zonasValidas = this.opciones.zonas.map((z) => z.valor)
      if (this.filtros.idZona && !zonasValidas.includes(this.filtros.idZona)) {
        this.filtros.idZona = ''
      }
    }
  }

  limpiarFiltros() {
    this.filtros = { ...FILTROS_INICIALES }
  }

  /** @param {string | null} id */
  seleccionar(id) {
    this.seleccionadoId = id
  }

  cerrarDetalle() {
    this.seleccionadoId = null
  }

  limpiarSimulacion() {
    this.sim = { cargando: false, idZona: null, resultado: null, error: null }
  }

  /** Vuelve a encuadrar el inmueble activo (botón "Centrar" de la hoja). */
  centrarSeleccion() {
    if (this.seleccionadoId) this.enfoque += 1
  }

  async cargar() {
    this.cargando = true
    this.error = null
    try {
      const datos = await cargarTerritorio({ rol: this.rol })
      this.datos = datos
      this.fuente = datos.fuente
      this.aviso = datos.aviso
      this.generadoEn = datos.generadoEn
    } catch (error) {
      this.datos = null
      this.error =
        error instanceof ErrorApi || error instanceof Error
          ? error.message
          : 'No fue posible cargar los datos territoriales.'
    } finally {
      this.cargando = false
    }
  }

  /**
   * Simula el envío para una zona. En Fase 1 se pide sin detalle individual
   * (Ley 1581: el detalle exige clave funcionario configurada en el backend).
   * @param {string} idZona
   */
  async simular(idZona) {
    if (this.sim.cargando) return null
    const zona = String(idZona ?? '').trim().toUpperCase()
    if (!zona) return null

    this.sim = { cargando: true, idZona: zona, resultado: null, error: null }
    try {
      const resultado = await simularNotificacion(zona, { incluirDetalle: false })
      this.sim = { cargando: false, idZona: zona, resultado, error: null }
      return resultado
    } catch (error) {
      const respaldo =
        Number(this.alertas.find((a) => a.id_zona === zona)?.hogares_notificables) || null
      this.sim = {
        cargando: false,
        idZona: zona,
        resultado: null,
        error: {
          mensaje:
            error instanceof Error ? error.message : 'No fue posible simular la notificación.',
          tipo: error instanceof ErrorApi ? error.tipo : 'red',
          respaldo,
        },
      }
      return null
    }
  }
}

export const territorio = new EstadoTerritorio()

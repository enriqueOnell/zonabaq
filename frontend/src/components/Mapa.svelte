<script>
  import { onMount } from 'svelte'
  import * as L from 'leaflet'
  import { Button, Icon } from 'm3-svelte'
  import iconCentrar from '@ktibow/iconset-material-symbols/my-location.js'
  import {
    COLOR_NIVEL_AMENAZA,
    NIVELES,
    estiloNivel,
    etiquetaAmenaza,
    etiquetaMedidaCorta,
  } from '../lib/etiquetas.js'
  import { localidadCorta, numero, puntaje, texto } from '../lib/formato.js'
  import { territorio } from '../state/territorio.svelte.js'

  const CENTRO = [10.985, -74.8]
  const ZOOM_INICIAL = 12
  const ZOOM_MAXIMO = 19
  const COLOR_CAUCE = '#2563eb'
  // Tamaño aproximado de una etiqueta, para separar las que se solapan.
  const ANCHO_ETIQUETA = 112
  const ALTO_ETIQUETA = 22

  /** @type {HTMLElement | null} */
  let contenedor = $state.raw(null)
  /** @type {L.Map | null} */
  let mapa = $state.raw(null)
  /** @type {L.GeoJSON | null} */
  let capaZonas = null
  /** @type {L.LayerGroup | null} */
  let capaInmuebles = null
  /** @type {L.LayerGroup | null} */
  let capaEtiquetas = null
  /** @type {L.Renderer | null} */
  let lienzoInmuebles = null
  let zonaPrevia = ''

  /** @param {unknown} valor */
  function claseMedida(valor) {
    const medida = etiquetaMedidaCorta(valor).toLowerCase()
    if (medida.startsWith('reubicar')) return 'reubicar'
    if (medida.startsWith('mitigar')) return 'mitigar'
    if (medida.startsWith('vigilar')) return 'vigilar'
    if (medida.startsWith('comunicar')) return 'comunicar'
    return 'otra'
  }

  /**
   * @param {unknown} valor
   * @returns {string}
   */
  function escapar(valor) {
    return String(valor ?? '').replace(
      /[&<>"']/g,
      (caracter) =>
        ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[caracter] ?? '',
    )
  }

  /** @param {any} feature */
  function esCauce(feature) {
    return feature?.properties?.elemento === 'cauce'
  }

  /**
   * @param {any} feature
   * @param {boolean} activa
   */
  function estiloZona(feature, activa) {
    const propiedades = feature?.properties ?? {}
    if (esCauce(feature)) {
      return {
        color: COLOR_CAUCE,
        weight: activa ? 3 : 2,
        opacity: 0.9,
        dashArray: '6 6',
        fill: false,
        interactive: true,
      }
    }

    const nivel = String(propiedades.nivel_amenaza ?? '').toLowerCase()
    const color = COLOR_NIVEL_AMENAZA[nivel] ?? '#94a3b8'
    return {
      color,
      weight: activa ? 2.5 : 1.5,
      opacity: activa ? 0.95 : 0.65,
      fillColor: color,
      fillOpacity: activa ? 0.22 : 0.12,
      interactive: true,
    }
  }

  /** @param {any} capa */
  function restablecerEstilo(capa) {
    const feature = capa?.feature
    capa.setStyle(estiloZona(feature, territorio.zonaActiva === feature?.properties?.id_zona))
  }

  /** @param {any} feature */
  function htmlZona(feature) {
    const propiedades = feature?.properties ?? {}
    if (esCauce(feature)) {
      return `<strong>Cauce</strong><br>${escapar(propiedades.nombre_zona)}`
    }
    const nivel = String(propiedades.nivel_amenaza ?? 'sin dato')
    return [
      `<strong>${escapar(propiedades.id_zona)} · ${escapar(propiedades.nombre_zona)}</strong>`,
      `${escapar(etiquetaAmenaza(propiedades.tipo_amenaza))} · amenaza ${escapar(nivel)}`,
      `<span>${escapar(localidadCorta(propiedades.localidad))}</span>`,
    ].join('<br>')
  }

  /** @param {any} inmueble */
  function htmlInmueble(inmueble) {
    const nivel = estiloNivel(inmueble.nivel)
    return [
      `<strong>${escapar(inmueble.id_inmueble)} · ${escapar(puntaje(inmueble.puntaje))}</strong>`,
      `${escapar(texto(inmueble.barrio))} · ${escapar(inmueble.id_zona)}`,
      `<span style="color:${nivel.color};font-weight:600">${escapar(nivel.clave)}</span>`,
    ].join('<br>')
  }

  function centrar() {
    if (!mapa) return
    // La consulta pública encuadra las zonas; el funcionario encuadra predios.
    if (territorio.esPublico) {
      if (capaZonas) {
        mapa.flyToBounds(capaZonas.getBounds(), { padding: [24, 24], duration: 0.6 })
      }
      return
    }

    const puntos = territorio.filtrados
      .filter(
        (inmueble) => Number.isFinite(inmueble.latitud) && Number.isFinite(inmueble.longitud),
      )
      .map((inmueble) => [inmueble.latitud, inmueble.longitud])

    if (puntos.length > 0) {
      mapa.flyToBounds(L.latLngBounds(puntos), { padding: [48, 48], maxZoom: 15, duration: 0.6 })
    } else if (capaZonas) {
      mapa.flyToBounds(capaZonas.getBounds(), { padding: [24, 24], duration: 0.6 })
    }
  }

  onMount(() => {
    if (!contenedor) return

    const instancia = L.map(contenedor, {
      center: /** @type {L.LatLngExpression} */ (CENTRO),
      zoom: ZOOM_INICIAL,
      minZoom: 10,
      maxZoom: ZOOM_MAXIMO,
      zoomControl: false,
      attributionControl: true,
    })

    const atribucion =
      'Tiles &copy; <a href="https://www.esri.com/" target="_blank" rel="noreferrer">Esri</a> · HERE · Garmin · &copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap</a>'

    // Base gris claro tipo Positron (sin clave de API) + capa de rótulos en un
    // pane propio para que las etiquetas queden sobre las zonas y bajo los puntos.
    L.tileLayer(
      'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}',
      { maxZoom: ZOOM_MAXIMO, attribution: atribucion },
    ).addTo(instancia)

    // Orden explícito de panes: base (200) < zonasPane (350) < rotulos (400) < prediosPane (450).
    const paneZonas = instancia.createPane('zonasPane')
    paneZonas.style.zIndex = '350'

    instancia.createPane('rotulos')
    const paneRotulos = instancia.getPane('rotulos')
    if (paneRotulos) {
      paneRotulos.style.zIndex = '400'
      paneRotulos.style.pointerEvents = 'none'
    }
    L.tileLayer(
      'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}',
      { pane: 'rotulos', maxZoom: ZOOM_MAXIMO },
    ).addTo(instancia)

    const panePredios = instancia.createPane('prediosPane')
    panePredios.style.zIndex = '450'

    L.control.zoom({ position: 'topleft' }).addTo(instancia)

    // SVG en prediosPane permite que las áreas libres sin punto dejen pasar
    // clics y hover hacia zonasPane (350) debajo.
    lienzoInmuebles = L.svg({ padding: 0.5, pane: 'prediosPane' })
    capaInmuebles = L.layerGroup().addTo(instancia)
    mapa = instancia

    // Las etiquetas de zona son botones HTML dentro de un `divIcon`; la
    // delegación mantiene el teclado y evita registrar 14 listeners de Leaflet.
    /** @param {MouseEvent} evento */
    const alClicEtiqueta = (evento) => {
      const objetivo =
        evento.target instanceof Element ? evento.target.closest('.zb-chip-zona') : null
      if (!(objetivo instanceof HTMLElement)) return
      const id = objetivo.dataset.zona
      if (!id) return
      evento.stopPropagation()
      territorio.seleccionarZona(id)
    }
    instancia.getContainer().addEventListener('click', alClicEtiqueta)

    const observador = new ResizeObserver(() => instancia.invalidateSize())
    observador.observe(contenedor)

    return () => {
      observador.disconnect()
      instancia.getContainer().removeEventListener('click', alClicEtiqueta)
      instancia.remove()
      mapa = null
      capaZonas = null
      capaInmuebles = null
      capaEtiquetas = null
      lienzoInmuebles = null
    }
  })

  // Zonas y cauces: se reconstruyen al cambiar el GeoJSON o la zona activa.
  $effect(() => {
    const instancia = mapa
    const geojson = territorio.geojson
    const zonaActiva = territorio.zonaActiva
    const esPublico = territorio.esPublico
    const visibles = new Set(territorio.zonasPublicas.map((zona) => zona.id_zona))
    if (!instancia) return

    if (capaZonas) {
      instancia.removeLayer(capaZonas)
      capaZonas = null
    }

    const capa = L.geoJSON(geojson, {
      pane: 'zonasPane',
      interactive: true,
      filter: (feature) => {
        if (!esPublico) return true
        if (esCauce(feature)) return true
        const id = feature?.properties?.id_zona
        return !id || visibles.has(id)
      },
      style: (feature) => estiloZona(feature, zonaActiva === feature?.properties?.id_zona),
      onEachFeature: (feature, layer) => {
        layer.bindTooltip(htmlZona(feature), {
          className: 'zb-tooltip',
          sticky: true,
          direction: 'top',
        })

        layer.on('mouseover', () => {
          if (!esCauce(feature)) {
            layer.setStyle({ weight: 2.5, fillOpacity: 0.26 })
          }
          layer.bringToFront()
        })
        layer.on('mouseout', () => restablecerEstilo(layer))
        layer.on('click', () => {
          const id = feature?.properties?.id_zona
          if (!id) return
          if (esPublico) {
            territorio.seleccionarZona(id)
          } else if (territorio.filtros.idZona === id) {
            territorio.fijarFiltro('idZona', '')
          } else {
            territorio.fijarFiltro('idZona', id)
          }
        })
      },
    }).addTo(instancia)

    capaZonas = capa
  })

  // Inmuebles filtrados, renderizados en SVG dentro de prediosPane para dejar
  // pasar clics hacia zonasPane en las áreas libres sin punto.
  // La consulta pública nunca dibuja predios individuales.
  $effect(() => {
    const instancia = mapa
    const lista = territorio.filtrados
    const seleccionado = territorio.seleccionadoId
    const esPublico = territorio.esPublico
    if (!instancia || !capaInmuebles || !lienzoInmuebles) return

    capaInmuebles.clearLayers()
    if (esPublico) return

    /** @type {L.CircleMarker | null} */
    let marcadorActivo = null

    for (const inmueble of lista) {
      const lat = Number(inmueble.latitud)
      const lon = Number(inmueble.longitud)
      if (!Number.isFinite(lat) || !Number.isFinite(lon)) continue

      const nivel = estiloNivel(inmueble.nivel)
      const activo = inmueble.id_inmueble === seleccionado
      const marcador = L.circleMarker([lat, lon], {
        pane: 'prediosPane',
        renderer: lienzoInmuebles,
        radius: activo ? 8.5 : nivel.clave === 'Crítico' ? 7 : 5.5,
        color: activo ? '#1d4ed8' : '#ffffff',
        weight: activo ? 3 : 1.5,
        opacity: 1,
        fillColor: nivel.color,
        fillOpacity: 0.92,
      })

      marcador.bindTooltip(htmlInmueble(inmueble), {
        className: 'zb-tooltip',
        direction: 'top',
        offset: [0, -4],
      })
      marcador.on('click', (e) => {
        L.DomEvent.stopPropagation(e)
        territorio.seleccionar(inmueble.id_inmueble)
      })
      marcador.addTo(capaInmuebles)
      marcador.bringToFront()
      if (activo) marcadorActivo = marcador
    }

    if (marcadorActivo) {
      marcadorActivo.bringToFront()
    }
  })

  // Al elegir una zona, encuadra sus polígonos.
  $effect(() => {
    const instancia = mapa
    const idZona = territorio.zonaActiva
    if (!instancia || !capaZonas) return
    if (!idZona) {
      zonaPrevia = ''
      return
    }
    if (idZona === zonaPrevia) return
    zonaPrevia = idZona

    const capasZona = []
    capaZonas.eachLayer((capa) => {
      const feature = /** @type {any} */ (capa).feature
      if (feature?.properties?.id_zona === idZona && !esCauce(feature)) capasZona.push(capa)
    })
    if (capasZona.length > 0) {
      const grupo = L.featureGroup(capasZona)
      instancia.flyToBounds(grupo.getBounds(), { padding: [32, 32], maxZoom: 15, duration: 0.6 })
    }
  })

  // Etiquetas flotantes por zona: código + medida recomendada (solo público).
  // Se separan verticalmente cuando dos centros caen muy cerca en pantalla.
  $effect(() => {
    const instancia = mapa
    const geojson = territorio.geojson
    const visibles = territorio.zonasPublicas
    const esPublico = territorio.esPublico
    const activa = territorio.zonaSeleccionada
    if (!instancia) return

    if (capaEtiquetas) {
      instancia.removeLayer(capaEtiquetas)
      capaEtiquetas = null
    }
    if (!esPublico || !Array.isArray(geojson.features)) return

    /** @type {Map<string, any>} */
    const limites = new Map()
    for (const feature of geojson.features) {
      if (esCauce(feature)) continue
      const id = feature?.properties?.id_zona
      if (!id) continue
      const capa = L.geoJSON(feature)
      const bounds = capa.getBounds()
      const previo = limites.get(id)
      limites.set(id, previo ? previo.extend(bounds) : bounds)
    }

    const crear = () => {
      if (capaEtiquetas) {
        instancia.removeLayer(capaEtiquetas)
        capaEtiquetas = null
      }

      /** @type {{ x: number, y: number }[]} */
      const ocupados = []
      const grupo = L.layerGroup()

      // Orden espacial (arriba → abajo): evita que un id temprano empuje
      // etiquetas lejanas y mantiene cada chip cerca de su polígono.
      const entradas = visibles
        .map((zona) => {
          const bounds = limites.get(zona.id_zona)
          if (!bounds) return null
          return {
            zona,
            bounds,
            centro: instancia.latLngToContainerPoint(bounds.getCenter()),
          }
        })
        .filter((entrada) => entrada !== null)
        .sort((a, b) => a.centro.y - b.centro.y || a.centro.x - b.centro.x)

      for (const { zona, bounds, centro } of entradas) {
        const id = zona.id_zona
        let y = centro.y
        for (let intento = 0; intento < 24; intento += 1) {
          const salto =
            intento === 0
              ? 0
              : (intento % 2 === 1 ? -1 : 1) * Math.ceil(intento / 2) * ALTO_ETIQUETA
          const candidato = centro.y + salto
          const choca = ocupados.some(
            (punto) =>
              Math.abs(punto.x - centro.x) < ANCHO_ETIQUETA &&
              Math.abs(punto.y - candidato) < ALTO_ETIQUETA,
          )
          if (!choca) {
            y = candidato
            ocupados.push({ x: centro.x, y })
            break
          }
        }

        const medida = etiquetaMedidaCorta(zona.medida_recomendada)
        const clases = ['zb-chip-zona', `zb-chip-${claseMedida(zona?.medida_recomendada)}`]
        if (id === activa) clases.push('activo')
        const html = `<button type="button" class="${clases.join(' ')}" data-zona="${escapar(
          id,
        )}" title="${escapar(zona?.nombre_zona ?? id)}"><span class="zb-chip-id">${escapar(
          id,
        )}</span><span class="zb-chip-sep" aria-hidden="true">·</span><span class="zb-chip-medida">${escapar(
          medida,
        )}</span></button>`

        const destino = instancia.containerPointToLatLng(L.point(centro.x, y))
        if (Math.abs(y - centro.y) > 1) {
          const ancla = bounds.getCenter()
          L.polyline([ancla, destino], {
            color: '#475569',
            weight: 1.2,
            opacity: 0.5,
            dashArray: '2 3',
            interactive: false,
          }).addTo(grupo)
          L.circleMarker(ancla, {
            radius: 2.2,
            stroke: false,
            fillColor: '#475569',
            fillOpacity: 0.8,
            interactive: false,
          }).addTo(grupo)
        }

        L.marker(destino, {
          icon: L.divIcon({ className: 'zb-chip-ancla', html, iconSize: [0, 0] }),
          interactive: true,
          keyboard: false,
          zIndexOffset: 600,
        }).addTo(grupo)
      }

      grupo.addTo(instancia)
      capaEtiquetas = grupo
    }

    crear()
    instancia.on('zoomend', crear)
    return () => instancia.off('zoomend', crear)
  })

  // Al abrir el detalle, vuela al inmueble dejando espacio para la hoja lateral.
  $effect(() => {
    const instancia = mapa
    const seleccionado = territorio.seleccionado
    const abierto = territorio.seleccionadoId
    const enfoque = territorio.enfoque
    if (!instancia || !seleccionado || enfoque < 0) return

    const lat = Number(seleccionado.latitud)
    const lon = Number(seleccionado.longitud)
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) return

    instancia.flyToBounds(L.latLng(lat, lon).toBounds(320), {
      maxZoom: 16,
      duration: 0.6,
      paddingTopLeft: [56, 56],
      paddingBottomRight: [abierto ? 452 : 56, 56],
    })
  })

  const totalFiltrado = $derived(territorio.filtrados.length)
  const totalZonas = $derived(territorio.zonasPublicas.length)
</script>

<div class="mapa-envoltura">
  <div
    bind:this={contenedor}
    class="mapa"
    role="application"
    aria-label={territorio.esPublico
      ? 'Mapa de las 14 zonas de amenaza de Barranquilla con la medida recomendada por zona'
      : 'Mapa de riesgo territorial de Barranquilla con zonas de amenaza e inmuebles priorizados'}
  ></div>

  <div class="leyenda" aria-hidden="true">
    {#if territorio.esPublico}
      <p class="leyenda-titulo zb-label-sm">Amenaza de la zona</p>
      <ul class="leyenda-lista leyenda-zonas">
        <li><span class="cuadro" style:background-color={COLOR_NIVEL_AMENAZA.alta}></span>Alta</li>
        <li><span class="cuadro" style:background-color={COLOR_NIVEL_AMENAZA.media}></span>Media</li>
        <li><span class="cuadro" style:background-color={COLOR_NIVEL_AMENAZA.baja}></span>Baja</li>
        <li><span class="linea"></span>Cauce</li>
      </ul>
      <div class="leyenda-separador"></div>
      <p class="leyenda-nota zb-label-sm">
        Cada etiqueta indica la medida recomendada. Toca una zona para ver su resumen.
      </p>
    {:else}
      <p class="leyenda-titulo zb-label-sm">Nivel de riesgo</p>
      <ul class="leyenda-lista">
        {#each Object.values(NIVELES).filter((nivel) => nivel.clave !== 'Sin dato') as nivel (nivel.clave)}
          <li>
            <span class="punto" style:background-color={nivel.color}></span>
            {nivel.clave}
          </li>
        {/each}
      </ul>
      <div class="leyenda-separador"></div>
      <p class="leyenda-titulo zb-label-sm">Zona por amenaza</p>
      <ul class="leyenda-lista leyenda-zonas">
        <li><span class="cuadro" style:background-color={COLOR_NIVEL_AMENAZA.alta}></span>Alta</li>
        <li><span class="cuadro" style:background-color={COLOR_NIVEL_AMENAZA.media}></span>Media</li>
        <li><span class="cuadro" style:background-color={COLOR_NIVEL_AMENAZA.baja}></span>Baja</li>
        <li><span class="linea"></span>Cauce</li>
      </ul>
    {/if}
  </div>

  <div class="acciones">
    <Button variant="filled" size="s" iconType="left" onclick={centrar}>
      <Icon icon={iconCentrar} size={18} />
      Centrar
    </Button>
  </div>

  <p class="resumen-visible">
    {territorio.esPublico
      ? `${numero(totalZonas)} zonas visibles`
      : `${numero(totalFiltrado)} inmuebles visibles`}
  </p>
  <p class="sr-only">
    {#if territorio.esPublico}
      El mapa muestra {numero(totalZonas)} zonas de amenaza con su medida recomendada. Usa el
      botón Centrar para encuadrar el territorio.
    {:else}
      El mapa muestra {numero(totalFiltrado)} inmuebles filtrados y las 14 zonas de amenaza del
      territorio. Usa el botón Centrar para encuadrar los resultados.
    {/if}
  </p>
</div>

<style>
  .mapa-envoltura {
    position: relative;
    height: 100%;
    min-height: 480px;
    border-radius: var(--zb-radius-lg);
    overflow: hidden;
    background-color: var(--m3c-surface-container-low);
  }

  .mapa {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
  }

  .leyenda {
    position: absolute;
    left: var(--zb-space-md);
    bottom: var(--zb-space-md);
    z-index: 800;
    min-width: 208px;
    padding: 12px 14px;
    border-radius: var(--zb-radius-md);
    background-color: color-mix(in srgb, var(--m3c-surface-container-lowest) 94%, transparent);
    border: 1px solid var(--m3c-outline-variant);
    box-shadow: var(--zb-shadow-flotante);
    color: var(--m3c-on-surface);
    pointer-events: none;
  }

  .leyenda-titulo {
    text-transform: uppercase;
    letter-spacing: 0.4px;
    color: var(--m3c-on-surface-variant);
    margin-bottom: 6px;
  }

  .leyenda-lista {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 4px 10px;
    font-family: var(--zb-font-body);
    font-size: 12px;
    line-height: 16px;
  }

  .leyenda-lista li {
    display: flex;
    align-items: center;
    gap: 6px;
    white-space: nowrap;
  }

  .punto {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    border: 1.5px solid #fff;
    flex-shrink: 0;
  }

  .cuadro {
    width: 12px;
    height: 12px;
    border-radius: 3px;
    opacity: 0.35;
    border: 1.5px solid currentColor;
    flex-shrink: 0;
  }

  .linea {
    width: 14px;
    height: 0;
    border-top: 2px dashed var(--zb-cauce);
    flex-shrink: 0;
  }

  .leyenda-separador {
    height: 1px;
    margin: 10px 0;
    background-color: var(--m3c-outline-variant);
  }

  .leyenda-nota {
    max-width: 210px;
    color: var(--m3c-on-surface-variant);
    line-height: 14px;
  }

  .acciones {
    position: absolute;
    top: var(--zb-space-md);
    right: var(--zb-space-md);
    z-index: 800;
  }

  .acciones :global(svg) {
    flex-shrink: 0;
  }

  .resumen-visible {
    position: absolute;
    top: var(--zb-space-md);
    left: 60px;
    z-index: 800;
    margin: 0;
    padding: 4px 10px;
    border-radius: var(--zb-radius-full);
    background-color: color-mix(in srgb, var(--m3c-surface-container-lowest) 92%, transparent);
    border: 1px solid var(--m3c-outline-variant);
    color: var(--m3c-on-surface-variant);
    font-family: var(--zb-font-body);
    font-size: 11px;
    font-weight: 500;
    letter-spacing: 0.4px;
    font-variant-numeric: tabular-nums;
    pointer-events: none;
  }

  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
    border: 0;
  }
</style>

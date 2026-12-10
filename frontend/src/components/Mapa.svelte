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
  } from '../lib/etiquetas.js'
  import { localidadCorta, numero, puntaje, texto } from '../lib/formato.js'
  import { territorio } from '../state/territorio.svelte.js'

  const CENTRO = [10.985, -74.8]
  const ZOOM_INICIAL = 12
  const ZOOM_MAXIMO = 19
  const COLOR_CAUCE = '#2563eb'

  /** @type {HTMLElement | null} */
  let contenedor = $state.raw(null)
  /** @type {L.Map | null} */
  let mapa = $state.raw(null)
  /** @type {L.GeoJSON | null} */
  let capaZonas = null
  /** @type {L.LayerGroup | null} */
  let capaInmuebles = null
  /** @type {L.Canvas | null} */
  let lienzoInmuebles = null
  let zonaPrevia = ''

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
    capa.setStyle(estiloZona(feature, territorio.filtros.idZona === feature?.properties?.id_zona))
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

    instancia.createPane('rotulos')
    const paneRotulos = instancia.getPane('rotulos')
    if (paneRotulos) {
      paneRotulos.style.zIndex = '450'
      paneRotulos.style.pointerEvents = 'none'
    }
    L.tileLayer(
      'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}',
      { pane: 'rotulos', maxZoom: ZOOM_MAXIMO },
    ).addTo(instancia)

    L.control.zoom({ position: 'topleft' }).addTo(instancia)

    lienzoInmuebles = L.canvas({ padding: 0.5 })
    capaInmuebles = L.layerGroup().addTo(instancia)
    mapa = instancia

    const observador = new ResizeObserver(() => instancia.invalidateSize())
    observador.observe(contenedor)

    return () => {
      observador.disconnect()
      instancia.remove()
      mapa = null
      capaZonas = null
      capaInmuebles = null
      lienzoInmuebles = null
    }
  })

  // Zonas y cauces: se reconstruyen al cambiar el GeoJSON o la zona activa.
  $effect(() => {
    const instancia = mapa
    const geojson = territorio.geojson
    const zonaActiva = territorio.filtros.idZona
    if (!instancia) return

    if (capaZonas) {
      instancia.removeLayer(capaZonas)
      capaZonas = null
    }

    const capa = L.geoJSON(geojson, {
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
          if (territorio.filtros.idZona === id) {
            territorio.fijarFiltro('idZona', '')
          } else {
            territorio.fijarFiltro('idZona', id)
          }
        })
      },
    }).addTo(instancia)

    capaZonas = capa
  })

  // Inmuebles filtrados, en un renderer de canvas para sostener 910 puntos.
  $effect(() => {
    const instancia = mapa
    const lista = territorio.filtrados
    const seleccionado = territorio.seleccionadoId
    if (!instancia || !capaInmuebles || !lienzoInmuebles) return

    capaInmuebles.clearLayers()

    for (const inmueble of lista) {
      const lat = Number(inmueble.latitud)
      const lon = Number(inmueble.longitud)
      if (!Number.isFinite(lat) || !Number.isFinite(lon)) continue

      const nivel = estiloNivel(inmueble.nivel)
      const activo = inmueble.id_inmueble === seleccionado
      const marcador = L.circleMarker([lat, lon], {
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
      marcador.on('click', () => territorio.seleccionar(inmueble.id_inmueble))
      marcador.addTo(capaInmuebles)
    }
  })

  // Al elegir una zona, encuadra sus polígonos.
  $effect(() => {
    const instancia = mapa
    const idZona = territorio.filtros.idZona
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
</script>

<div class="mapa-envoltura">
  <div
    bind:this={contenedor}
    class="mapa"
    role="application"
    aria-label="Mapa de riesgo territorial de Barranquilla con zonas de amenaza e inmuebles priorizados"
  ></div>

  <div class="leyenda" aria-hidden="true">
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
  </div>

  <div class="acciones">
    <Button variant="filled" size="s" iconType="left" onclick={centrar}>
      <Icon icon={iconCentrar} size={18} />
      Centrar
    </Button>
  </div>

  <p class="resumen-visible">{numero(totalFiltrado)} inmuebles visibles</p>
  <p class="sr-only">
    El mapa muestra {numero(totalFiltrado)} inmuebles filtrados y las 14 zonas de amenaza del
    territorio. Usa el botón Centrar para encuadrar los resultados.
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

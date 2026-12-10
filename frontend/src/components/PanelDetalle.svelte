<script>
  import { fly } from 'svelte/transition'
  import { tick } from 'svelte'
  import { Button, Icon } from 'm3-svelte'
  import iconCerrar from '@ktibow/iconset-material-symbols/close.js'
  import iconCentrar from '@ktibow/iconset-material-symbols/my-location.js'
  import iconAgua from '@ktibow/iconset-material-symbols/water-drop.js'
  import iconLadera from '@ktibow/iconset-material-symbols/landscape.js'
  import iconCasa from '@ktibow/iconset-material-symbols/home-work.js'
  import iconGrupo from '@ktibow/iconset-material-symbols/groups.js'
  import iconCheck from '@ktibow/iconset-material-symbols/check-circle.js'
  import { estiloNivel, etiquetaAmenaza } from '../lib/etiquetas.js'
  import { decimal, fechaCorta, localidadCorta, numero, puntaje, siNo, texto } from '../lib/formato.js'
  import { territorio } from '../state/territorio.svelte.js'

  /** @type {HTMLButtonElement | null} */
  let botonCerrar = $state.raw(null)

  const inmueble = $derived(territorio.seleccionado)
  const nivel = $derived(estiloNivel(inmueble?.nivel))
  const razones = $derived(Array.isArray(inmueble?.top_razones) ? inmueble.top_razones : [])
  const reducirMovimiento =
    typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

  /**
   * Icono asociado a la razón explicable.
   * @param {string} razon
   */
  function iconoRazon(razon) {
    const textoRazon = String(razon ?? '').toLowerCase()
    if (textoRazon.includes('cauce') || textoRazon.includes('inundaci')) return iconAgua
    if (
      textoRazon.includes('pendiente') ||
      textoRazon.includes('ladera') ||
      textoRazon.includes('deslizamiento')
    ) {
      return iconLadera
    }
    if (textoRazon.includes('estructural') || textoRazon.includes('material')) return iconCasa
    if (
      textoRazon.includes('persona') ||
      textoRazon.includes('vulnerable') ||
      textoRazon.includes('sisb')
    ) {
      return iconGrupo
    }
    return iconCheck
  }

  $effect(() => {
    if (!inmueble) return
    tick().then(() => botonCerrar?.focus())
  })

  /** @param {KeyboardEvent} evento */
  function manejarTecla(evento) {
    if (evento.key !== 'Escape' || !inmueble) return
    evento.preventDefault()
    territorio.cerrarDetalle()
  }

  const atributos = $derived(
    inmueble
      ? [
          ['Dirección', texto(inmueble.direccion_aprox)],
          ['Localidad', localidadCorta(inmueble.localidad)],
          ['Zona', `${texto(inmueble.id_zona)} · ${texto(inmueble.nombre_zona)}`],
          ['Amenaza', etiquetaAmenaza(inmueble.tipo_amenaza)],
          ['Nivel de amenaza', texto(inmueble.nivel_amenaza)],
          ['Ocupación', texto(inmueble.tipo_ocupacion)],
          ['Tenencia', texto(inmueble.tenencia_pred)],
          ['SISBÉN', texto(inmueble.grupo_sisben_pred)],
          ['Material', texto(inmueble.material_predominante)],
          ['Estado estructural', texto(inmueble.estado_estructural)],
          ['Pisos', numero(inmueble.num_pisos)],
          ['Año de construcción', numero(inmueble.anio_construccion_aprox)],
          ['Hogares', numero(inmueble.num_hogares)],
          ['Personas', numero(inmueble.num_personas)],
          ['Menores de 5', numero(inmueble.menores_5)],
          ['Adultos mayores', numero(inmueble.adultos_mayores)],
          ['Discapacidad', numero(inmueble.personas_discapacidad)],
          ['Distancia al cauce', `${decimal(inmueble.distancia_cauce_m)} m`],
          ['Pendiente', `${decimal(inmueble.pendiente_terreno_pct)} %`],
          ['Eventos previos', numero(inmueble.eventos_previos)],
          ['Última visita', fechaCorta(inmueble.fecha_ultima_visita)],
          ['Obra 2026', siNo(inmueble.es_construccion_2026)],
          ['Visita 2026 pendiente', siNo(inmueble.alerta_2026_sin_visita)],
        ]
      : [],
  )
</script>

<svelte:window onkeydown={manejarTecla} />

{#if inmueble}
  <button
    type="button"
    class="fondo-hoja"
    aria-label="Cerrar detalle del inmueble"
    onclick={() => territorio.cerrarDetalle()}
  ></button>
  <div
    class="hoja zb-scroll"
    role="dialog"
    aria-modal="false"
    aria-labelledby="detalle-titulo"
    in:fly={{ x: 48, duration: reducirMovimiento ? 0 : 250, opacity: 0.4 }}
  >
    <header class="hoja-cabecera">
      <div class="hoja-titulos">
        <p class="zb-label-sm etiqueta">Inmueble priorizado</p>
        <h2 id="detalle-titulo" class="zb-headline-md identificador zb-num">
          {texto(inmueble.id_inmueble)}
        </h2>
        <p class="zb-body-sm contexto">
          {texto(inmueble.barrio)} · {localidadCorta(inmueble.localidad)}
        </p>
      </div>
      <button
        bind:this={botonCerrar}
        type="button"
        class="boton-icono"
        aria-label="Cerrar detalle del inmueble"
        onclick={() => territorio.cerrarDetalle()}
      >
        <Icon icon={iconCerrar} size={20} />
      </button>
    </header>

    <section class="bloque-puntaje" aria-label="Puntaje de riesgo">
      <p class="puntaje zb-num">
        {puntaje(inmueble.puntaje)}<span class="puntaje-base">/100</span>
      </p>
      <div class="puntaje-meta">
        <span class="pill zb-label-md" style:background-color={nivel.fondo} style:color={nivel.texto}>
          {nivel.clave}
        </span>
        <span class="zb-label-sm posicion zb-num">
          Posición #{numero(inmueble.posicion_priorizacion)}
        </span>
      </div>
    </section>

    <section class="bloque" aria-labelledby="detalle-razones">
      <h3 id="detalle-razones" class="zb-title-sm titulo-bloque">
        ¿Por qué es {nivel.clave.toLowerCase()}?
      </h3>
      {#if razones.length > 0}
        <ul class="razones">
          {#each razones as razon, indice (indice)}
            <li class="razon">
              <span class="razon-icono" style:background-color={nivel.fondo} style:color={nivel.texto}>
                <Icon icon={iconoRazon(razon)} size={18} />
              </span>
              <span class="zb-body-md">{razon}</span>
            </li>
          {/each}
        </ul>
      {:else}
        <p class="zb-body-md vacio">Sin razones explicables registradas.</p>
      {/if}
    </section>

    <section class="bloque" aria-labelledby="detalle-atributos">
      <h3 id="detalle-atributos" class="zb-title-sm titulo-bloque">Atributos del predio</h3>
      <dl class="atributos">
        {#each atributos as [etiqueta, valor] (etiqueta)}
          <div class="atributo">
            <dt class="zb-label-sm">{etiqueta}</dt>
            <dd class="zb-body-sm zb-num">{valor}</dd>
          </div>
        {/each}
      </dl>
    </section>

    <footer class="hoja-pie">
      <Button variant="tonal" iconType="left" onclick={() => territorio.centrarSeleccion()}>
        <Icon icon={iconCentrar} size={18} />
        Centrar en el mapa
      </Button>
    </footer>
  </div>
{/if}

<style>
  .hoja {
    position: absolute;
    top: var(--zb-space-md);
    right: var(--zb-space-md);
    bottom: var(--zb-space-md);
    z-index: 900;
    width: 404px;
    max-width: calc(100% - 2 * var(--zb-space-md));
    display: flex;
    flex-direction: column;
    gap: var(--zb-space-lg);
    padding: var(--zb-space-xl);
    border-radius: var(--zb-radius-xl);
    background-color: var(--m3c-surface-container-lowest);
    box-shadow: var(--zb-elevacion-3);
    overflow-y: auto;
  }

  .fondo-hoja {
    display: none;
  }

  .hoja-cabecera {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: var(--zb-space-md);
  }

  .hoja-titulos {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
  }

  .etiqueta {
    text-transform: uppercase;
    letter-spacing: 0.4px;
    color: var(--m3c-on-surface-variant);
  }

  .identificador {
    color: var(--m3c-on-surface);
  }

  .contexto {
    color: var(--m3c-on-surface-variant);
  }

  .boton-icono {
    display: grid;
    place-items: center;
    width: 40px;
    height: 40px;
    border: none;
    border-radius: var(--zb-radius-full);
    background: transparent;
    color: var(--m3c-on-surface-variant);
    cursor: pointer;
    flex-shrink: 0;
    transition: background-color var(--zb-motion-estado);
  }

  .boton-icono:hover {
    background-color: var(--m3c-surface-container);
    color: var(--m3c-on-surface);
  }

  .bloque-puntaje {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--zb-space-md);
    padding: var(--zb-space-md) var(--zb-space-lg);
    border-radius: var(--zb-radius-lg);
    background-color: var(--m3c-surface-container-low);
  }

  .puntaje {
    font-family: var(--zb-font-display);
    font-size: 40px;
    font-weight: 700;
    line-height: 44px;
    letter-spacing: -0.5px;
    color: var(--m3c-on-surface);
  }

  .puntaje-base {
    font-size: 15px;
    font-weight: 500;
    letter-spacing: 0;
    color: var(--m3c-on-surface-variant);
    margin-left: 2px;
  }

  .puntaje-meta {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 6px;
  }

  .pill {
    padding: 3px 12px;
    border-radius: var(--zb-radius-full);
    font-weight: 600;
  }

  .posicion {
    color: var(--m3c-on-surface-variant);
  }

  .bloque {
    display: flex;
    flex-direction: column;
    gap: var(--zb-space-sm);
  }

  .titulo-bloque {
    color: var(--m3c-on-surface);
  }

  .razones {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: var(--zb-space-sm);
  }

  .razon {
    display: flex;
    align-items: flex-start;
    gap: var(--zb-space-sm);
    color: var(--m3c-on-surface);
  }

  .razon-icono {
    display: grid;
    place-items: center;
    width: 32px;
    height: 32px;
    border-radius: var(--zb-radius-full);
    flex-shrink: 0;
  }

  .atributos {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: var(--zb-space-sm) var(--zb-space-md);
    margin: 0;
  }

  .atributo {
    display: flex;
    flex-direction: column;
    gap: 1px;
    min-width: 0;
  }

  .atributo dt {
    color: var(--m3c-on-surface-variant);
  }

  .atributo dd {
    margin: 0;
    color: var(--m3c-on-surface);
    overflow-wrap: anywhere;
  }

  .vacio {
    color: var(--m3c-on-surface-variant);
  }

  .hoja-pie {
    display: flex;
    margin-top: auto;
    padding-top: var(--zb-space-sm);
  }

  @media (max-width: 640px) {
    .fondo-hoja {
      display: block;
      position: fixed;
      inset: 0;
      z-index: 999;
      width: 100%;
      height: 100%;
      padding: 0;
      border: 0;
      background: rgba(15, 23, 42, 0.38);
      cursor: pointer;
    }

    .hoja {
      position: fixed;
      inset: auto 0 0;
      z-index: 1000;
      width: 100%;
      max-width: none;
      max-height: 78vh;
      padding: var(--zb-space-md) var(--zb-space-md)
        calc(var(--zb-space-md) + env(safe-area-inset-bottom));
      border-radius: 28px 28px 0 0;
      gap: var(--zb-space-md);
    }

    .hoja::before {
      content: '';
      align-self: center;
      width: 32px;
      height: 4px;
      margin-bottom: calc(-1 * var(--zb-space-xs));
      border-radius: var(--zb-radius-full);
      background-color: var(--m3c-outline-variant);
    }
  }
</style>

<script>
  import { fly } from 'svelte/transition'
  import { tick } from 'svelte'
  import { Button, Icon } from 'm3-svelte'
  import iconCerrar from '@ktibow/iconset-material-symbols/close.js'
  import iconPlan from '@ktibow/iconset-material-symbols/map.js'
  import {
    estiloMedida,
    etiquetaAmenaza,
    etiquetaMedidaCorta,
    orientacionesPreventivas,
  } from '../lib/etiquetas.js'
  import { localidadCorta, numero, texto } from '../lib/formato.js'
  import { territorio } from '../state/territorio.svelte.js'

  /** @type {HTMLButtonElement | null} */
  let botonCerrar = $state.raw(null)

  const zona = $derived(territorio.zonaDetalle)
  const estilo = $derived(estiloMedida(zona?.medida_recomendada))
  const orientaciones = $derived(orientacionesPreventivas(zona?.tipo_amenaza))
  const reduccion = $derived(
    Math.max(0, (Number(zona?.criticos_antes) || 0) - (Number(zona?.criticos_despues) || 0)),
  )
  const reducirMovimiento =
    typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

  $effect(() => {
    if (!zona) return
    tick().then(() => botonCerrar?.focus())
  })

  /** @param {KeyboardEvent} evento */
  function manejarTecla(evento) {
    if (evento.key !== 'Escape' || !zona) return
    evento.preventDefault()
    territorio.cerrarZona()
  }
</script>

<svelte:window onkeydown={manejarTecla} />

{#if zona}
  <button
    type="button"
    class="fondo-hoja"
    aria-label="Cerrar resumen de la zona"
    onclick={() => territorio.cerrarZona()}
  ></button>
  <div
    class="hoja zb-scroll"
    role="dialog"
    aria-modal="false"
    aria-labelledby="zona-titulo"
    in:fly={{ x: 48, duration: reducirMovimiento ? 0 : 250, opacity: 0.4 }}
  >
    <header class="hoja-cabecera">
      <div class="hoja-titulos">
        <p class="zb-label-sm etiqueta">Resumen zonal · Datos agregados</p>
        <h2 id="zona-titulo" class="zb-headline-md identificador zb-num">
          {texto(zona.id_zona)}
        </h2>
        <p class="zb-body-sm contexto">
          {texto(zona.nombre_zona)} · {localidadCorta(zona.localidad)}
        </p>
      </div>
      <button
        bind:this={botonCerrar}
        type="button"
        class="boton-icono"
        aria-label="Cerrar resumen de la zona"
        onclick={() => territorio.cerrarZona()}
      >
        <Icon icon={iconCerrar} size={20} />
      </button>
    </header>

    <section class="bloque-medida" aria-label="Medida recomendada">
      <div class="medida-texto">
        <p class="zb-label-sm">Acción programada</p>
        <p class="zb-title-md">{texto(zona.medida_recomendada)}</p>
      </div>
      <span
        class="pill zb-label-md"
        style:background-color={estilo.fondo}
        style:color={estilo.texto}
      >
        {etiquetaMedidaCorta(zona.medida_recomendada)}
      </span>
    </section>

    <section class="bloque" aria-labelledby="zona-amenaza">
      <h3 id="zona-amenaza" class="zb-title-sm titulo-bloque">Tipo de amenaza</h3>
      <p class="zb-body-md">{etiquetaAmenaza(zona.tipo_amenaza)}</p>
    </section>

    <section class="bloque" aria-labelledby="zona-cifras">
      <h3 id="zona-cifras" class="zb-title-sm titulo-bloque">Situación del sector</h3>
      <dl class="cifras">
        <div>
          <dt class="zb-label-sm">Inmuebles monitoreados</dt>
          <dd class="zb-num">{numero(zona.total_inmuebles)}</dd>
        </div>
        <div>
          <dt class="zb-label-sm">Críticos (antes)</dt>
          <dd class="zb-num">{numero(zona.criticos_antes)}</dd>
        </div>
        <div>
          <dt class="zb-label-sm">Altos (antes)</dt>
          <dd class="zb-num">{numero(zona.altos_antes)}</dd>
        </div>
      </dl>
    </section>

    <section class="bloque meta" aria-labelledby="zona-meta">
      <p id="zona-meta" class="zb-label-sm etiqueta">Meta de reducción</p>
      <p class="meta-valor zb-num">
        {numero(zona.criticos_antes)}
        <span class="flecha" aria-label="pasa a">→</span>
        {numero(zona.criticos_despues)}
        <span class="meta-unidad">críticos</span>
      </p>
      <p class="meta-detalle zb-body-sm zb-num">
        {numero(reduccion)} predios salen del nivel crítico con la intervención.
      </p>
    </section>

    <section class="bloque" aria-labelledby="zona-justificacion">
      <h3 id="zona-justificacion" class="zb-title-sm titulo-bloque">Justificación</h3>
      <p class="zb-body-md justificacion">{texto(zona.justificacion)}</p>
    </section>

    <section class="bloque" aria-labelledby="zona-orientacion">
      <h3 id="zona-orientacion" class="zb-title-sm titulo-bloque">Orientación preventiva</h3>
      <ul class="orientaciones">
        {#each orientaciones as orientacion, indice (indice)}
          <li>
            <span class="vineta" aria-hidden="true"></span>
            <span class="zb-body-sm">{orientacion}</span>
          </li>
        {/each}
      </ul>
    </section>

    <p class="privacidad zb-body-sm">
      Datos agregados por zona. No se muestran predios individuales, hogares ni datos personales.
    </p>

    <footer class="hoja-pie">
      <Button variant="tonal" iconType="left" onclick={() => territorio.cambiarVista('plan')}>
        <Icon icon={iconPlan} size={18} />
        Ver plan público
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

  .bloque-medida {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--zb-space-md);
    padding: var(--zb-space-md) var(--zb-space-lg);
    border-radius: var(--zb-radius-lg);
    background-color: var(--m3c-surface-container-low);
  }

  .medida-texto {
    display: flex;
    flex-direction: column;
    gap: 1px;
    min-width: 0;
  }

  .medida-texto .zb-label-sm {
    color: var(--m3c-on-surface-variant);
  }

  .pill {
    padding: 3px 12px;
    border-radius: var(--zb-radius-full);
    font-weight: 600;
    white-space: nowrap;
    flex-shrink: 0;
  }

  .bloque {
    display: flex;
    flex-direction: column;
    gap: var(--zb-space-sm);
  }

  .titulo-bloque {
    color: var(--m3c-on-surface);
  }

  .cifras {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: var(--zb-space-sm);
    margin: 0;
  }

  .cifras div {
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding: var(--zb-space-sm) var(--zb-space-md);
    border-radius: var(--zb-radius-md);
    background-color: var(--m3c-surface-container-low);
    min-width: 0;
  }

  .cifras dt {
    color: var(--m3c-on-surface-variant);
  }

  .cifras dd {
    margin: 0;
    font-family: var(--zb-font-display);
    font-size: 20px;
    font-weight: 700;
    line-height: 28px;
    color: var(--m3c-on-surface);
  }

  .meta {
    padding: var(--zb-space-md) var(--zb-space-lg);
    border-radius: var(--zb-radius-lg);
    background-color: var(--m3c-primary-container-subtle);
  }

  .meta .etiqueta {
    color: var(--m3c-on-primary-container);
  }

  .meta-valor {
    display: flex;
    align-items: baseline;
    gap: 6px;
    font-family: var(--zb-font-display);
    font-size: 28px;
    font-weight: 700;
    line-height: 36px;
    color: var(--m3c-on-surface);
  }

  .flecha {
    color: var(--m3c-primary);
  }

  .meta-unidad {
    font-family: var(--zb-font-body);
    font-size: 13px;
    font-weight: 500;
    color: var(--m3c-on-surface-variant);
  }

  .meta-detalle {
    color: var(--m3c-on-surface-variant);
  }

  .justificacion {
    color: var(--m3c-on-surface-variant);
  }

  .orientaciones {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: var(--zb-space-sm);
  }

  .orientaciones li {
    display: flex;
    align-items: flex-start;
    gap: var(--zb-space-sm);
    color: var(--m3c-on-surface);
  }

  .vineta {
    width: 6px;
    height: 6px;
    margin-top: 5px;
    border-radius: 50%;
    background-color: var(--m3c-primary);
    flex-shrink: 0;
  }

  .privacidad {
    padding-top: var(--zb-space-sm);
    border-top: 1px solid var(--m3c-surface-container);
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

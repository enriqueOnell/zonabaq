<script>
  import { Chip, Icon } from 'm3-svelte'
  import iconMapa from '@ktibow/iconset-material-symbols/map.js'
  import {
    MEDIDAS,
    coincideMedida,
    estiloMedida,
    etiquetaAmenaza,
  } from '../lib/etiquetas.js'
  import { localidadCorta, numero, texto } from '../lib/formato.js'
  import { territorio } from '../state/territorio.svelte.js'

  /** @type {'todas' | 'Reubicar' | 'Mitigar' | 'Vigilar' | 'Comunicar'} */
  let medida = $state('todas')

  const filas = $derived(
    [...territorio.plan]
      .filter((zona) => coincideMedida(zona.medida_recomendada, medida))
      .sort((a, b) => (Number(a.orden_intervencion) || 0) - (Number(b.orden_intervencion) || 0)),
  )

  /**
   * @param {string} idZona
   */
  function verEnMapa(idZona) {
    territorio.fijarFiltro('idZona', idZona)
    territorio.cambiarVista('mapa')
  }
</script>

<section class="plan" aria-labelledby="titulo-plan">
  <header class="plan-cabecera">
    <div>
      <h1 id="titulo-plan" class="zb-headline-lg">Plan de Prevención Territorial</h1>
      <p class="zb-body-md subtitulo">
        {numero(territorio.plan.length)} zonas priorizadas por orden de intervención.
      </p>
    </div>

    <div class="impacto" aria-label="Impacto esperado del plan">
      <p class="impacto-etiqueta zb-label-sm">Impacto esperado</p>
      <p class="impacto-valor zb-num">
        {numero(territorio.meta.criticosAntes)}
        <span class="flecha" aria-label="pasa a">→</span>
        {numero(territorio.meta.criticosDespues)}
        <span class="impacto-unidad">críticos</span>
      </p>
      <p class="impacto-detalle zb-body-sm zb-num">
        {numero(territorio.meta.personasSalen)} personas salen del nivel crítico
        (−{numero(territorio.meta.porcentaje)}%)
      </p>
    </div>
  </header>

  <div class="chips" role="group" aria-label="Filtrar por medida recomendada">
    {#each MEDIDAS as opcion (opcion.valor)}
      <Chip
        variant="general"
        selected={medida === opcion.valor}
        onclick={() => (medida = /** @type {any} */ (opcion.valor))}
      >
        {opcion.etiqueta}{opcion.valor === 'todas' ? ` (${territorio.plan.length})` : ''}
      </Chip>
    {/each}
  </div>

  {#if filas.length === 0}
    <div class="vacio">
      <p class="zb-title-md">No hay zonas con la medida seleccionada.</p>
      <p class="zb-body-md">Prueba con otra medida o vuelve a «Todas».</p>
    </div>
  {:else}
    <div class="tabla-envoltura zb-scroll">
      <table class="tabla">
        <caption class="sr-only">
          Plan de prevención por zona: orden, amenaza, medida recomendada, justificación, meta de
          reducción y personas que salen del nivel crítico.
        </caption>
        <thead>
          <tr>
            <th scope="col" class="col-orden">Orden</th>
            <th scope="col">Zona y localidad</th>
            <th scope="col">Amenaza</th>
            <th scope="col">Medida recomendada</th>
            <th scope="col" class="col-justificacion">Justificación principal</th>
            <th scope="col" class="col-meta">Meta</th>
            <th scope="col" class="col-personas">Personas</th>
            <th scope="col"><span class="sr-only">Acciones</span></th>
          </tr>
        </thead>
        <tbody>
          {#each filas as zona (zona.id_zona)}
            {@const estilo = estiloMedida(zona.medida_recomendada)}
            <tr>
              <td class="col-orden zb-num">
                <span class="orden">#{numero(zona.orden_intervencion)}</span>
              </td>
              <td>
                <div class="zona">
                  <span class="zona-id zb-title-sm zb-num">{texto(zona.id_zona)}</span>
                  <span class="zona-nombre zb-body-sm">{texto(zona.nombre_zona)}</span>
                  <span class="zona-localidad zb-label-sm">{localidadCorta(zona.localidad)}</span>
                </div>
              </td>
              <td>
                <span class="zb-body-sm">{etiquetaAmenaza(zona.tipo_amenaza)}</span>
              </td>
              <td>
                <span
                  class="medida zb-label-md"
                  style:background-color={estilo.fondo}
                  style:color={estilo.texto}
                >
                  {texto(zona.medida_recomendada)}
                </span>
              </td>
              <td class="col-justificacion">
                <p class="justificacion zb-body-sm">{texto(zona.justificacion)}</p>
              </td>
              <td class="col-meta">
                <span class="meta zb-body-sm zb-num">
                  <strong>{numero(zona.criticos_antes)}</strong>
                  <span aria-label="pasa a">→</span>
                  <strong>{numero(zona.criticos_despues)}</strong>
                  críticos
                </span>
              </td>
              <td class="col-personas zb-num">
                <span class="personas zb-body-sm">{numero(zona.personas_salen_critico)}</span>
              </td>
              <td class="col-accion">
                <button
                  type="button"
                  class="accion"
                  title={`Ver ${texto(zona.id_zona)} en el mapa`}
                  aria-label={`Ver ${texto(zona.id_zona)} en el mapa`}
                  onclick={() => verEnMapa(zona.id_zona)}
                >
                  <Icon icon={iconMapa} size={18} />
                </button>
              </td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  {/if}
</section>

<style>
  .plan {
    display: flex;
    flex-direction: column;
    gap: var(--zb-space-lg);
    width: 100%;
    max-width: 1200px;
    margin: 0 auto;
  }

  .plan-cabecera {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: var(--zb-space-lg);
    flex-wrap: wrap;
  }

  .subtitulo {
    color: var(--m3c-on-surface-variant);
    margin-top: 4px;
  }

  .impacto {
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding: var(--zb-space-md) var(--zb-space-lg);
    border-radius: var(--zb-radius-lg);
    background-color: var(--m3c-surface-container-lowest);
    min-width: 260px;
  }

  .impacto-etiqueta {
    text-transform: uppercase;
    letter-spacing: 0.4px;
    color: var(--m3c-on-surface-variant);
  }

  .impacto-valor {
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

  .impacto-unidad {
    font-family: var(--zb-font-body);
    font-size: 13px;
    font-weight: 500;
    color: var(--m3c-on-surface-variant);
  }

  .impacto-detalle {
    color: var(--m3c-on-surface-variant);
  }

  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: var(--zb-space-sm);
  }

  .tabla-envoltura {
    overflow-x: auto;
    border-radius: var(--zb-radius-lg);
    background-color: var(--m3c-surface-container-lowest);
  }

  .tabla {
    width: 100%;
    border-collapse: collapse;
    min-width: 980px;
  }

  .tabla thead th {
    position: sticky;
    top: 0;
    z-index: 1;
    padding: 12px var(--zb-space-md);
    background-color: var(--m3c-surface-container-low);
    color: var(--m3c-on-surface-variant);
    font-family: var(--zb-font-body);
    font-size: 11px;
    font-weight: 600;
    line-height: 16px;
    letter-spacing: 0.4px;
    text-transform: uppercase;
    text-align: left;
    border-bottom: 1px solid var(--m3c-outline-variant);
    white-space: nowrap;
  }

  .tabla tbody tr {
    height: 56px;
    border-bottom: 1px solid var(--m3c-surface-container-low);
    transition: background-color var(--zb-motion-estado);
  }

  .tabla tbody tr:last-child {
    border-bottom: none;
  }

  .tabla tbody tr:hover {
    background-color: var(--m3c-surface-container-low);
  }

  .tabla td {
    padding: 8px var(--zb-space-md);
    vertical-align: middle;
    color: var(--m3c-on-surface);
  }

  .col-orden {
    width: 64px;
  }

  .orden {
    display: inline-grid;
    place-items: center;
    width: 28px;
    height: 28px;
    border-radius: var(--zb-radius-full);
    background-color: var(--m3c-surface-container);
    font-family: var(--zb-font-display);
    font-size: 12px;
    font-weight: 700;
  }

  .zona {
    display: flex;
    flex-direction: column;
    gap: 1px;
    min-width: 170px;
  }

  .zona-id {
    color: var(--m3c-on-surface);
    font-family: var(--zb-font-body);
    font-weight: 700;
  }

  .zona-nombre {
    color: var(--m3c-on-surface);
  }

  .zona-localidad {
    color: var(--m3c-on-surface-variant);
  }

  .medida {
    display: inline-block;
    padding: 3px 10px;
    border-radius: var(--zb-radius-full);
    font-weight: 600;
    white-space: nowrap;
  }

  .col-justificacion {
    min-width: 260px;
  }

  .justificacion {
    color: var(--m3c-on-surface-variant);
    max-width: 42ch;
  }

  .col-meta {
    white-space: nowrap;
  }

  .meta {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    color: var(--m3c-on-surface-variant);
  }

  .meta strong {
    color: var(--m3c-on-surface);
    font-weight: 700;
  }

  .col-personas {
    text-align: right;
    width: 90px;
  }

  .personas {
    font-weight: 500;
  }

  .col-accion {
    width: 52px;
    text-align: right;
  }

  .accion {
    display: inline-grid;
    place-items: center;
    width: 36px;
    height: 36px;
    border: none;
    border-radius: var(--zb-radius-full);
    background: transparent;
    color: var(--m3c-on-surface-variant);
    cursor: pointer;
    transition: background-color var(--zb-motion-estado);
  }

  .accion:hover {
    background-color: var(--m3c-primary-container);
    color: var(--m3c-on-primary-container);
  }

  .vacio {
    padding: var(--zb-space-2xl);
    border-radius: var(--zb-radius-lg);
    background-color: var(--m3c-surface-container-lowest);
    text-align: center;
    color: var(--m3c-on-surface-variant);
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

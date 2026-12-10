<script>
  import { Icon } from 'm3-svelte'
  import iconZonas from '@ktibow/iconset-material-symbols/layers.js'
  import {
    estiloMedida,
    etiquetaAmenaza,
    etiquetaMedidaCorta,
  } from '../lib/etiquetas.js'
  import { localidadCorta, numero, texto } from '../lib/formato.js'
  import { territorio } from '../state/territorio.svelte.js'

  const zonas = $derived(territorio.zonasPublicas)
</script>

<section class="zonas" aria-labelledby="titulo-zonas">
  <header class="zonas-cabecera">
    <h2 id="titulo-zonas" class="zb-title-md">Zonas del territorio</h2>
    <span class="zb-label-sm zonas-nota">
      <Icon icon={iconZonas} size={14} />
      {numero(zonas.length)} de {numero(territorio.plan.length)}
    </span>
  </header>

  {#if zonas.length === 0}
    <p class="vacio zb-body-md">
      Ninguna zona coincide con los filtros. Prueba con otra localidad o amenaza.
    </p>
  {:else}
    <ul class="lista">
      {#each zonas as zona (zona.id_zona)}
        {@const estilo = estiloMedida(zona.medida_recomendada)}
        {@const activa = territorio.zonaSeleccionada === zona.id_zona}
        <li>
          <button
            type="button"
            class="fila"
            class:activa
            aria-pressed={activa}
            title={`Ver resumen de ${texto(zona.id_zona)}`}
            onclick={() => territorio.seleccionarZona(zona.id_zona)}
          >
            <span class="codigo zb-label-md zb-num">{texto(zona.id_zona)}</span>
            <span class="cuerpo">
              <span class="nombre zb-title-sm">{texto(zona.nombre_zona)}</span>
              <span class="contexto zb-label-sm">
                {etiquetaAmenaza(zona.tipo_amenaza)} · {localidadCorta(zona.localidad)}
              </span>
            </span>
            <span
              class="medida zb-label-sm"
              style:background-color={estilo.fondo}
              style:color={estilo.texto}
            >
              {etiquetaMedidaCorta(zona.medida_recomendada)}
            </span>
          </button>
        </li>
      {/each}
    </ul>
  {/if}
</section>

<style>
  .zonas {
    display: flex;
    flex-direction: column;
    gap: var(--zb-space-sm);
  }

  .zonas-cabecera {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--zb-space-sm);
    padding: 0 var(--zb-space-xs);
  }

  .zonas-nota {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    color: var(--m3c-on-surface-variant);
    white-space: nowrap;
  }

  .lista {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  .fila {
    width: 100%;
    display: flex;
    align-items: center;
    gap: var(--zb-space-sm);
    min-height: 56px;
    padding: 8px 10px;
    border: none;
    border-radius: var(--zb-radius-md);
    background: transparent;
    text-align: left;
    cursor: pointer;
    transition: background-color var(--zb-motion-estado);
  }

  .fila:hover {
    background-color: var(--m3c-surface-container-low);
  }

  .fila.activa {
    background-color: var(--m3c-primary-container-subtle);
    box-shadow: inset 3px 0 0 var(--m3c-primary);
  }

  .codigo {
    flex-shrink: 0;
    min-width: 44px;
    padding: 3px 6px;
    border-radius: var(--zb-radius-sm);
    background-color: var(--m3c-surface-container-low);
    color: var(--m3c-on-surface-variant);
    text-align: center;
    font-weight: 600;
  }

  .fila.activa .codigo {
    background-color: var(--m3c-primary-container);
    color: var(--m3c-on-primary-container);
  }

  .cuerpo {
    display: flex;
    flex-direction: column;
    gap: 1px;
    min-width: 0;
    flex: 1;
  }

  .nombre {
    color: var(--m3c-on-surface);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .contexto {
    color: var(--m3c-on-surface-variant);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .medida {
    flex-shrink: 0;
    padding: 2px 8px;
    border-radius: var(--zb-radius-full);
    font-weight: 600;
    white-space: nowrap;
  }

  .vacio {
    padding: var(--zb-space-md);
    border-radius: var(--zb-radius-md);
    background-color: var(--m3c-surface-container-low);
    color: var(--m3c-on-surface-variant);
  }
</style>

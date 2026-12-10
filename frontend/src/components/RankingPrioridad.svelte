<script>
  import iconPrioridad from '@ktibow/iconset-material-symbols/leaderboard.js'
  import { Icon } from 'm3-svelte'
  import { estiloNivel } from '../lib/etiquetas.js'
  import { localidadCorta, numero, puntaje, texto } from '../lib/formato.js'
  import { territorio } from '../state/territorio.svelte.js'

  const LIMITE = 12

  const filas = $derived(territorio.filtrados.slice(0, LIMITE))
  const restantes = $derived(Math.max(0, territorio.filtrados.length - filas.length))
</script>

<section class="ranking" aria-labelledby="titulo-ranking">
  <header class="ranking-cabecera">
    <h2 id="titulo-ranking" class="zb-title-md">Prioridad territorial</h2>
    <span class="zb-label-sm ranking-nota">
      <Icon icon={iconPrioridad} size={14} />
      Ordenada por puntaje
    </span>
  </header>

  {#if filas.length === 0}
    <p class="vacio zb-body-md">Ningún predio coincide con los filtros seleccionados.</p>
  {:else}
    <ol class="lista zb-scroll">
      {#each filas as inmueble (inmueble.id_inmueble)}
        {@const nivel = estiloNivel(inmueble.nivel)}
        <li>
          <button
            type="button"
            class="fila"
            class:activa={territorio.seleccionadoId === inmueble.id_inmueble}
            aria-pressed={territorio.seleccionadoId === inmueble.id_inmueble}
            onclick={() => territorio.seleccionar(inmueble.id_inmueble)}
          >
            <span class="posicion zb-num">#{inmueble.posicion_priorizacion}</span>
            <span class="cuerpo">
              <span class="identificador zb-title-sm">{texto(inmueble.id_inmueble)}</span>
              <span class="contexto zb-label-sm">
                {texto(inmueble.barrio)} · {texto(inmueble.id_zona)} · {localidadCorta(
                  inmueble.localidad,
                )}
              </span>
            </span>
            <span class="derecha">
              <span class="puntaje zb-num">{puntaje(inmueble.puntaje)}</span>
              <span
                class="pill zb-label-sm"
                style:background-color={nivel.fondo}
                style:color={nivel.texto}
              >
                {nivel.clave}
              </span>
            </span>
          </button>
        </li>
      {/each}
    </ol>

    {#if restantes > 0}
      <p class="restantes zb-label-sm zb-num">
        Mostrando {filas.length} de {numero(territorio.filtrados.length)} predios
      </p>
    {/if}
  {/if}
</section>

<style>
  .ranking {
    display: flex;
    flex-direction: column;
    gap: var(--zb-space-sm);
    flex: 0 0 auto;
  }

  .ranking-cabecera {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--zb-space-sm);
    padding: 0 var(--zb-space-xs);
  }

  .ranking-nota {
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

  .posicion {
    flex-shrink: 0;
    width: 30px;
    font-family: var(--zb-font-display);
    font-size: 13px;
    font-weight: 600;
    color: var(--m3c-on-surface-variant);
  }

  .cuerpo {
    display: flex;
    flex-direction: column;
    gap: 1px;
    min-width: 0;
    flex: 1;
  }

  .identificador {
    color: var(--m3c-on-surface);
    font-family: var(--zb-font-body);
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }

  .contexto {
    color: var(--m3c-on-surface-variant);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .derecha {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    gap: 2px;
    flex-shrink: 0;
  }

  .puntaje {
    font-family: var(--zb-font-display);
    font-size: 15px;
    font-weight: 700;
    color: var(--m3c-on-surface);
  }

  .pill {
    padding: 1px 8px;
    border-radius: var(--zb-radius-full);
    font-weight: 600;
  }

  .vacio,
  .restantes {
    color: var(--m3c-on-surface-variant);
    padding: 0 var(--zb-space-xs);
  }
</style>

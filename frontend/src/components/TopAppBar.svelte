<script>
  import { vistasPorRol } from '../lib/etiquetas.js'
  import SegmentedRol from './SegmentedRol.svelte'

  /**
   * @type {{
   *   vista: 'mapa' | 'plan' | 'alertas',
   *   rol: 'funcionario' | 'consulta_publica',
   *   onVista: (vista: string) => void,
   *   onRol: (rol: string) => void,
   * }}
   */
  let { vista, rol, onVista, onRol } = $props()

  const vistas = $derived(vistasPorRol(rol))

  /** @type {HTMLButtonElement[]} */
  let botones = []

  /**
   * Navegación por teclado entre pestañas (roving focus).
   * @param {KeyboardEvent} evento
   * @param {number} indice
   */
  function navegar(evento, indice) {
    const paso = evento.key === 'ArrowRight' ? 1 : evento.key === 'ArrowLeft' ? -1 : 0
    if (paso === 0) return
    evento.preventDefault()
    const destino = (indice + paso + vistas.length) % vistas.length
    onVista(vistas[destino].valor)
    botones[destino]?.focus()
  }
</script>

<header class="topbar">
  <div class="marca">
    <span class="pin" aria-hidden="true">
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
        <path
          d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7z"
          fill="currentColor"
          fill-opacity="0.2"
          stroke="currentColor"
          stroke-width="2"
        />
        <circle cx="12" cy="9" r="2.5" fill="currentColor" />
      </svg>
    </span>
    <span class="zb-title-lg nombre">ZonaBQuilla</span>
  </div>

  <div class="tabs" role="tablist" aria-label="Navegación principal">
    {#each vistas as item, indice (item.valor)}
      <button
        bind:this={botones[indice]}
        type="button"
        role="tab"
        id={`tab-${item.valor}`}
        aria-selected={vista === item.valor}
        aria-controls={`panel-${item.valor}`}
        tabindex={vista === item.valor ? 0 : -1}
        class="tab"
        class:activa={vista === item.valor}
        onclick={() => onVista(item.valor)}
        onkeydown={(evento) => navegar(evento, indice)}
      >
        {item.etiqueta}
      </button>
    {/each}
  </div>

  <SegmentedRol valor={rol} onchange={onRol} />
</header>

<style>
  .topbar {
    position: sticky;
    top: 0;
    z-index: 30;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--zb-space-md);
    height: var(--zb-topbar-alto);
    padding: 0 var(--zb-space-xl);
    background-color: var(--m3c-surface-container-lowest);
    border-bottom: 1px solid var(--m3c-surface-container);
  }

  .marca {
    display: flex;
    align-items: center;
    gap: var(--zb-space-sm);
    flex-shrink: 0;
  }

  .pin {
    display: grid;
    place-items: center;
    width: 36px;
    height: 36px;
    border-radius: var(--zb-radius-md);
    background-color: var(--m3c-primary-container);
    color: var(--m3c-on-primary-container);
  }

  .nombre {
    color: var(--m3c-on-surface);
    white-space: nowrap;
  }

  .tabs {
    display: flex;
    align-items: stretch;
    align-self: stretch;
    gap: var(--zb-space-xs);
    min-width: 0;
    overflow-x: auto;
    scrollbar-width: none;
  }

  .tabs::-webkit-scrollbar {
    display: none;
  }

  .tab {
    position: relative;
    appearance: none;
    background: transparent;
    border: none;
    padding: 0 var(--zb-space-md);
    color: var(--m3c-on-surface-variant);
    font-family: var(--zb-font-body);
    font-size: 14px;
    font-weight: 500;
    letter-spacing: 0.1px;
    white-space: nowrap;
    cursor: pointer;
    transition: color var(--zb-motion-estado);
  }

  .tab::after {
    content: '';
    position: absolute;
    left: var(--zb-space-sm);
    right: var(--zb-space-sm);
    bottom: 0;
    height: 3px;
    border-radius: 3px 3px 0 0;
    background-color: transparent;
    transition: background-color var(--zb-motion-estado);
  }

  .tab:hover {
    color: var(--m3c-on-surface);
  }

  .tab.activa {
    color: var(--m3c-primary);
    font-weight: 600;
  }

  .tab.activa::after {
    background-color: var(--m3c-primary);
  }

  @media (max-width: 900px) {
    .topbar {
      padding: 0 var(--zb-space-md);
      gap: var(--zb-space-sm);
    }

    .nombre {
      display: none;
    }
  }

  @media (max-width: 640px) {
    .topbar {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      grid-template-rows: 50px 44px;
      gap: 0 var(--zb-space-sm);
      height: auto;
      min-height: 0;
      padding: 6px var(--zb-space-md) 0;
    }

    .marca {
      grid-column: 1;
      grid-row: 1;
      min-width: 0;
    }

    .nombre {
      display: inline;
      font-size: 18px;
    }

    .topbar :global(.segmented) {
      grid-column: 2;
      grid-row: 1;
      justify-self: end;
      max-width: 100%;
    }

    .topbar :global(.segmento) {
      min-height: 44px;
      padding: 6px 10px;
    }

    .tabs {
      grid-column: 1 / -1;
      grid-row: 2;
      width: 100%;
      min-height: 44px;
      align-self: stretch;
      white-space: nowrap;
      scroll-behavior: smooth;
      -webkit-overflow-scrolling: touch;
    }

    .tab {
      min-height: 44px;
      flex: 0 0 auto;
    }
  }
</style>

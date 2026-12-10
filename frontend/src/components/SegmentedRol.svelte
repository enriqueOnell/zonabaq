<script>
  import { ROLES } from '../lib/etiquetas.js'

  /** @type {{ valor: 'funcionario' | 'publico', onchange?: (valor: string) => void }} */
  let { valor = 'funcionario', onchange = () => {} } = $props()

  /**
   * @param {string} opcion
   */
  function elegir(opcion) {
    if (opcion === valor) return
    onchange(opcion)
  }
</script>

<div class="segmented" role="group" aria-label="Rol de acceso">
  {#each ROLES as rol (rol.valor)}
    <button
      type="button"
      class="segmento"
      class:activo={valor === rol.valor}
      aria-pressed={valor === rol.valor}
      disabled={rol.valor === 'publico'}
      title={rol.valor === 'publico' ? 'Vista pública disponible en la Fase 2' : undefined}
      onclick={() => elegir(rol.valor)}
    >
      {rol.etiqueta}
    </button>
  {/each}
</div>

<style>
  .segmented {
    display: inline-flex;
    align-items: center;
    gap: 2px;
    padding: 3px;
    border-radius: var(--zb-radius-full);
    background-color: var(--m3c-surface-container);
    border: 1px solid var(--m3c-outline-variant);
    flex-shrink: 0;
  }

  .segmento {
    appearance: none;
    border: none;
    background: transparent;
    color: var(--m3c-on-surface-variant);
    font-family: var(--zb-font-body);
    font-size: 12px;
    font-weight: 500;
    line-height: 16px;
    letter-spacing: 0.4px;
    padding: 7px 14px;
    border-radius: var(--zb-radius-full);
    cursor: pointer;
    transition:
      background-color var(--zb-motion-estado),
      color var(--zb-motion-estado);
    white-space: nowrap;
  }

  .segmento:hover:not(:disabled):not(.activo) {
    background-color: color-mix(in srgb, var(--m3c-on-surface) 8%, transparent);
    color: var(--m3c-on-surface);
  }

  .segmento.activo {
    background-color: var(--m3c-primary-container);
    color: var(--m3c-on-primary-container);
    font-weight: 600;
  }

  .segmento:disabled {
    opacity: 0.45;
    cursor: not-allowed;
  }
</style>

<script>
  import { Icon } from 'm3-svelte'

  /**
   * @type {{
   *   etiqueta: string,
   *   valor: string | number,
   *   detalle?: string,
   *   tono?: 'critico' | 'alto' | 'medio' | 'bajo' | 'neutral',
   *   icono?: any,
   * }}
   */
  let { etiqueta, valor, detalle = '', tono = 'neutral', icono = undefined } = $props()

  const TONOS = {
    critico: { fondo: 'var(--zb-riesgo-critico-bg)', texto: 'var(--zb-riesgo-critico-texto)' },
    alto: { fondo: 'var(--zb-riesgo-alto-bg)', texto: 'var(--zb-riesgo-alto-texto)' },
    medio: { fondo: 'var(--zb-riesgo-medio-bg)', texto: 'var(--zb-riesgo-medio-texto)' },
    bajo: { fondo: 'var(--zb-riesgo-bajo-bg)', texto: 'var(--zb-riesgo-bajo-texto)' },
    neutral: { fondo: 'var(--m3c-surface-container-low)', texto: 'var(--m3c-on-surface-variant)' },
  }

  let estilo = $derived(TONOS[tono] ?? TONOS.neutral)
</script>

<article class="kpi" style:--kpi-fondo={estilo.fondo} style:--kpi-texto={estilo.texto}>
  <div class="kpi-cabecera">
    <span class="kpi-etiqueta">{etiqueta}</span>
    {#if icono}
      <span class="kpi-icono" aria-hidden="true">
        <Icon icon={icono} size={18} />
      </span>
    {/if}
  </div>
  <p class="kpi-valor zb-num">{valor}</p>
  {#if detalle}
    <p class="kpi-detalle">{detalle}</p>
  {/if}
</article>

<style>
  .kpi {
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding: var(--zb-space-md);
    border-radius: var(--zb-radius-lg);
    background-color: var(--m3c-surface-container-lowest);
    min-width: 0;
  }

  .kpi-cabecera {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: var(--zb-space-sm);
  }

  .kpi-etiqueta {
    font-family: var(--zb-font-body);
    font-size: 11px;
    font-weight: 500;
    line-height: 16px;
    letter-spacing: 0.4px;
    text-transform: uppercase;
    color: var(--m3c-on-surface-variant);
  }

  .kpi-icono {
    display: grid;
    place-items: center;
    width: 28px;
    height: 28px;
    border-radius: var(--zb-radius-full);
    background-color: var(--kpi-fondo);
    color: var(--kpi-texto);
    flex-shrink: 0;
  }

  .kpi-valor {
    font-family: var(--zb-font-display);
    font-size: 28px;
    font-weight: 700;
    line-height: 36px;
    letter-spacing: -0.25px;
    color: var(--m3c-on-surface);
  }

  .kpi-detalle {
    font-family: var(--zb-font-body);
    font-size: 12px;
    line-height: 16px;
    letter-spacing: 0.25px;
    color: var(--m3c-on-surface-variant);
  }
</style>

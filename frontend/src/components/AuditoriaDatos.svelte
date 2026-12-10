<script>
  import iconAuditoria from '@ktibow/iconset-material-symbols/database.js'
  import { Icon } from 'm3-svelte'
  import { numero } from '../lib/formato.js'
  import { territorio } from '../state/territorio.svelte.js'

  const auditoria = $derived(territorio.auditoria)

  const filas = $derived([
    {
      etiqueta: 'Registros válidos',
      valor: `${numero(auditoria.filas_iniciales)} → ${numero(auditoria.filas_finales)}`,
      detalle: 'predios',
    },
    {
      etiqueta: 'Depuración',
      valor: numero(auditoria.duplicados_eliminados),
      detalle: 'duplicados',
    },
    {
      etiqueta: 'Georreferenciación',
      valor: numero(auditoria.coordenadas_invertidas_corregidas),
      detalle: 'coordenadas lat/lon',
    },
    {
      etiqueta: 'Normalización',
      valor: numero(auditoria.barrios_normalizados),
      detalle: 'barrios',
    },
    {
      etiqueta: 'Completitud',
      valor: numero(auditoria.vacios_imputados_total),
      detalle: 'vacíos imputados',
    },
  ])
</script>

<section class="auditoria" aria-labelledby="titulo-auditoria">
  <header class="auditoria-cabecera">
    <span class="icono" aria-hidden="true">
      <Icon icon={iconAuditoria} size={20} />
    </span>
    <div>
      <h2 id="titulo-auditoria" class="zb-title-md">Calidad de los datos depurados</h2>
      <p class="zb-body-sm subtitulo">
        Trazabilidad automática del padrón territorial previo al cálculo del índice de riesgo.
      </p>
    </div>
  </header>

  <dl class="cifras">
    {#each filas as fila (fila.etiqueta)}
      <div class="cifra">
        <dt class="zb-label-sm">{fila.etiqueta}</dt>
        <dd class="cifra-valor zb-num">{fila.valor}</dd>
        <dd class="cifra-detalle zb-label-sm">{fila.detalle}</dd>
      </div>
    {/each}
  </dl>

  <p class="nota zb-body-sm zb-num">
    {numero(auditoria.construcciones_2026_total)} construcciones de 2026 ·
    {numero(auditoria.alerta_2026_sin_visita_total)} sin visita registrada
  </p>
</section>

<style>
  .auditoria {
    display: flex;
    flex-direction: column;
    gap: var(--zb-space-md);
    padding: var(--zb-space-lg);
    border-radius: var(--zb-radius-lg);
    background-color: var(--m3c-surface-container-lowest);
  }

  .auditoria-cabecera {
    display: flex;
    align-items: flex-start;
    gap: var(--zb-space-sm);
  }

  .icono {
    display: grid;
    place-items: center;
    width: 36px;
    height: 36px;
    border-radius: var(--zb-radius-md);
    background-color: var(--m3c-primary-container-subtle);
    color: var(--m3c-on-primary-container);
    flex-shrink: 0;
  }

  .subtitulo {
    color: var(--m3c-on-surface-variant);
    margin-top: 2px;
  }

  .cifras {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
    gap: var(--zb-space-md);
    margin: 0;
  }

  .cifra {
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding: var(--zb-space-md);
    border-radius: var(--zb-radius-md);
    background-color: var(--m3c-surface-container-low);
    min-width: 0;
  }

  .cifra dt {
    color: var(--m3c-on-surface-variant);
  }

  .cifra-valor {
    margin: 0;
    font-family: var(--zb-font-display);
    font-size: 20px;
    font-weight: 700;
    line-height: 28px;
    color: var(--m3c-on-surface);
    white-space: nowrap;
  }

  .cifra-detalle {
    margin: 0;
    color: var(--m3c-on-surface-variant);
  }

  .nota {
    color: var(--m3c-on-surface-variant);
    padding-top: var(--zb-space-xs);
    border-top: 1px solid var(--m3c-surface-container);
  }

  @media (max-width: 640px) {
    .cifras {
      grid-template-columns: 1fr;
    }
  }
</style>

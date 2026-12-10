<script>
  import { Button, CircularProgressEstimate, Icon, snackbar } from 'm3-svelte'
  import iconEnviar from '@ktibow/iconset-material-symbols/send.js'
  import iconCerrar from '@ktibow/iconset-material-symbols/close.js'
  import iconLluvia from '@ktibow/iconset-material-symbols/umbrella.js'
  import { decimal, fechaHora, numero, texto } from '../lib/formato.js'
  import { territorio } from '../state/territorio.svelte.js'
  import AuditoriaDatos from './AuditoriaDatos.svelte'

  /**
   * @param {string} idZona
   */
  async function lanzarSimulacion(idZona) {
    const resultado = await territorio.simular(idZona)
    if (resultado) {
      snackbar(
        `Simulación enviada para ${resultado.id_zona}: ${numero(resultado.total_enviados)} hogares notificados.`,
        undefined,
        true,
      )
    } else {
      snackbar('No fue posible completar la simulación.', undefined, true)
    }
  }

  /**
   * @param {number | null} min
   * @param {number | null} max
   */
  function rangoUmbral(min, max) {
    if (min === null || max === null) return 'Sin umbral'
    if (min === max) return `${decimal(min)} mm/h`
    return `${numero(min)}–${numero(max)} mm/h`
  }

  const esPublico = $derived(territorio.esPublico)
</script>

<section class="alertas" aria-labelledby="titulo-alertas">
  <header class="alertas-cabecera">
    <div>
      <h1 id="titulo-alertas" class="zb-headline-lg">
        {esPublico ? 'Semáforo de lluvia por sector' : 'Alerta temprana por lluvia'}
      </h1>
      <p class="zb-body-md subtitulo">
        {esPublico
          ? 'Estado de cada estación frente al umbral preventivo, con los valores registrados.'
          : 'Acumulado pluviométrico actual frente al umbral preventivo por estación.'}
      </p>
    </div>
    <p class="resumen zb-label-md zb-num">
      <span class="resumen-cifra">{numero(territorio.alertasActivas)}</span>
      de {numero(territorio.alertas.length)} zonas
      {esPublico ? 'con precaución' : 'en alerta'}
    </p>
  </header>

  <div class="estaciones">
    {#each territorio.estaciones as estacion (estacion.id)}
      {@const prioritaria = estacion.zonaPrioritaria}
      <article class="estacion" class:en-alerta={estacion.enAlerta}>
        <header class="estacion-cabecera">
          <div class="estacion-titulos">
            <p class="estacion-id zb-label-sm zb-num">{texto(estacion.id)}</p>
            <h2 class="zb-title-md">{texto(estacion.nombre)}</h2>
          </div>
          <span
            class="estado zb-label-sm"
            class:activo={estacion.enAlerta}
            class:normal={!estacion.enAlerta}
          >
            {estacion.enAlerta
              ? esPublico
                ? 'Precaución por lluvia'
                : 'Umbral superado'
              : 'Normal'}
          </span>
        </header>

        <div class="medida">
          <p class="lluvia zb-num">
            {decimal(estacion.maxLluvia)}<span class="unidad">mm/h</span>
          </p>
          <p class="umbral zb-body-sm">
            Umbral {rangoUmbral(estacion.umbralMin, estacion.umbralMax)}
          </p>
        </div>

        <dl class="resumen-estacion">
          <div>
            <dt class="zb-label-sm">{esPublico ? 'Zonas con precaución' : 'Zonas en alerta'}</dt>
            <dd class="zb-body-md zb-num">{estacion.zonasEnAlerta} de {estacion.totalZonas}</dd>
          </div>
          {#if !esPublico}
            <div>
              <dt class="zb-label-sm">Hogares notificables</dt>
              <dd class="zb-body-md zb-num">{numero(estacion.hogares)}</dd>
            </div>
          {/if}
        </dl>

        <ul class="zonas-top" aria-label={`Zonas monitoreadas por ${estacion.nombre}`}>
          {#each estacion.zonas.slice(0, 3) as zona (zona.id_zona)}
            <li class:activa={zona.en_alerta}>
              <span class="zona-id zb-label-md zb-num">{texto(zona.id_zona)}</span>
              <span class="zona-estado zb-label-sm">
                {decimal(zona.max_lluvia_registrada_mm_h)} / {numero(zona.umbral_lluvia_mm_h)} mm/h
              </span>
            </li>
          {/each}
        </ul>

        {#if estacion.zonas.length > 3}
          <p class="zonas-nota zb-label-sm zb-num">
            +{estacion.zonas.length - 3} zonas monitoreadas por esta estación
          </p>
        {/if}

        {#if prioritaria && !esPublico}
          <div class="accion-simulacion">
            <Button
              variant={estacion.enAlerta ? 'filled' : 'tonal'}
              size="s"
              iconType="left"
              disabled={territorio.sim.cargando}
              onclick={() => lanzarSimulacion(prioritaria.id_zona)}
            >
              {#if territorio.sim.cargando && territorio.sim.idZona === prioritaria.id_zona}
                <CircularProgressEstimate size={18} />
                Enviando…
              {:else}
                <Icon icon={iconEnviar} size={18} />
                Simular envío ({prioritaria.id_zona})
              {/if}
            </Button>
          </div>
        {/if}
      </article>
    {/each}
  </div>

  {#if !esPublico}
    {#if territorio.sim.error}
    <section class="resultado error" aria-live="polite">
      <div class="resultado-cabecera">
        <h2 class="zb-title-md">No se pudo simular el envío</h2>
        <button
          type="button"
          class="boton-icono"
          aria-label="Descartar resultado"
          onclick={() => territorio.limpiarSimulacion()}
        >
          <Icon icon={iconCerrar} size={18} />
        </button>
      </div>
      <p class="zb-body-md">{territorio.sim.error.mensaje}</p>
      {#if territorio.sim.error.respaldo}
        <p class="zb-body-sm nota">
          Según los datos cargados, esta zona tiene
          <strong>{numero(territorio.sim.error.respaldo)}</strong> hogares notificables.
        </p>
      {/if}
      <Button variant="outlined" size="s" onclick={() => lanzarSimulacion(territorio.sim.idZona ?? '')}>
        Reintentar
      </Button>
    </section>
  {:else if territorio.sim.resultado}
    <section class="resultado exito" aria-live="polite">
      <div class="resultado-cabecera">
        <div>
          <p class="zb-label-sm etiqueta">Simulación de envío preventivo</p>
          <h2 class="zb-title-lg zb-num">{texto(territorio.sim.resultado.id_zona)}</h2>
        </div>
        <button
          type="button"
          class="boton-icono"
          aria-label="Descartar resultado"
          onclick={() => territorio.limpiarSimulacion()}
        >
          <Icon icon={iconCerrar} size={18} />
        </button>
      </div>

      <div class="resultado-cifras">
        <div>
          <p class="resultado-valor zb-num">
            {numero(territorio.sim.resultado.total_enviados)}
          </p>
          <p class="zb-label-sm">hogares notificados</p>
        </div>
        <div class="resultado-nota">
          <p
            class="zb-body-sm"
            title={territorio.sim.resultado.cumplimiento_habeas_data ?? undefined}
          >
            Se notificó únicamente a los hogares que autorizaron el envío.
          </p>
        </div>
      </div>
    </section>
    {/if}
  {/if}

  {#if territorio.alertas.length > 0}
    <p class="pie zb-label-sm zb-num">
      <Icon icon={iconLluvia} size={14} />
      Pico más reciente registrado: {fechaHora(
        [...territorio.alertas].sort((a, b) =>
          String(b.fecha_hora_pico).localeCompare(String(a.fecha_hora_pico)),
        )[0]?.fecha_hora_pico,
      )}
    </p>
  {/if}

  {#if !esPublico}
    <AuditoriaDatos />
  {/if}
</section>

<style>
  .alertas {
    display: flex;
    flex-direction: column;
    gap: var(--zb-space-lg);
    width: 100%;
    max-width: 1200px;
    margin: 0 auto;
  }

  .alertas-cabecera {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    gap: var(--zb-space-lg);
    flex-wrap: wrap;
  }

  .subtitulo {
    color: var(--m3c-on-surface-variant);
    margin-top: 4px;
  }

  .resumen {
    display: inline-flex;
    align-items: baseline;
    gap: 6px;
    padding: 6px 14px;
    border-radius: var(--zb-radius-full);
    background-color: var(--zb-riesgo-alto-bg);
    color: var(--zb-riesgo-alto-texto);
    white-space: nowrap;
  }

  .resumen-cifra {
    font-family: var(--zb-font-display);
    font-size: 20px;
    font-weight: 700;
  }

  .estaciones {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: var(--zb-space-lg);
  }

  .estacion {
    display: flex;
    flex-direction: column;
    gap: var(--zb-space-md);
    padding: var(--zb-space-lg);
    border-radius: var(--zb-radius-lg);
    background-color: var(--m3c-surface-container-lowest);
    border: 1px solid transparent;
  }

  .estacion.en-alerta {
    border-color: color-mix(in srgb, var(--zb-riesgo-alto) 22%, transparent);
  }

  .estacion-cabecera {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: var(--zb-space-sm);
  }

  .estacion-titulos {
    display: flex;
    flex-direction: column;
    gap: 1px;
    min-width: 0;
  }

  .estacion-id {
    color: var(--m3c-on-surface-variant);
    letter-spacing: 0.4px;
  }

  .estado {
    padding: 3px 10px;
    border-radius: var(--zb-radius-full);
    font-weight: 600;
    white-space: nowrap;
  }

  .estado.activo {
    background-color: var(--zb-riesgo-alto-bg);
    color: var(--zb-riesgo-alto-texto);
  }

  .estado.normal {
    background-color: var(--zb-riesgo-bajo-bg);
    color: var(--zb-riesgo-bajo-texto);
  }

  .medida {
    display: flex;
    align-items: baseline;
    gap: var(--zb-space-sm);
    flex-wrap: wrap;
  }

  .lluvia {
    font-family: var(--zb-font-display);
    font-size: 32px;
    font-weight: 700;
    line-height: 40px;
    letter-spacing: -0.25px;
    color: var(--m3c-on-surface);
  }

  .unidad {
    font-family: var(--zb-font-body);
    font-size: 13px;
    font-weight: 500;
    letter-spacing: 0.2px;
    color: var(--m3c-on-surface-variant);
    margin-left: 4px;
  }

  .umbral {
    color: var(--m3c-on-surface-variant);
  }

  .resumen-estacion {
    display: flex;
    gap: var(--zb-space-lg);
    margin: 0;
    padding: var(--zb-space-sm) 0;
    border-top: 1px solid var(--m3c-surface-container);
    border-bottom: 1px solid var(--m3c-surface-container);
  }

  .resumen-estacion div {
    display: flex;
    flex-direction: column;
    gap: 1px;
  }

  .resumen-estacion dt {
    color: var(--m3c-on-surface-variant);
  }

  .resumen-estacion dd {
    margin: 0;
    color: var(--m3c-on-surface);
    font-weight: 500;
  }

  .zonas-top {
    list-style: none;
    margin: 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .zonas-top li {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--zb-space-sm);
    padding: 4px 8px;
    border-radius: var(--zb-radius-sm);
    background-color: var(--m3c-surface-container-low);
    color: var(--m3c-on-surface-variant);
  }

  .zonas-nota {
    margin: -4px 0 0;
    color: var(--m3c-on-surface-variant);
  }

  .accion-simulacion {
    display: flex;
    margin-top: auto;
    padding-top: var(--zb-space-xs);
  }

  .zonas-top li.activa {
    background-color: var(--zb-riesgo-alto-bg);
    color: var(--zb-riesgo-alto-texto);
  }

  .zona-id {
    font-weight: 600;
  }

  .zona-estado {
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }

  .resultado {
    display: flex;
    flex-direction: column;
    gap: var(--zb-space-md);
    padding: var(--zb-space-lg);
    border-radius: var(--zb-radius-lg);
    background-color: var(--m3c-surface-container-lowest);
  }

  .resultado.exito {
    border-left: 4px solid var(--m3c-primary);
  }

  .resultado.error {
    border-left: 4px solid var(--zb-riesgo-critico);
  }

  .resultado-cabecera {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: var(--zb-space-sm);
  }

  .etiqueta {
    text-transform: uppercase;
    letter-spacing: 0.4px;
    color: var(--m3c-on-surface-variant);
  }

  .resultado-cifras {
    display: flex;
    align-items: center;
    gap: var(--zb-space-xl);
    flex-wrap: wrap;
  }

  .resultado-valor {
    font-family: var(--zb-font-display);
    font-size: 36px;
    font-weight: 700;
    line-height: 44px;
    color: var(--m3c-on-surface);
  }

  .resultado-nota {
    display: flex;
    flex-direction: column;
    gap: 4px;
    max-width: 60ch;
    color: var(--m3c-on-surface-variant);
  }

  .nota {
    color: var(--m3c-on-surface-variant);
  }

  .boton-icono {
    display: grid;
    place-items: center;
    width: 36px;
    height: 36px;
    border: none;
    border-radius: var(--zb-radius-full);
    background: transparent;
    color: var(--m3c-on-surface-variant);
    cursor: pointer;
    flex-shrink: 0;
  }

  .boton-icono:hover {
    background-color: var(--m3c-surface-container);
    color: var(--m3c-on-surface);
  }

  .pie {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: var(--m3c-on-surface-variant);
  }

  @media (max-width: 640px) {
    .alertas {
      gap: var(--zb-space-md);
    }

    .alertas-cabecera {
      align-items: flex-start;
      gap: var(--zb-space-md);
    }

    .estaciones {
      grid-template-columns: 1fr;
      gap: var(--zb-space-md);
    }

    .estacion {
      padding: var(--zb-space-md);
    }
  }
</style>

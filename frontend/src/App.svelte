<script>
  import { onMount } from 'svelte'
  import { Button, Snackbar } from 'm3-svelte'
  import iconCritico from '@ktibow/iconset-material-symbols/warning.js'
  import iconPersonas from '@ktibow/iconset-material-symbols/groups.js'
  import iconObras from '@ktibow/iconset-material-symbols/construction.js'
  import iconZonas from '@ktibow/iconset-material-symbols/layers.js'
  import iconClima from '@ktibow/iconset-material-symbols/umbrella.js'
  import { numero } from './lib/formato.js'
  import { territorio } from './state/territorio.svelte.js'
  import TopAppBar from './components/TopAppBar.svelte'
  import KpiCard from './components/KpiCard.svelte'
  import FiltrosPanel from './components/FiltrosPanel.svelte'
  import RankingPrioridad from './components/RankingPrioridad.svelte'
  import ListaZonas from './components/ListaZonas.svelte'
  import Mapa from './components/Mapa.svelte'
  import PanelDetalle from './components/PanelDetalle.svelte'
  import PanelZona from './components/PanelZona.svelte'
  import TablaPlan from './components/TablaPlan.svelte'
  import AlertaLluvia from './components/AlertaLluvia.svelte'

  onMount(() => {
    territorio.cargar()
  })

  /** @param {string} vista */
  function cambiarVista(vista) {
    territorio.cambiarVista(vista)
  }

  /** @param {string} rol */
  function cambiarRol(rol) {
    territorio.cambiarRol(rol)
  }
</script>

<TopAppBar
  vista={territorio.vista}
  rol={territorio.rol}
  onVista={cambiarVista}
  onRol={cambiarRol}
/>

{#if territorio.aviso}
  <div class="aviso" role="status">
    <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
      <path
        d="M3 15h18M6.5 15a3.5 3.5 0 1 1 7 0m4 0a3.5 3.5 0 1 0-4 0M12 3v3m-6 0 1.5 2M18 6l-1.5 2"
        fill="none"
        stroke="currentColor"
        stroke-width="1.8"
        stroke-linecap="round"
      />
    </svg>
    <p class="zb-body-sm">{territorio.aviso}</p>
    <Button variant="text" size="xs" onclick={() => territorio.cargar()}>Reintentar API</Button>
  </div>
{/if}

{#if territorio.cargando}
  <div class="estado" role="status" aria-live="polite">
    <span class="girador" aria-hidden="true"></span>
    <p class="zb-title-md">Cargando el territorio…</p>
    <p class="zb-body-sm">
      {territorio.esPublico
        ? 'Se consultan las zonas agregadas, el plan de prevención y las alertas de lluvia.'
        : 'Se consultan las 14 zonas, el plan de prevención y las alertas de lluvia.'}
    </p>
  </div>
{:else if territorio.error}
  <div class="estado error" role="alert">
    <span class="estado-icono" aria-hidden="true">
      <svg width="28" height="28" viewBox="0 0 24 24">
        <path
          d="M12 3 2 21h20L12 3Zm0 6v6m0 3.5v.5"
          fill="none"
          stroke="currentColor"
          stroke-width="1.8"
          stroke-linecap="round"
        />
      </svg>
    </span>
    <h1 class="zb-headline-md">No fue posible cargar el territorio</h1>
    <p class="zb-body-md mensaje">{territorio.error}</p>
    <Button variant="filled" onclick={() => territorio.cargar()}>Reintentar</Button>
  </div>
{:else if territorio.vista === 'mapa'}
  <main id="panel-mapa" class="vista mapa-vista" aria-labelledby="tab-mapa">
    <aside class="lateral zb-scroll" aria-label="Indicadores, filtros y prioridad">
      {#if territorio.esPublico}
        <div class="kpis publico">
          <KpiCard
            etiqueta="Zonas monitoreadas"
            valor={`${numero(territorio.kpisPublicos.zonasMonitoreadas)} zonas`}
            detalle={territorio.kpisPublicos.tiposAmenaza}
            tono="neutral"
            icono={iconZonas}
          />
          <KpiCard
            etiqueta="Zonas en intervención prioritaria"
            valor={`${numero(territorio.kpisPublicos.intervencionPrioritaria)} zonas`}
            detalle="requieren reubicación o mitigación"
            tono="alto"
            icono={iconCritico}
          />
          <KpiCard
            etiqueta="Estado climático actual"
            valor={`${numero(territorio.kpisPublicos.zonasConAlerta)} zonas`}
            detalle={`con precaución por lluvia · ${numero(
              territorio.kpisPublicos.estacionesEnAlerta,
            )} de ${numero(territorio.kpisPublicos.estacionesTotal)} estaciones`}
            tono={territorio.kpisPublicos.zonasConAlerta > 0 ? 'critico' : 'bajo'}
            icono={iconClima}
          />
        </div>
      {:else}
        <div class="kpis">
          <KpiCard
            etiqueta="Críticos"
            valor={numero(territorio.kpis.criticos)}
            detalle={`de ${numero(territorio.kpis.total)} inmuebles ${territorio.kpis.alcance}`}
            tono="critico"
            icono={iconCritico}
          />
          <KpiCard
            etiqueta="Personas en riesgo"
            valor={numero(territorio.kpis.personasCriticas)}
            detalle="habitan predios críticos"
            tono="alto"
            icono={iconPersonas}
          />
          <KpiCard
            etiqueta="Vulnerables"
            valor={numero(territorio.kpis.vulnerablesCriticos)}
            detalle="menores, mayores o con discapacidad"
            tono="medio"
            icono={iconPersonas}
          />
          <KpiCard
            etiqueta="Obras 2026"
            valor={numero(territorio.kpis.obrasSinVisita)}
            detalle="sin visita registrada"
            tono="neutral"
            icono={iconObras}
          />
        </div>
      {/if}

      <FiltrosPanel />
      {#if territorio.esPublico}
        <ListaZonas />
      {:else}
        <RankingPrioridad />
      {/if}
    </aside>

    <section class="lienzo" aria-label={territorio.esPublico ? 'Mapa de zonas' : 'Mapa territorial'}>
      <Mapa />
      {#if territorio.esPublico}
        <PanelZona />
      {:else}
        <PanelDetalle />
      {/if}
    </section>
  </main>
{:else if territorio.vista === 'plan'}
  <main id="panel-plan" class="vista pagina" aria-labelledby="tab-plan">
    <TablaPlan />
  </main>
{:else}
  <main id="panel-alertas" class="vista pagina" aria-labelledby="tab-alertas">
    <AlertaLluvia />
  </main>
{/if}

<footer class="pie-pagina">
  {#if territorio.esPublico}
    <p class="zb-label-sm privacidad">
      {territorio.privacidad ??
        'Vista agregada por zona conforme a la Ley 1581 de 2012 (Habeas Data).'}
    </p>
    <p class="zb-label-sm zb-num">
      {territorio.fuente === 'api' ? 'Fuente: API local' : 'Fuente: snapshot local'}
      · {numero(territorio.plan.length)} zonas · {numero(territorio.estaciones.length)} estaciones
    </p>
  {:else}
    <p class="zb-label-sm">ZonaBQuilla · Gestión preventiva del riesgo · Barranquilla</p>
    <p class="zb-label-sm zb-num">
      {territorio.fuente === 'api' ? 'Fuente: API local' : 'Fuente: snapshot local'}
      · {numero(territorio.inmuebles.length)} inmuebles · {numero(territorio.plan.length)} zonas
    </p>
  {/if}
</footer>

<Snackbar closeTitle="Cerrar" />

<style>
  .aviso {
    display: flex;
    align-items: center;
    gap: var(--zb-space-sm);
    padding: 10px var(--zb-space-xl);
    background-color: var(--zb-riesgo-medio-bg);
    color: var(--zb-riesgo-medio-texto);
    border-bottom: 1px solid color-mix(in srgb, var(--zb-riesgo-medio) 20%, transparent);
  }

  .aviso p {
    flex: 1;
    min-width: 0;
  }

  .aviso svg {
    flex-shrink: 0;
    color: var(--zb-riesgo-medio);
  }

  .vista {
    flex: 1;
    min-height: 0;
    padding: var(--zb-space-xl);
  }

  .mapa-vista {
    display: grid;
    grid-template-columns: var(--zb-sidebar-ancho) minmax(0, 1fr);
    gap: var(--zb-space-lg);
    align-items: stretch;
  }

  .lateral {
    display: flex;
    flex-direction: column;
    gap: var(--zb-space-md);
    min-height: 0;
    max-height: calc(100vh - var(--zb-topbar-alto) - 2 * var(--zb-space-xl) - 44px);
    overflow-y: auto;
    padding-right: 2px;
  }

  .kpis {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: var(--zb-space-md);
  }

  .kpis.publico {
    grid-template-columns: 1fr 1fr;
  }

  .kpis.publico > :global(.kpi:last-child) {
    grid-column: 1 / -1;
  }

  .privacidad {
    flex: 1;
    min-width: 0;
    color: var(--m3c-on-surface-variant);
  }

  .lienzo {
    position: relative;
    min-height: 0;
    border-radius: var(--zb-radius-lg);
  }

  .pagina {
    overflow-y: auto;
  }

  .estado {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: var(--zb-space-sm);
    padding: var(--zb-space-2xl);
    text-align: center;
    color: var(--m3c-on-surface-variant);
  }

  .girador {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    border: 3px solid var(--m3c-secondary-container);
    border-top-color: var(--m3c-primary);
    animation: girar 900ms linear infinite;
  }

  @keyframes girar {
    to {
      transform: rotate(360deg);
    }
  }

  .estado.error .estado-icono {
    display: grid;
    place-items: center;
    width: 56px;
    height: 56px;
    border-radius: var(--zb-radius-full);
    background-color: var(--zb-riesgo-critico-bg);
    color: var(--zb-riesgo-critico);
  }

  .mensaje {
    max-width: 46ch;
  }

  .pie-pagina {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--zb-space-md);
    flex-wrap: wrap;
    padding: 10px var(--zb-space-xl);
    border-top: 1px solid var(--m3c-surface-container);
    background-color: var(--m3c-surface-container-lowest);
    color: var(--m3c-on-surface-variant);
  }

  @media (max-width: 1180px) {
    .mapa-vista {
      grid-template-columns: minmax(0, 1fr);
    }

    .lateral {
      max-height: none;
      order: 2;
    }

    .lienzo {
      order: 1;
      min-height: 520px;
    }
  }

  @media (max-width: 640px) {
    .vista {
      padding: var(--zb-space-md);
    }

    .mapa-vista {
      gap: var(--zb-space-md);
    }

    .lateral {
      display: contents;
      order: 0;
      max-height: none;
      overflow: visible;
      padding-right: 0;
    }

    .lateral > :global(*) {
      order: 3;
    }

    .kpis,
    .kpis.publico {
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: var(--zb-space-sm);
    }

    .kpis :global(.kpi) {
      padding: 12px;
    }

    .lateral > .kpis {
      order: 0;
    }

    .lateral > :global(.filtros) {
      order: 2;
    }

    .kpis.publico > :global(.kpi:last-child) {
      grid-column: auto;
    }

    .lienzo {
      order: 1;
      height: 50vh;
      min-height: 360px;
    }
  }
</style>

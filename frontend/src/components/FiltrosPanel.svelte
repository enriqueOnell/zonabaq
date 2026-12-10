<script>
  import { Button, Icon, SelectOutlined, Switch } from 'm3-svelte'
  import iconFiltro from '@ktibow/iconset-material-symbols/filter-list.js'
  import iconLimpiar from '@ktibow/iconset-material-symbols/filter-alt-off.js'
  import { AMENAZAS } from '../lib/etiquetas.js'
  import { numero } from '../lib/formato.js'
  import { territorio } from '../state/territorio.svelte.js'

  const esPublico = $derived(territorio.esPublico)

  const opcionesLocalidad = $derived([
    { text: 'Todas las localidades', value: '' },
    ...territorio.opciones.localidades.map((localidad) => ({ text: localidad, value: localidad })),
  ])

  const opcionesBarrio = $derived([
    { text: 'Todos los barrios', value: '' },
    ...territorio.opciones.barrios.map((barrio) => ({ text: barrio, value: barrio })),
  ])

  const opcionesZona = $derived([
    { text: 'Todas las zonas (ZI, ZD, ZF)', value: '' },
    ...territorio.opciones.zonas.map((zona) => ({ text: zona.etiqueta, value: zona.valor })),
  ])

  const opcionesAmenaza = $derived([
    { text: 'Todas las amenazas', value: '' },
    ...AMENAZAS.map((amenaza) => ({ text: amenaza.etiqueta, value: amenaza.valor })),
  ])
</script>

<section class="filtros" aria-labelledby="titulo-filtros">
  <div class="filtros-cabecera">
    <h2 id="titulo-filtros" class="zb-title-md">
      {esPublico ? 'Explorar zonas' : 'Filtros y prioridad'}
    </h2>
    <span class="contador zb-label-md zb-num">
      <Icon icon={iconFiltro} size={14} />
      {#if esPublico}
        {numero(territorio.zonasPublicas.length)} zonas
      {:else}
        {numero(territorio.filtrados.length)} predios
      {/if}
    </span>
  </div>

  {#if esPublico}
    <p class="nota zb-body-sm">
      Información agregada por zona. No se exponen predios individuales ni hogares (Ley 1581 de
      2012).
    </p>
  {/if}

  <div class="campos">
    <SelectOutlined
      label="Localidad"
      width="100%"
      value={territorio.filtros.localidad}
      options={opcionesLocalidad}
      onchange={(evento) => territorio.fijarFiltro('localidad', evento.currentTarget.value)}
    />
    {#if !esPublico}
      <SelectOutlined
        label="Barrio"
        width="100%"
        value={territorio.filtros.barrio}
        options={opcionesBarrio}
        onchange={(evento) => territorio.fijarFiltro('barrio', evento.currentTarget.value)}
      />
      <SelectOutlined
        label="Zona de amenaza"
        width="100%"
        value={territorio.filtros.idZona}
        options={opcionesZona}
        onchange={(evento) => territorio.fijarFiltro('idZona', evento.currentTarget.value)}
      />
    {/if}
    <SelectOutlined
      label="Tipo de amenaza"
      width="100%"
      value={territorio.filtros.tipoAmenaza}
      options={opcionesAmenaza}
      onchange={(evento) => territorio.fijarFiltro('tipoAmenaza', evento.currentTarget.value)}
    />
  </div>

  {#if !esPublico}
    <div class="obras">
      <label class="obras-fila">
        <Switch
          checked={territorio.filtros.soloObras2026}
          onchange={(evento) =>
            territorio.fijarFiltro('soloObras2026', evento.currentTarget.checked)}
        />
        <span class="obras-texto zb-body-md">Obras 2026 sin visita</span>
        <span class="obras-cuenta zb-label-sm zb-num">
          ({numero(territorio.auditoria.alerta_2026_sin_visita_total ?? 0)})
        </span>
      </label>
    </div>
  {/if}

  {#if territorio.filtrosActivos || (esPublico && territorio.zonaSeleccionada)}
    <Button variant="text" size="s" iconType="left" onclick={() => territorio.limpiarFiltros()}>
      <Icon icon={iconLimpiar} size={18} />
      Limpiar filtros
    </Button>
  {/if}
</section>

<style>
  .filtros {
    display: flex;
    flex-direction: column;
    gap: var(--zb-space-md);
    padding: var(--zb-space-lg);
    border-radius: var(--zb-radius-lg);
    background-color: var(--m3c-surface-container-lowest);
  }

  .filtros-cabecera {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--zb-space-sm);
  }

  .contador {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: var(--zb-radius-full);
    background-color: var(--m3c-primary-container-subtle);
    color: var(--m3c-on-primary-container);
    white-space: nowrap;
  }

  .nota {
    margin-top: -4px;
    color: var(--m3c-on-surface-variant);
  }

  .campos {
    display: flex;
    flex-direction: column;
    gap: var(--zb-space-md);
  }

  .obras-fila {
    display: flex;
    align-items: center;
    gap: var(--zb-space-sm);
    cursor: pointer;
    user-select: none;
  }

  .obras-texto {
    color: var(--m3c-on-surface);
  }

  .obras-cuenta {
    color: var(--m3c-on-surface-variant);
  }

  @media (max-width: 640px) {
    .campos {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: var(--zb-space-sm);
    }
  }
</style>

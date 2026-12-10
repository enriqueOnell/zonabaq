<script>
  import { Icon } from 'm3-svelte'
  import iconAdmin from '@ktibow/iconset-material-symbols/admin-panel-settings.js'
  import iconCheck from '@ktibow/iconset-material-symbols/check.js'
  import iconExpand from '@ktibow/iconset-material-symbols/expand-more.js'
  import iconPublico from '@ktibow/iconset-material-symbols/public.js'
  import iconShield from '@ktibow/iconset-material-symbols/shield-person.js'
  import { ROLES } from '../lib/etiquetas.js'

  /** @type {{ valor: 'funcionario' | 'consulta_publica', onchange?: (valor: string) => void }} */
  let { valor = 'consulta_publica', onchange = () => {} } = $props()

  const roles = [
    ROLES.find((rol) => rol.valor === 'consulta_publica'),
    ROLES.find((rol) => rol.valor === 'funcionario'),
  ]

  /** @type {'funcionario' | 'consulta_publica'} */
  let rolSeleccionado = $state('consulta_publica')
  let abierto = $state(false)
  /** @type {HTMLDivElement | undefined} */
  let contenedor
  /** @type {HTMLButtonElement | undefined} */
  let botonDisparador

  const esFuncionario = (rol) => rol === 'funcionario'
  const iconoRol = (rol) => (esFuncionario(rol) ? iconAdmin : iconPublico)
  const iconoResumen = $derived(esFuncionario(rolSeleccionado) ? iconShield : iconPublico)
  const tituloRol = (rol) =>
    esFuncionario(rol) ? 'Modo Gestión Territorial' : 'Modo Consulta Pública'
  const otroRol = $derived(
    rolSeleccionado === 'funcionario' ? 'consulta_publica' : 'funcionario',
  )

  function alternar() {
    if (abierto) {
      abierto = false
      return
    }

    rolSeleccionado = valor
    abierto = true
  }

  /** @param {'funcionario' | 'consulta_publica'} rol */
  function acceder(rol) {
    onchange(rol)
    abierto = false
  }

  /** @param {MouseEvent} evento */
  function cerrarAlHacerClicFuera(evento) {
    if (abierto && !contenedor?.contains(evento.target)) abierto = false
  }

  /** @param {KeyboardEvent} evento */
  function cerrarConEscape(evento) {
    if (!abierto || evento.key !== 'Escape') return
    abierto = false
    botonDisparador?.focus()
  }
</script>

<svelte:document onclick={cerrarAlHacerClicFuera} />
<svelte:window onkeydown={cerrarConEscape} />

<div class="selector-rol" bind:this={contenedor}>
  <button
    bind:this={botonDisparador}
    type="button"
    class="disparador"
    aria-label={`Cambiar modo. Rol actual: ${valor === 'funcionario' ? 'Funcionario' : 'Público'}`}
    aria-haspopup="dialog"
    aria-expanded={abierto}
    aria-controls="popover-selector-rol"
    onclick={alternar}
  >
    <Icon icon={iconoRol(valor)} size={18} />
    <span>{valor === 'funcionario' ? 'Funcionario' : 'Público'}</span>
    <Icon icon={iconExpand} size={18} />
  </button>

  {#if abierto}
    <div
      id="popover-selector-rol"
      class="popover"
      role="dialog"
      aria-label="Selector rápido de rol"
    >
      <div class="opciones-rol" role="group" aria-label="Preseleccionar modo">
        {#each roles as rol (rol.valor)}
          <button
            type="button"
            class={['opcion-rol', { seleccionada: rolSeleccionado === rol.valor }]}
            aria-pressed={rolSeleccionado === rol.valor}
            onclick={() => (rolSeleccionado = rol.valor)}
          >
            {#if rolSeleccionado === rol.valor}
              <Icon icon={iconCheck} size={16} />
            {/if}
            <span>{rol.etiqueta}</span>
          </button>
        {/each}
      </div>

      <div class="resumen-rol" aria-live="polite">
        <div class="icono-rol" aria-hidden="true">
          <Icon icon={iconoResumen} size={32} />
        </div>
        <h2>{tituloRol(rolSeleccionado)}</h2>
      </div>

      <div class="acciones">
        <button
          type="button"
          class="accion-principal"
          onclick={() => acceder(rolSeleccionado)}
        >
          Acceder como {rolSeleccionado === 'funcionario' ? 'Funcionario' : 'Público'}
        </button>
        <button
          type="button"
          class="accion-secundaria"
          onclick={() => acceder(otroRol)}
        >
          Acceder como {otroRol === 'funcionario' ? 'Funcionario' : 'Público'}
        </button>
      </div>
    </div>
  {/if}
</div>

<style>
  .selector-rol {
    position: relative;
    z-index: 40;
    flex-shrink: 0;
  }

  .disparador {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 4px;
    min-height: 40px;
    padding: 0 17px;
    border: 1px solid color-mix(in srgb, var(--m3c-primary) 30%, transparent);
    border-radius: var(--zb-radius-full);
    background: var(--m3c-primary-container);
    color: var(--m3c-on-primary-container);
    font-family: var(--zb-font-body);
    font-size: 12px;
    font-weight: 500;
    letter-spacing: 0.4px;
    white-space: nowrap;
    cursor: pointer;
    transition:
      background-color var(--zb-motion-estado),
      box-shadow var(--zb-motion-estado);
  }

  .disparador:hover {
    background: color-mix(in srgb, var(--m3c-primary-container) 82%, var(--m3c-primary));
  }

  .popover {
    position: absolute;
    top: 48px;
    right: 0;
    z-index: 50;
    display: flex;
    flex-direction: column;
    gap: 16px;
    box-sizing: border-box;
    width: min(288px, calc(100vw - 32px));
    padding: 20px;
    border: 1px solid color-mix(in srgb, var(--m3c-outline-variant) 60%, transparent);
    border-radius: var(--zb-radius-xl);
    background: var(--m3c-surface-container-lowest);
    box-shadow: 0 20px 25px -5px rgb(0 0 0 / 10%), 0 8px 10px -6px rgb(0 0 0 / 10%);
  }

  .opciones-rol {
    display: flex;
    width: 100%;
    padding: 4px;
    border: 1px solid color-mix(in srgb, var(--m3c-outline-variant) 50%, transparent);
    border-radius: var(--zb-radius-full);
    background: var(--m3c-surface-container-low);
  }

  .opcion-rol {
    display: inline-flex;
    flex: 1;
    align-items: center;
    justify-content: center;
    gap: 4px;
    min-height: 36px;
    padding: 0 10px;
    border: 0;
    border-radius: var(--zb-radius-full);
    background: transparent;
    color: var(--m3c-on-surface-variant);
    font-family: var(--zb-font-body);
    font-size: 12px;
    font-weight: 500;
    letter-spacing: 0.4px;
    white-space: nowrap;
    cursor: pointer;
    transition:
      background-color var(--zb-motion-estado),
      color var(--zb-motion-estado);
  }

  .opcion-rol.seleccionada {
    background: var(--m3c-primary-container);
    color: var(--m3c-on-primary-container);
  }

  .resumen-rol {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
    padding: 8px 0;
  }

  .icono-rol {
    display: grid;
    place-items: center;
    width: 64px;
    height: 64px;
    border-radius: var(--zb-radius-full);
    background: color-mix(in srgb, var(--m3c-primary-container) 60%, transparent);
    color: var(--m3c-primary);
  }

  .resumen-rol h2 {
    margin: 0;
    color: var(--m3c-on-surface);
    font-family: var(--zb-font-display);
    font-size: 14px;
    font-weight: 600;
    line-height: 20px;
    letter-spacing: 0.1px;
    text-align: center;
  }

  .acciones {
    display: flex;
    flex-direction: column;
    gap: 4px;
    width: 100%;
    padding-top: 5px;
    border-top: 1px solid var(--m3c-surface-container);
  }

  .accion-principal,
  .accion-secundaria {
    width: 100%;
    border: 0;
    border-radius: var(--zb-radius-full);
    font-family: var(--zb-font-body);
    cursor: pointer;
    transition:
      background-color var(--zb-motion-estado),
      color var(--zb-motion-estado);
  }

  .accion-principal {
    min-height: 40px;
    padding: 8px 16px;
    background: var(--m3c-primary);
    color: var(--m3c-on-primary);
    font-size: 14px;
    font-weight: 500;
    line-height: 20px;
    letter-spacing: 0.1px;
  }

  .accion-principal:hover {
    background: var(--m3c-primary-dim);
  }

  .accion-secundaria {
    min-height: 36px;
    padding: 8px 16px;
    background: transparent;
    color: var(--m3c-primary);
    font-size: 12px;
    font-weight: 500;
    line-height: 16px;
    letter-spacing: 0.4px;
  }

  .accion-secundaria:hover {
    background: color-mix(in srgb, var(--m3c-primary) 8%, transparent);
  }

  button:focus-visible {
    outline: 2px solid var(--m3c-primary);
    outline-offset: 2px;
  }
</style>

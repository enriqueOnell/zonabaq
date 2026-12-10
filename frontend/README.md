# ZonaBQuilla — Tablero Territorial

Frontend del tablero de riesgo de Barranquilla con dos roles conmutables sin
recargar la página: **consulta pública** (por defecto, agregada por zona) y
**funcionario** (con detalle de predios y hogares). Svelte 5 (runas) + Vite +
[m3-svelte](https://github.com/Kendell-Rupke/m3-svelte) (Material 3) + Leaflet.

## Comandos

```bash
npm install
npm run dev        # http://localhost:5173 (copia el snapshot antes de arrancar)
npm run build      # compila a dist/ (vuelve a copiar el snapshot)
npm run preview    # sirve la compilación
npm run tema       # regenera src/theme.css desde la semilla cívica
```

El backend debe estar en `http://127.0.0.1:8000`:

```bash
cd ../backend
source .venv/bin/activate
uvicorn app.api.main:app --reload
```

Sin backend la aplicación funciona igual: `src/services/apiClient.js` cae al
snapshot `public/datos_app.json` y muestra un aviso discreto con la opción de
reintentar la API. Ese archivo se copia desde `backend/output/datos_app.json`
en `predev`/`prebuild` (`scripts/copiar-datos.mjs`).

## Estructura

```
src/
  App.svelte                 # shell: barra superior, estados, KPIs y las tres vistas
  app.css                    # roles M3 del DESIGN.md, tipografía, tokens, Leaflet y chips
  theme.css                  # paleta generada con m3-svelte/etc/colors
  components/
    TopAppBar.svelte         # marca + pestañas según el rol + selector de rol
    SegmentedRol.svelte      # píldora de rol y popover de acceso rápido
    KpiCard.svelte           # tarjeta de indicador
    FiltrosPanel.svelte      # público: localidad + amenaza; funcionario: + barrio, zona y obras
    RankingPrioridad.svelte  # lista priorizada de inmuebles (solo funcionario)
    ListaZonas.svelte        # lista de las 14 zonas con amenaza, localidad y medida (público)
    Mapa.svelte              # Leaflet: zonas, cauces, puntos y chips de medida
    PanelDetalle.svelte      # hoja lateral M3 con score, nivel y atributos (funcionario)
    PanelZona.svelte         # hoja lateral con el resumen agregado de una zona (público)
    TablaPlan.svelte         # plan de prevención; 5 columnas en modo público
    AlertaLluvia.svelte      # semáforo por estación; simulación solo para funcionario
    AuditoriaDatos.svelte    # trazabilidad de la limpieza (915 → 910, solo funcionario)
  lib/formato.js             # números, fechas y textos en es-CO
  lib/etiquetas.js           # catálogos por rol, amenazas, niveles, medidas y orientaciones
  services/apiClient.js      # API FastAPI con respaldo automático y filtro por rol
  state/territorio.svelte.js # estado central con runas ($state.raw + $derived)
```

## Roles

La aplicación arranca en **consulta pública** (`consulta_publica`) y permite
cambiar a **funcionario** desde la píldora de la barra superior sin recargar la
página. Al abrirla, el popover permite preseleccionar un modo y confirmar el
cambio con el botón principal; la acción secundaria cambia directamente al otro
modo. La selección temporal del popover no cambia el rol activo hasta confirmar.

El popover se cierra al hacer clic fuera o presionar `Esc`. Está anclado al
extremo derecho de la píldora y limita su ancho al espacio disponible, también
en pantallas móviles de 390 px. El selector es un acceso rápido de interfaz:
no solicita usuario ni contraseña. El backend sigue aplicando la política de
acceso configurada para el rol funcionario.

Cada cambio confirmado vuelve a pedir `GET /api/territorio?rol={rol}` (con
respaldo al snapshot) y reinicia filtros, selección y simulación.

### Consulta pública (Ley 1581 de 2012)

- `inmuebles` siempre llega vacío: el mapa no dibuja predios y el sidebar no
  tiene ranking ni conteo de hogares. Solo se muestran las 14 zonas agregadas.
- Chips flotantes sobre cada zona con `código · medida` (`ZI-01 · Reubicar`).
- Tres indicadores: 14 zonas monitoreadas, 9 en intervención prioritaria y 10
  zonas con precaución por lluvia (4 de 4 estaciones).
- Filtros: solo `Localidad` y `Tipo de amenaza`, con lista de zonas filtrada.
- Hoja lateral (`PanelZona.svelte`) con nombre, amenaza, medida, inmuebles
  monitoreados, críticos/altos antes, meta `antes → después`, justificación y
  orientaciones preventivas. Sin predios, hogares ni teléfonos.
- Plan con 5 columnas: zona y localidad, amenaza, acción, justificación e
  impacto esperado. Se omiten `Personas` y los conteos sensibles.
- Alertas: semáforo por estación (`Normal` / `Precaución por lluvia`) con los
  valores reales; sin botón de simulación ni auditoría de limpieza.
- El pie y las hojas repiten el aviso de tratamiento agregado de datos.

### Funcionario

Mantiene la Fase 1: predicados individuales en canvas, ranking, filtros por
barrio/zona/obras 2026, hoja de detalle con score y atributos, plan con personas
y simulación de notificación agregada (`incluir_detalle=false`). El detalle por
hogar exige `ZONABQUILLA_FUNCIONARIO_API_KEY` y `X-API-Key` en el backend.

## Decisiones de implementación

- Los KPIs públicos son globales y no dependen de los filtros; solo el contador
  y la lista de zonas reflejan el filtro aplicado.
- Los chips se dibujan con `L.divIcon` y un `<button>` real para conservar
  teclado y foco; los clics se delegan en el contenedor de Leaflet.
- En público el mapa filtra también los polígonos, para que un filtro de
  localidad o amenaza oculte las zonas que no corresponden.
- `src/theme.css` se genera con `scripts/generar-tema.mjs`; los hex exactos del
  `DESIGN.md` se fijan en `src/app.css`.

## Verificación

```bash
npm run build
npx @sveltejs/mcp svelte-autofixer src/App.svelte
```

El proyecto usa `vite-plugin-functions-mixins` y `build.cssTarget: 'esnext'`
para que las funciones y mixins CSS de m3-svelte sobrevivan a la minificación.

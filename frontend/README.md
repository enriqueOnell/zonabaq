# ZonaBQuilla — Vista Funcionario (Fase 1)

Frontend de la vista funcionario para el análisis territorial del riesgo en
Barranquilla. Svelte 5 (runas) + Vite + [m3-svelte](https://github.com/Kendell-Rupke/m3-svelte)
(Material 3) + Leaflet.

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
  App.svelte                 # shell: barra superior, estados y las tres vistas
  app.css                    # roles M3 del DESIGN.md, tipografía, tokens y Leaflet
  theme.css                  # paleta generada con m3-svelte/etc/colors
  components/
    TopAppBar.svelte         # marca + pestañas + rol
    SegmentedRol.svelte      # Funcionario | Público (Público deshabilitado)
    KpiCard.svelte           # tarjeta de indicador
    FiltrosPanel.svelte      # localidad → barrio → zona, amenaza y obras 2026
    RankingPrioridad.svelte  # lista priorizada de inmuebles
    Mapa.svelte              # Leaflet: zonas, cauces, puntos y leyenda
    PanelDetalle.svelte      # hoja lateral M3 con score, nivel y atributos
    TablaPlan.svelte         # plan de prevención de las 14 zonas
    AlertaLluvia.svelte      # estaciones, umbrales y simulación de envío
    AuditoriaDatos.svelte    # trazabilidad de la limpieza (915 → 910)
  lib/formato.js             # números, fechas y textos en es-CO
  lib/etiquetas.js           # catálogos de amenazas, niveles y medidas
  services/apiClient.js      # API FastAPI con respaldo automático
  state/territorio.svelte.js # estado central con runas ($state.raw + $derived)
```

## Decisiones de la Fase 1

- Solo existen tres vistas: `mapa`, `plan` y `alertas`. La vista pública queda
  para la Fase 2 (el segmento está visible pero deshabilitado).
- Los indicadores se calculan del conjunto real (910 inmuebles), no de mocks:
  20 críticos, 163 personas en predios críticos, 67 vulnerables y 30 obras de
  2026 sin visita.
- La simulación de notificación se pide con `incluir_detalle=false`: la Fase 1
  muestra el total de hogares y no expone datos personales. El detalle por hogar
  exige `ZONABQUILLA_FUNCIONARIO_API_KEY` y `X-API-Key` en el backend.
- Los polígonos se colorean por `nivel_amenaza` del GeoJSON y los cauces se
  dibujan como líneas azules discontinuas.
- `src/theme.css` se genera con `scripts/generar-tema.mjs`; los hex exactos del
  `DESIGN.md` se fijan en `src/app.css`.

## Verificación

```bash
npm run build
npx @sveltejs/mcp svelte-autofixer src/App.svelte
```

El proyecto usa `vite-plugin-functions-mixins` y `build.cssTarget: 'esnext'`
para que las funciones y mixins CSS de m3-svelte sobrevivan a la minificación.

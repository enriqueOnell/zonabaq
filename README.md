# ZonaBQuilla

ZonaBQuilla es una solución de gestión preventiva de riesgos territoriales para
Barranquilla. Integra depuración de inmuebles, cálculo explicable de riesgo,
priorización de zonas, planes de prevención y alertas tempranas por lluvia en
una sola solución auditable. La solución aplica Privacidad por Diseño conforme
a la Ley 1581 de 2012: la vista pública muestra información agregada por zona
y los datos individuales quedan reservados al acceso autorizado de funcionario.

## Resultados clave sobre el dataset real

| Indicador | Resultado |
|---|---:|
| Depuración de inmuebles | 915 registros iniciales → 910 inmuebles válidos |
| Problemas corregidos | 5 duplicados eliminados y 3 coordenadas invertidas corregidas |
| Zonas prioritarias | 14 zonas con plan de prevención |
| Predios críticos proyectados | Reducción de 20 → 0 |
| Personas protegidas por la intervención | 163 personas salen del nivel crítico |
| Monitoreo meteorológico | 12 zonas evaluadas; 10 con alerta activa |

Los resultados reproducibles provienen del pipeline y de los archivos
comprometidos en `backend/output/`.

---

## Arquitectura y estructura del monorepo

```text
.
├── backend/                  # Motor ETL, API REST, repositorio SQLite y datos
│   ├── app/
│   │   ├── api/              # FastAPI: endpoints, CORS, autorización y errores
│   │   ├── domain/           # Puntaje de riesgo y generación del plan
│   │   ├── etl/              # Limpieza, alertas de lluvia y orquestación
│   │   └── repositories/     # SQLite, snapshot JSON y privacidad por rol
│   ├── data/                 # Datos fuente y diccionarios
│   ├── output/               # CSV, SQLite y snapshot generados
│   └── tests/                # Suite de regresión unittest
├── frontend/                 # Tablero web reactivo
│   ├── public/               # Respaldo offline y activos públicos
│   ├── scripts/              # Copia del snapshot y generación del tema
│   └── src/                  # Svelte 5, estado, componentes y servicios
└── docs/                     # Entrega documental e integración
```

- **Backend:** Python 3.14, pandas, NumPy, FastAPI y SQLite. Ejecuta la limpieza,
  el cálculo territorial, el plan y las alertas; expone datos agregados o
  granulares según el rol.
- **Frontend:** Svelte 5 con runas, Vite, m3-svelte/Material Design 3 y Leaflet.
  Presenta mapa, plan, alertas, filtros y vistas diferenciadas por rol. El
  cambio entre Público y Funcionario se confirma desde un popover en la barra
  superior, sin recargar la página.

---

## Guía rápida de arranque

Ejecute los pasos desde la raíz del repositorio.

### 1. Backend

Se requiere Python 3.14 y un entorno virtual local.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

# Regenera los cuatro artefactos deterministas de backend/output/
python -m app.etl.run_pipeline

# Levanta la API
uvicorn app.api.main:app --reload
```

La API queda disponible en `http://127.0.0.1:8000`; Swagger/OpenAPI en
`http://127.0.0.1:8000/docs`.

Antes de iniciar otra terminal para el frontend, recuerde que los comandos
Python deben ejecutarse desde `backend/` y las rutas de importación son absolutas
(`from app...`). Para ejecutar las pruebas:

```bash
cd backend
source .venv/bin/activate
python -m unittest discover -s tests -v
```

### 2. Frontend

Desde otra terminal:

```bash
cd frontend
npm install
npm run dev
```

La aplicación de desarrollo queda en `http://localhost:5173`.

Para generar la compilación de producción:

```bash
cd frontend
npm run build
```

La compilación se publica en `frontend/dist/`. También puede previsualizarse con
`npm run preview`.

### 3. Respaldo offline automático

Los comandos `npm run dev` y `npm run build` ejecutan automáticamente
`predev` y `prebuild`, respectivamente. Ambos llaman a
`frontend/scripts/copiar-datos.mjs`, que copia
`backend/output/datos_app.json` hacia
`frontend/public/datos_app.json`.

`frontend/src/services/apiClient.js` intenta primero la API local en
`http://127.0.0.1:8000`. Si el servidor no responde o no está disponible, cae
al snapshot `frontend/public/datos_app.json`, por lo que el tablero conserva una
vista funcional incluso sin el backend activo.

Opcionalmente, puede definir otro origen API al iniciar el frontend con
`VITE_API_BASE=http://127.0.0.1:8000 npm run dev`.

---

## Privacidad y roles (Ley 1581 de 2012)

La aplicación ofrece dos formas de consulta:

- **`consulta_publica` (predeterminada):** devuelve información agregada por
  zona. Omite inmuebles individuales, hogares, identificadores de inmuebles y
  listas de IDs de la auditoría. Cualquier rol desconocido falla hacia esta
  vista pública.
- **`funcionario`:** habilita la vista territorial granular de inmuebles y
  hogares. Si `ZONABQUILLA_FUNCIONARIO_API_KEY` está configurada, el servidor
  exige el encabezado `X-API-Key` coincidente.

El selector de rol en el frontend es un control de acceso rápido y no solicita
credenciales; la autorización real se aplica en el backend según la
configuración de la clave.

La simulación de notificaciones comparte datos individuales solo cuando se
solicita `incluir_detalle=true` y el entorno está autorizado por la clave
configurada. Solo se incluyen hogares con `acepta_notificaciones=true`; sus
datos se presentan con teléfono enmascarado, por ejemplo `300***4821`.

En modo demostración, la clave puede estar sin configurar para permitir la
vista agregada completa del funcionario; el detalle individual sigue bloqueado
hasta que `ZONABQUILLA_FUNCIONARIO_API_KEY` exista y `X-API-Key` coincida.

Ejemplo opcional de arranque protegido:

```bash
export ZONABQUILLA_FUNCIONARIO_API_KEY="clave-local-de-prueba"
cd backend
source .venv/bin/activate
uvicorn app.api.main:app --reload
```

No utilice claves reales en archivos versionados ni en ejemplos públicos.

---

## Contrato principal de la API

Los endpoints verificables son:

- `GET /api/territorio?rol=consulta_publica|funcionario`
- `GET /api/plan-prevencion`
- `GET /api/alertas-lluvia`
- `POST /api/simular-notificacion/{id_zona}?incluir_detalle=false`

Con detalle de hogar:

```bash
curl -X POST \
  -H "X-API-Key: clave-local-de-prueba" \
  "http://127.0.0.1:8000/api/simular-notificacion/ZD-01?incluir_detalle=true"
```

---

## Índice de entregables obligatorios

- [Resultados de riesgo](backend/output/resultados_riesgo.csv):
  puntaje, nivel y posición de prioridad por inmueble depurado.
- [Plan de prevención](backend/output/plan_prevencion.csv):
  14 zonas, medidas, impacto y orden de intervención.
- [Base territorial SQLite](backend/output/territorio.db):
  inmuebles, hogares, plan y alertas persistidos.
- [Snapshot JSON para la aplicación](backend/output/datos_app.json):
  respaldo reproducible usado por el frontend.
- [Código fuente del motor backend](backend/)
- [Código fuente del tablero frontend](frontend/)
- [Documento de integración (PDF)](docs/documento_integracion.pdf)
- [Fuente Markdown del documento de integración](docs/documento_integracion.md)

Estado documental actual: `docs/` es el andamiaje vacío del repositorio y aún
no contiene `documento_integracion.pdf` ni `documento_integracion.md`. Los
enlaces anteriores dejan identificadas las rutas obligatorias de entrega cuando
el documento sea incorporado. Los CSV, el SQLite y el snapshot sí están presentes
en `backend/output/`.

## Auditoría y reproducibilidad

El pipeline ETL puede volver a generar todos los entregables desde
`backend/data/`. Los resultados ya incluidos están limitados a los datos reales
comprometidos en el repositorio.

Para auditar el comportamiento esperado:

```bash
cd backend
source .venv/bin/activate
python -m unittest discover -s tests -v
```

La suite protege los 910 inmuebles finales, los 14 resultados del plan, las
12 zonas de alerta lluviosa (10 activas), la clasificación de riesgo, la
serialización estricta y el aislamiento de privacidad.

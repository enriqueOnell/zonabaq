# Documento Técnico y de Integración Institucional — ZonaBQuilla

**Sistema de Análisis de Riesgo Territorial, Planificación Preventiva y Alertas Tempranas para el Distrito de Barranquilla**  
*Arquitectura desacoplada, trazabilidad analítica, interoperabilidad institucional y privacidad por diseño (Ley 1581 de 2012).*

---

## 1. Resumen Ejecutivo y Propuesta de Valor (ZonaBQuilla)

Barranquilla enfrenta riesgos territoriales heterogéneos asociados a tres amenazas principales: **inundación por desbordamiento de arroyos** (`inundacion`, 7 zonas `ZI-01`–`ZI-07`), **remoción en masa en laderas** (`deslizamiento`, 5 zonas `ZD-01`–`ZD-05`) e **incendio de cobertura vegetal** (`incendio_forestal`, 2 zonas `ZF-01`–`ZF-02`), distribuidas en cinco localidades (`Centro`, `Norte`, `Occidente`, `Suroccidente` y `Suroriente`). La gestión reactiva basada únicamente en mapas estáticos de amenaza física resulta insuficiente porque dos predios en la misma zona de amenaza tienen niveles de riesgo distintos según su estado constructivo, ocupación, vulnerabilidad demográfica y condiciones socioeconómicas.

**ZonaBQuilla** resuelve esta brecha mediante un motor analítico determinístico y explicable que separa la *amenaza del sitio* del *riesgo integral del predio (0–100)*, automatiza la auditoría de calidad de datos, prioriza un **Plan de Prevención de 14 Zonas** y opera un módulo de **alertas tempranas pluviométricas** con estricto cumplimiento de Habeas Data.

| Indicador consolidado del piloto (ejecución real `run_pipeline.py`) | Valor verificado |
| --- | --- |
| Inmuebles depurados y evaluados (desde `915` registros crudos) | **910 inmuebles** (`1.220` hogares asociados) |
| Zonas de amenaza modeladas y georreferenciadas | **14 zonas** (`35` elementos GeoJSON: `28` polígonos + `7` cauces) |
| Distribución inicial por nivel de riesgo | **20 Crítico** · 282 Alto · 481 Medio · 127 Bajo |
| Población en predios críticos antes de intervención | **163 personas** (**67 vulnerables**: `<5` años, `60+` o discapacidad) |
| Reducción proyectada de criticidad con el Plan (14 zonas) | **20 → 0 predios críticos (−100 %)** · **163 personas protegidas** |
| Alertas tempranas por lluvia (septiembre 2026) | **10 de 12 zonas evaluadas en alerta** (`4` estaciones `EST-01`–`EST-04`) |

![Vista territorial de Funcionario en ZonaBQuilla](./assets/fig1_vista_funcionario_mapa.png)
*Figura 1. Prototipo visual de la vista **Funcionario** (`zonabquilla.pdf`, Figma): KPIs territoriales superiores, filtros en cascada, ranking de prioridad predial, mapa geoespacial por nivel de riesgo y panel de explicabilidad con los tres factores principales por predio. Nota: las capturas de `zonabquilla.pdf` ilustran el diseño de interfaz; todas las cifras técnicas de este informe corresponden al cálculo determinístico ejecutado en `backend/output/`.*

---

## 2. Arquitectura Técnica Desacoplada y Estándares Abiertos

La solución implementa una arquitectura por capas que aísla la limpieza de datos, las reglas de negocio puras, la persistencia y la capa de presentación:

```mermaid
flowchart LR
    A["Fuentes CSV / GeoJSON<br/>(backend/data/)"] --> B["ETL Limpieza<br/>(limpieza.py)"]
    B --> C["Motor de Riesgo y Plan<br/>(riesgo_rules.py)"]
    B --> D["Alertas Pluviométricas<br/>(alertas_lluvia.py)"]
    C --> E["TerritorioRepository<br/>(territorio_repo.py)"]
    D --> E
    E --> F["SQLite (territorio.db)<br/>+ CSVs + datos_app.json"]
    F --> G["API REST FastAPI<br/>(/api/* + OpenAPI /docs)"]
    G --> H["Cliente Svelte 5 + Leaflet<br/>+ Material Design 3"]
```

- **Backend (`backend/`):** Python `3.14`, `pandas`/`numpy` para procesamiento vectorizado y determinístico, `FastAPI` (`backend/app/api/main.py`) con regeneración automática en `lifespan` si faltan artefactos, manejo global de errores (`503` ante fallos de archivos/SQLite sin exponer trazas) y serialización estricta (`serialization.py`) que reemplaza valores no finitos (`NaN`/`Inf`) para garantizar conformidad **RFC 8259**.
- **Frontend (`frontend/src/`):** Aplicación **Svelte 5** (runas `$state.raw` y `$derived`), **Vite**, **m3-svelte** (Material Design 3) y **Leaflet 1.9.4** sobre capas GeoJSON. Si la API local no responde, `apiClient.js` conmuta de forma transparente al snapshot estático `datos_app.json` preservando el filtrado por rol.
- **Estándares abiertos adoptados:** **GeoJSON (RFC 7946)** en sistema de referencia **WGS84 (EPSG:4326)**, **REST / JSON (RFC 8259)**, **OpenAPI 3.1** (documentación interactiva automática en `/docs`) y **CSV UTF-8** interoperable (`resultados_riesgo.csv` y `plan_prevencion.csv`).

---

## 3. Trazabilidad del Pipeline de Datos y Modelo Explicable (0–100)

### 3.1 Auditoría de Calidad de Datos (`backend/app/etl/limpieza.py`)
Antes de calcular el riesgo, `limpiar_inmuebles()` ejecuta cinco controles auditables sobre `inmuebles.csv` (`915 → 910` registros finales):

| Control automático | Hallazgo corregido en `inmuebles.csv` | Regla implementada en `limpieza.py` |
| --- | --- | --- |
| **1. Duplicidad** | **5 duplicados eliminados** (`INM-00033`, `INM-00122`, `INM-00210`, `INM-00307`, `INM-00739`; `0` conflictos) | Ordena por completitud de campos (`notna().sum()`) y conserva el registro más completo |
| **2. Georreferenciación** | **3 coordenadas invertidas** (`INM-00067`, `INM-00142`, `INM-00259`); `0` inválidas fuera de WGS84 | Detecta `latitud < 0` y `longitud > 0`, permuta pares y valida rangos `[-90,90]` / `[-180,180]` |
| **3. Normalización** | **6 barrios en mayúsculas** (`INM-00020`, `INM-00045`, `INM-00083`, `INM-00296`, `INM-00483`, `INM-00590`) | Normaliza espacios y capitalización preservando conectores (`de`, `del`, `la`, `las`, `los`) |
| **4. Completitud** | **37 vacíos imputados** (`22` en `estado_estructural` + `15` en `material_predominante`) | Imputa por moda del `barrio` y, en ausencia, moda global |
| **5. Control urbano 2026** | **41 obras de 2026** detectadas; **30 alertas** `alerta_2026_sin_visita` | Marca construcciones con `anio_construccion_aprox == 2026` y `fecha_ultima_visita` vacía |

### 3.2 Modelo de Riesgo Multifactorial y Explicabilidad (`backend/app/domain/riesgo_rules.py`)
`evaluar_riesgo_inmuebles()` integra inmuebles, hogares (`hogares.csv`) y zonas (`zonas_amenaza.geojson`) mediante cuatro dimensiones normalizadas en `[0, 1]`:

1. **Amenaza (`dim_amenaza`):** `0.60 × a_base + 0.40 × a_prox`, combinando `nivel_amenaza` (`alta: 1.0`, `media: 0.62`, `baja: 0.25`) y proximidad física según tipo (`distancia_cauce_m`, `pendiente_terreno_pct` o `distancia_vegetacion_m`).
2. **Vulnerabilidad Física (`dim_v_fisica`):** `0.25 × material + 0.25 × estado_estructural + 0.20 × tipo_ocupacion + 0.15 × infraestructura (muro/alcantarillado) + 0.15 × min(eventos_previos/3, 1)`.
3. **Vulnerabilidad Social (`dim_v_social`):** `0.45 × v_demog + 0.35 × sisben_max + 0.20 × tenencia_max`, evitando divisiones `0/0` y ponderando proporción de menores de 5 años, adultos mayores y personas con discapacidad, grupo SISBÉN (`A: 1.0` a `D: 0.2`) y tenencia (`Posesión sin título: 1.0` a `Propia: 0.2`).
4. **Exposición (`dim_exposicion`):** `clip(0.68 + (num_personas / 10) × 0.32, 0.68, 1.0)` cuando `num_personas > 0` (y `0.0` si está desocupado).

El índice compuesto utiliza compresión no lineal para discriminar predios extremos y clasificar los niveles:

$$\text{puntaje} = \text{round}\Big(\big[\text{dim\_amenaza} \times (0.5\cdot\text{dim\_v\_fisica} + 0.5\cdot\text{dim\_v\_social}) \times \text{dim\_exposicion}\big]^{0.72} \times 100,\; 2\Big)$$

- **Umbrales (`clasificar_nivel`):** `Crítico ≥ 75` · `Alto ≥ 50` · `Medio ≥ 25` · `Bajo < 25` · `Sin dato` (valores no finitos).
- **Explicabilidad (`top_razones`):** antes de ordenar el padrón por prioridad, se seleccionan los **3 factores de mayor puntaje individual** por predio (ej. `#1 INM-00786`, `86.02/100 Crítico` en `ZD-05 Las Palmas`: amenaza alta de deslizamiento, pendiente de `54.6 %` y estado estructural malo).
- **Plan de 14 Zonas (`generar_plan_prevencion`):** clasifica cada zona en **`Reubicar`** (`3` zonas: `ZD-01`, `ZI-01`, `ZI-07` — cuando `criticos_antes ≥ 4` o `amenaza_alta ≥ 60 %` con `≥ 2` críticos), **`Mitigar`** (`6` zonas: `ZI-05`, `ZD-04`, `ZD-03`, `ZD-05`, `ZI-03`, `ZI-06` — obras de drenaje/contención y reforzamiento), **`Vigilar y controlar ocupación`** (`3` zonas: `ZI-04`, `ZI-02`, `ZD-02` — `≥ 2` obras 2026 sin visita) y **`Comunicar`** (`2` zonas: `ZF-01`, `ZF-02`).

### 3.3 Módulo de Alertas Tempranas por Lluvia (`backend/app/etl/alertas_lluvia.py`)
`calcular_alertas_lluvia()` cruza las `2.880` lecturas horarias de `lluvia_horaria_sep2026.csv` y la cobertura de `estaciones_lluvia.csv` (`EST-01` Suroccidente, `EST-02` Suroriente, `EST-03` Centro y `EST-04` Norte) frente al atributo `umbral_lluvia_mm_h` de `zonas_amenaza.geojson`. En el piloto, **10 de las 12 zonas con umbral pluviométrico** superan su límite horario (picos entre `31.9` y `47.0 mm/h`; máximo exceso `+22.0 mm/h` en `ZI-06 Puerto Nuevo`, estación `EST-04`), contabilizando únicamente hogares con consentimiento expreso (`hogares_notificables`).

![Módulo de Alertas Tempranas y Auditoría de Datos](./assets/fig2_alertas_lluvia_auditoria.png)
*Figura 2. Vista **Alertas y Auditoría** (`zonabquilla.pdf`, Figma): comparación de pluviómetros por estación frente al umbral en `mm/h`, tabla de simulación preventiva con contacto enmascarado (`300***4821`) y tablero de trazabilidad **Calidad de Datos Depurados** (`915 → 910` predios, `5` duplicados, `3` coordenadas, `6` barrios, `37` vacíos).*

---

## 4. Interoperabilidad e Integración con Sistemas Institucionales

El **Patrón Repository** implementado en `TerritorioRepository` (`backend/app/repositories/territorio_repo.py`) encapsula las lecturas y escrituras atómicas (`_guardar_sqlite`, `obtener_datos_por_rol`, `obtener_hogares_notificables_zona`). Esta abstracción permite migrar el motor de persistencia desde **SQLite (`territorio.db`)** hacia **PostgreSQL + PostGIS** —indexando geometrías espaciales con índices GiST y consultas `ST_Within`/`ST_Distance`— **sin modificar** el dominio (`riesgo_rules.py`), los contratos REST de FastAPI ni el cliente Svelte.

| Sistema / Fuente oficial | Llave de cruce y estándar | Frecuencia de actualización | Rol en el pipeline ZonaBQuilla |
| --- | --- | --- | --- |
| **Catastro Distrital / IGAC** | `codigo_predial` + geometría predial (`EPSG:4326`) | **Batch mensual / trimestral** | Actualiza avalúo, uso, área construida, estratificación y nuevas construcciones |
| **SISBÉN IV (DNP)** | Identificador de hogar anonimizado + `grupo_sisben` | **Batch trimestral** | Sincroniza carencias socioeconómicas (`A`–`D`) y composición demográfica vulnerable |
| **POT Barranquilla / Gestión del Riesgo** | `id_zona` + polígonos `GeoJSON RFC 7946` + actas de visita | **Batch semanal** (visitas) / **Semestral** (POT) | Refresca rondas de arroyo, laderas susceptibles y cierra alertas `alerta_2026_sin_visita` |
| **IDEAM / Red Pluviométrica Distrital** | `id_estacion` (`EST-01`..`EST-N`) vía API/Webhook JSON | **Tiempo real (cada 5–15 min)** | Alimenta `calcular_alertas_lluvia()` para detección inmediata de superación de umbrales |

**Evolución multicanal de notificaciones:** Actualmente `POST /api/simular-notificacion/{id_zona}` consulta en SQLite los hogares con `acepta_notificaciones = 1` ordenados por puntaje de riesgo y respetando `canal_contacto_preferido` (`WhatsApp`, `SMS`, `Llamada`, `Visita presencial`). En fase productiva, el endpoint se conecta mediante colas asíncronas a pasarelas institucionales de **SMS masivo**, **WhatsApp Business API**, correo electrónico y **llamadas automatizadas IVR / sirenas comunitarias**, manteniendo auditoría de entrega sin exponer datos personales en el frontend.

---

## 5. Gobernanza, Seguridad y Cumplimiento de Ley 1581 de 2012 (Habeas Data)

ZonaBQuilla incorpora **Privacidad por Diseño y por Defecto** en toda la cadena de datos:

- **Arranque seguro y comportamiento *fail-closed*:** Tanto `GET /api/territorio` (`main.py`) como `EstadoTerritorio` (`territorio.svelte.js`) inician por defecto en el rol `consulta_publica`. Cualquier valor distinto o no reconocido decae automáticamente a `consulta_publica`.
- **Aislamiento en servidor y cliente:** En `consulta_publica`, `obtener_datos_por_rol()` retorna `inmuebles = []`, `hogares = []` y aplica `_auditoria_publica()`, que elimina cualquier clave `*_ids` o lista individual. La función `normalizar()` en `apiClient.js` replica este bloqueo incluso cuando la aplicación opera offline con el snapshot `datos_app.json`.
- **Control de acceso y minimización de PII:** El rol `funcionario` valida el header `X-API-Key` en tiempo constante (`secrets.compare_digest`) frente a `ZONABQUILLA_FUNCIONARIO_API_KEY`; para `POST /api/simular-notificacion/{id_zona}?incluir_detalle=true`, la clave configurada es estrictamente obligatoria (`403` en caso contrario). El esquema omite nombres propios y cédulas, enmascara teléfonos (`300***4821`) y filtra obligatoriamente `acepta_notificaciones = True` (**992** de **1.220** hogares en el piloto).

| Vista **Funcionario** (Figura 1) | Vista **Consulta Pública** (Figuras 3 y 4) |
| --- | --- |
| Predios georreferenciados (`910` fichas), `id_inmueble`, `puntaje`, `top_razones`, obras `2026` sin visita y simulación por hogar (`X-API-Key`) | Exclusivamente `14` zonas agregadas (`GeoJSON` + `plan_prevencion` + semáforo de lluvia), cero predios individuales, cero IDs de auditoría y guías preventivas |

![Vista Consulta Pública en escritorio](./assets/fig3_consulta_publica_mapa.png)
*Figura 3. Vista **Consulta Pública** (`zonabquilla.pdf`, Figma): muestra únicamente las 14 zonas agregadas, el nivel de intervención y las orientaciones preventivas ciudadanas, suprimiendo coordenadas prediales y atributos socioeconómicos individuales.*

![Vista móvil ciudadana en Consulta Pública](./assets/fig4_movil_publico_mapa.png)
*Figura 4. Vista móvil responsiva en rol **Público** (`zonabquilla.pdf`, Figma): navegación accesible mediante tarjeta inferior deslizable (*bottom sheet*) para consulta comunitaria de alertas y acciones distritales.*

---

## 6. Viabilidad Operativa, Costos y Escalabilidad

El proyecto garantiza un **bajo Costo Total de Propiedad (TCO)** al construirse **100 % sobre estándares y software open-source sin licencias propietarias** (`Python`, `FastAPI`, `pandas`, `SQLite`/`PostgreSQL+PostGIS`, `Svelte 5`, `Leaflet`), apto para despliegue en contenedores Docker sobre servidores municipales o nube pública. Además, el modelo incorpora un catálogo de costos de referencia (`costos_referencia.csv` — desde `$350.000 COP` por visita técnica hasta `$135.000.000 COP` por reubicación VIP/VIS o `$18.000.000/m` por canalización) que permite justificar financieramente por qué **mitigar** en `6` zonas y **vigilar** en `3` reduce drásticamente el gasto frente a reubicaciones tardías, concentrando la reubicación exclusivamente en las `3` zonas no mitigables (`ZD-01`, `ZI-01`, `ZI-07`).

| Fase de escalamiento | Alcance técnico e institucional | Entregables clave |
| --- | --- | --- |
| **Fase 1 · Piloto Validado (Actual)** | ETL determinístico, SQLite/JSON, API FastAPI con RBAC Ley 1581 y tablero dual Svelte 5 + Leaflet | `resultados_riesgo.csv`, `plan_prevencion.csv`, `territorio.db`, `/docs` OpenAPI |
| **Fase 2 · Integración Distrital** | Migración de `TerritorioRepository` a **PostgreSQL + PostGIS**; conectores batch con Catastro/IGAC, SISBÉN IV y POT | Sincronización automática predial, gestión de visitas 2026 y autenticación SSO/IAM |
| **Fase 3 · Operación 24/7** | Ingesta telemétrica IDEAM (5–15 min) + colas asíncronas hacia pasarelas SMS, WhatsApp Business e IVR | Alertamiento temprano automatizado por cuenca y tablero gerencial de inversión |

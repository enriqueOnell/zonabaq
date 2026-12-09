# ZonaBQuilla — Backend

Backend en Python 3.14 + FastAPI + pandas para análisis de riesgo territorial, planes de prevención por zona y alertas tempranas por lluvia.

---

## 1. Arquitectura en capas (`app/`)

- `app/etl/`:
  - `limpieza.py`: Depura `data/inmuebles.csv` y genera el reporte de auditoría.
  - `alertas_lluvia.py`: Cruza lecturas horarias de lluvia, estaciones, umbrales del GeoJSON y hogares notificables.
  - `run_pipeline.py`: Orquesta el flujo completo de lectura, transformación y persistencia en `output/`.
- `app/domain/`:
  - `riesgo_rules.py`: Reglas de negocio puras (cálculo de puntaje 0–100, clasificación de niveles, `top_razones` y generación del plan de prevención por las 14 zonas).
- `app/repositories/`:
  - `serialization.py`: Serialización estricta RFC 8259 (`to_jsonable`, `records_from_dataframe`, `dumps_strict`) para evitar `NaN`/`Infinity` y tipos numpy en respuestas JSON.
  - `territorio_repo.py`: Escritura atómica de entregables en `output/`, filtrado por rol (Ley 1581 de 2012) y consultas SQLite.
- `app/api/`:
  - `main.py`: Endpoints FastAPI, CORS, `lifespan` con autoregeneración de salidas si faltan, autenticación `X-API-Key` y manejo global de errores `503`/`500`.

---

## 2. Flujo del pipeline ETL

1. **Limpieza de `inmuebles.csv` (5 problemas conocidos):**
   - Eliminación de duplicados por `id_inmueble` conservando el registro más completo.
   - Corrección de coordenadas invertidas (`latitud < 0` y `longitud > 0`).
   - Normalización de `barrio` (Title Case con conectores internos en minúscula).
   - Imputación de nulos en `estado_estructural` y `material_predominante` por moda del barrio (o global).
   - Detección de construcciones de 2026 sin `fecha_ultima_visita`.
2. **Cálculo de riesgo (0–100):**
   - Fórmula: `puntaje = (amenaza * (0.5 * v_fisica + 0.5 * v_social) * exposicion) ** 0.72 * 100`.
   - Niveles: `Crítico` (≥ 75), `Alto` (≥ 50), `Medio` (≥ 25), `Bajo` (< 25) y `Sin dato` para valores no finitos.
3. **Plan de prevención por zona (14 zonas):**
   - Asigna `Reubicar`, `Mitigar`, `Vigilar y controlar ocupación` o `Comunicar` y simula la reducción de predios críticos.
4. **Alertas de lluvia:**
   - Toma el pico horario por estación (`max_lluvia_mm_h`), lo compara contra `umbral_lluvia_mm_h` de cada zona y cuenta hogares con `acepta_notificaciones = True`.

---

## 3. Esquema de salidas (`backend/output/`)

- **`resultados_riesgo.csv`:** `id_inmueble, puntaje, nivel, posicion_priorizacion`
- **`plan_prevencion.csv`:** 14 filas (una por zona) con las columnas de `PLAN_COLUMNS` (`id_zona`, `nombre_zona`, `tipo_amenaza`, `localidad`, `total_inmuebles`, `criticos_antes`, `altos_antes`, `medios_antes`, `bajos_antes`, `personas_criticas`, `poblacion_vulnerable_critica`, `construcciones_2026_sin_visita`, `medida_recomendada`, `justificacion`, `criticos_despues`, `reduccion_criticos`, `personas_salen_critico`, `orden_intervencion`).
- **`territorio.db` (SQLite):**
  - Tablas: `inmuebles`, `hogares`, `plan_prevencion`, `alertas_lluvia`.
  - Índices: `idx_hogares_inmueble`, `idx_hogares_notifica`, `idx_inmuebles_zona`, `idx_inmuebles_puntaje`.
- **`datos_app.json`:** Snapshot JSON estricto con `auditoria_limpieza`, `inmuebles`, `plan_prevencion`, `alertas_lluvia` y `geojson`.

---

## 4. Contrato de la API REST

### `GET /api/territorio?rol=consulta_publica|funcionario`
- **`consulta_publica` (default, y *fail-closed* para roles desconocidos):** omite `inmuebles` (`[]`), `hogares` (`[]`) y listas `*_ids` de `auditoria_limpieza`.
- **`funcionario`:** requiere header `X-API-Key` si `ZONABQUILLA_FUNCIONARIO_API_KEY` está configurada; devuelve `inmuebles` completos.

Ejemplo de respuesta (`consulta_publica`):
```json
{
  "rol": "consulta_publica",
  "aviso_privacidad": "Vista agregada por zona conforme a la Ley 1581 de 2012 (Habeas Data).",
  "auditoria_limpieza": { "filas_iniciales": 915, "filas_finales": 910 },
  "inmuebles": [],
  "hogares": [],
  "plan_prevencion": [ ... ],
  "alertas_lluvia": [ ... ],
  "geojson": { "type": "FeatureCollection", "features": [ ... ] }
}
```

### `GET /api/plan-prevencion`
Retorna `{"plan": [ ... ]}` con la matriz agregada de las 14 zonas.

### `GET /api/alertas-lluvia`
Retorna `{"alertas": [ ... ]}` con las zonas evaluadas frente a su umbral de lluvia.

### `POST /api/simular-notificacion/{id_zona}?incluir_detalle=false`
- Sin `incluir_detalle=true`: retorna conteo agregado (`destinatarios: []`).
- Con `incluir_detalle=true`: exige `ZONABQUILLA_FUNCIONARIO_API_KEY` configurada y header `X-API-Key` válido; retorna lista de hogares con `acepta_notificaciones = True`.

---

## 5. Comandos de ejecución

Todos los comandos se ejecutan desde `backend/`:

```bash
cd backend
source .venv/bin/activate
pip install -r requirements.txt

# Ejecutar pipeline ETL y regenerar output/
python -m app.etl.run_pipeline

# Levantar servidor API (Swagger en http://127.0.0.1:8000/docs)
uvicorn app.api.main:app --reload

# Ejecutar suite de pruebas
python -m unittest discover -s tests -v
```

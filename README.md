# zonabquilla

API de análisis de riesgo territorial, planes de prevención y alertas tempranas para el Reto "ZonaBQuilla".

## Estructura

- `backend/app/domain/`: reglas de negocio (cálculo de riesgo y plan de prevención).
- `backend/app/etl/`: limpieza de datos, alertas de lluvia y orquestación del pipeline.
- `backend/app/repositories/`: persistencia SQLite, snapshot JSON y aislamiento de datos.
- `backend/app/api/`: endpoints FastAPI.
- `backend/data/`: datos de entrada.
- `backend/output/`: entregables generados (`resultados_riesgo.csv`, `plan_prevencion.csv`, `territorio.db`, `datos_app.json`).

## Ejecución

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m app.etl.run_pipeline
uvicorn app.api.main:app --reload
```

## Endpoints

- `GET /api/territorio?rol=consulta_publica|funcionario`
- `GET /api/plan-prevencion`
- `GET /api/alertas-lluvia`
- `POST /api/simular-notificacion/{id_zona}`

El rol `funcionario` puede protegerse definiendo `ZONABQUILLA_FUNCIONARIO_API_KEY`; en ese caso se debe enviar el header `X-API-Key`. El detalle individual de hogares en la simulación de notificaciones solo se entrega con esa clave configurada y válida, conforme a la Ley 1581 de 2012.

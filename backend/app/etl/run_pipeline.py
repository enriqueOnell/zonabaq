"""Orquestador principal del pipeline ETL de ZonaBQuilla.

Lee las fuentes crudas en `backend/data/`, ejecuta limpieza, cálculo de riesgo,
plan de prevención por zona y alertas de lluvia, y persiste los 4 entregables
en `backend/output/`.
"""

import json
from pathlib import Path
import pandas as pd

from app.etl.limpieza import limpiar_inmuebles
from app.domain.riesgo_rules import evaluar_riesgo_inmuebles, generar_plan_prevencion
from app.etl.alertas_lluvia import calcular_alertas_lluvia
from app.repositories.territorio_repo import TerritorioRepository


def ejecutar_pipeline() -> dict:
    backend_dir = Path(__file__).resolve().parents[2]
    data_dir = backend_dir / "data"
    output_dir = backend_dir / "output"

    df_inm_raw = pd.read_csv(data_dir / "inmuebles.csv", encoding="utf-8")
    df_hogares = pd.read_csv(data_dir / "hogares.csv", encoding="utf-8")
    df_estaciones = pd.read_csv(data_dir / "estaciones_lluvia.csv", encoding="utf-8")
    df_lluvia = pd.read_csv(data_dir / "lluvia_horaria_sep2026.csv", encoding="utf-8")

    with open(data_dir / "zonas_amenaza.geojson", "r", encoding="utf-8") as f:
        geojson_data = json.load(f)

    zonas_props = [feat["properties"] for feat in geojson_data["features"]]

    # Paso 1: Limpieza
    df_inm_limpio, auditoria = limpiar_inmuebles(df_inm_raw)

    # Paso 2: Riesgo 0-100 + Explicabilidad
    df_evaluado = evaluar_riesgo_inmuebles(df_inm_limpio, df_hogares, zonas_props)

    # Paso 3: Plan por las 14 zonas
    df_plan = generar_plan_prevencion(df_evaluado)

    # Paso 4: Bonus alerta por lluvia
    alertas_lluvia = calcular_alertas_lluvia(
        df_lluvia, df_estaciones, zonas_props, df_hogares, df_inm_limpio
    )

    # Paso 5: Guardar en SQLite, CSVs y Snapshot JSON
    repo = TerritorioRepository(output_dir=output_dir, data_dir=data_dir)
    repo.guardar_resultados(
        df_inmuebles=df_evaluado,
        df_hogares=df_hogares,
        df_plan=df_plan,
        alertas_lluvia=alertas_lluvia,
        auditoria_limpieza=auditoria,
        geojson_data=geojson_data,
    )

    resumen = {
        "inmuebles_procesados": int(len(df_evaluado)),
        "distribucion_riesgo": {
            str(nivel): int(cantidad)
            for nivel, cantidad in df_evaluado["nivel"].value_counts().items()
        },
        "zonas_plan": int(len(df_plan)),
        "zonas_en_alerta_lluvia": int(sum(1 for alerta in alertas_lluvia if alerta["en_alerta"])),
    }
    print("=== PIPELINE EJECUTADO EXITOSAMENTE ===")
    print(json.dumps(resumen, indent=2, ensure_ascii=False))
    return resumen


if __name__ == "__main__":
    ejecutar_pipeline()
"""Regresiones de la auditoría de ZonaBQuilla.

Estas pruebas no levantan FastAPI: validan las capas ETL, dominio y repositorio.
Los endpoints se verifican aparte con `tests/check_endpoints.py`.
"""

from __future__ import annotations

import json
import math
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from app.domain.riesgo_rules import (
    _formula_riesgo,
    clasificar_nivel,
    evaluar_riesgo_inmuebles,
    generar_plan_prevencion,
)
from app.etl.alertas_lluvia import calcular_alertas_lluvia
from app.etl.limpieza import limpiar_inmuebles
from app.repositories.territorio_repo import TerritorioRepository


DATA_DIR = Path(__file__).resolve().parents[1] / "data"


class LimpiezaTests(unittest.TestCase):
    def test_barrio_nulo_no_se_convierte_en_nan(self) -> None:
        df = pd.DataFrame(
            {
                "id_inmueble": ["INM-X"],
                "barrio": [None],
                "latitud": [10.9],
                "longitud": [-74.8],
                "material_predominante": ["Madera"],
                "estado_estructural": ["Bueno"],
                "anio_construccion_aprox": [2026],
                "fecha_ultima_visita": [None],
            }
        )
        limpio, _ = limpiar_inmuebles(df)
        self.assertNotIn(limpio.loc[0, "barrio"], {"Nan", "None", "nan"})
        self.assertEqual(limpio.loc[0, "barrio"], "Sin dato")

    def test_datos_reales_quedan_sin_nulos_criticos(self) -> None:
        limpio, reporte = limpiar_inmuebles(pd.read_csv(DATA_DIR / "inmuebles.csv"))
        self.assertEqual(len(limpio), 910)
        self.assertEqual(reporte["duplicados_eliminados"], 5)
        self.assertEqual(reporte["coordenadas_invertidas_corregidas"], 3)
        self.assertFalse(limpio[["estado_estructural", "material_predominante"]].isna().any().any())
        self.assertFalse(limpio["barrio"].astype(str).str.lower().isin({"nan", "none"}).any())


class RiesgoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        inmuebles = pd.read_csv(DATA_DIR / "inmuebles.csv")
        hogares = pd.read_csv(DATA_DIR / "hogares.csv")
        zonas = [
            feature["properties"]
            for feature in json.loads((DATA_DIR / "zonas_amenaza.geojson").read_text("utf-8"))["features"]
        ]
        cls.limpio, _ = limpiar_inmuebles(inmuebles)
        cls.evaluado = evaluar_riesgo_inmuebles(cls.limpio, hogares, zonas)

    def test_top_razones_alineado_con_la_fila(self) -> None:
        fila = self.evaluado[self.evaluado["id_inmueble"] == "INM-00786"].iloc[0]
        # Esta fila tiene estado Malo, ocupación Informal, sin muro y amenaza alta.
        # "Tenencia: Arriendo" (0.5) no puede desplazar a esos factores (>= 0.95).
        self.assertNotIn("Tenencia: Arriendo", fila["top_razones"])
        self.assertTrue(
            any(
                texto.startswith(("Zona en amenaza alta", "Estado estructural malo", "Ocupación informal"))
                for texto in fila["top_razones"]
            )
        )

    def test_no_hay_textos_nan_en_razones(self) -> None:
        textos = [texto for razones in self.evaluado["top_razones"] for texto in razones]
        self.assertFalse(any("nan" in texto.lower() for texto in textos))

    def test_puntajes_finitos_y_en_rango(self) -> None:
        puntajes = self.evaluado["puntaje"].astype(float)
        self.assertTrue(all(math.isfinite(valor) for valor in puntajes))
        self.assertGreaterEqual(float(puntajes.min()), 0.0)
        self.assertLessEqual(float(puntajes.max()), 100.0)

    def test_plan_tiene_las_14_zonas_y_cuadra(self) -> None:
        plan = generar_plan_prevencion(self.evaluado)
        self.assertEqual(len(plan), 14)
        self.assertTrue((plan["total_inmuebles"] == plan[["criticos_antes", "altos_antes", "medios_antes", "bajos_antes"]].sum(axis=1)).all())

    def test_valores_no_finitos_no_se_clasifican_como_bajo(self) -> None:
        self.assertEqual(clasificar_nivel(float("nan")), "Sin dato")
        self.assertEqual(clasificar_nivel(float("inf")), "Sin dato")
        puntajes = _formula_riesgo(
            [float("nan"), 1.0, -1.0],
            [float("inf"), 1.0, 0.0],
            [1.0, float("nan"), 0.0],
            [1.0, 1.0, 1.0],
        )
        self.assertTrue(all(math.isfinite(valor) for valor in puntajes))
        self.assertTrue(all(0.0 <= valor <= 100.0 for valor in puntajes))

    def test_plan_vacio_mantiene_columnas(self) -> None:
        plan = generar_plan_prevencion(pd.DataFrame())
        self.assertEqual(list(plan.columns), [
            "id_zona", "nombre_zona", "tipo_amenaza", "localidad", "total_inmuebles",
            "criticos_antes", "altos_antes", "medios_antes", "bajos_antes",
            "personas_criticas", "poblacion_vulnerable_critica",
            "construcciones_2026_sin_visita", "medida_recomendada", "justificacion",
            "criticos_despues", "reduccion_criticos", "personas_salen_critico",
            "orden_intervencion",
        ])


class AlertasTests(unittest.TestCase):
    def test_alertas_reales_no_tienen_nan_y_cruzan_umbral(self) -> None:
        lluvia = pd.read_csv(DATA_DIR / "lluvia_horaria_sep2026.csv")
        estaciones = pd.read_csv(DATA_DIR / "estaciones_lluvia.csv")
        hogares = pd.read_csv(DATA_DIR / "hogares.csv")
        inmuebles, _ = limpiar_inmuebles(pd.read_csv(DATA_DIR / "inmuebles.csv"))
        zonas = [
            feature["properties"]
            for feature in json.loads((DATA_DIR / "zonas_amenaza.geojson").read_text("utf-8"))["features"]
        ]
        alertas = calcular_alertas_lluvia(lluvia, estaciones, zonas, hogares, inmuebles)
        self.assertEqual(len(alertas), 12)
        self.assertEqual(sum(1 for alerta in alertas if alerta["en_alerta"]), 10)
        for alerta in alertas:
            self.assertTrue(math.isfinite(alerta["max_lluvia_registrada_mm_h"]))
            self.assertTrue(math.isfinite(alerta["exceso_mm_h"]))
            self.assertIsNotNone(alerta["fecha_hora_pico"])
            self.assertNotEqual(alerta["fecha_hora_pico"], "NaT")

    def test_varias_estaciones_para_una_zona_elige_la_de_mayor_lluvia(self) -> None:
        zonas = [{"elemento": "zona", "id_zona": "Z-1", "nombre_zona": "Zona 1", "tipo_amenaza": "inundacion", "umbral_lluvia_mm_h": 10}]
        estaciones = pd.DataFrame(
            {
                "id_estacion": ["E-1", "E-2"],
                "nombre": ["Estación 1", "Estación 2"],
                "zonas_cubiertas": ["Z-1", "Z-1"],
            }
        )
        lluvia = pd.DataFrame(
            {
                "id_estacion": ["E-1", "E-1", "E-2", "E-2"],
                "fecha_hora": ["2026-09-01 01:00", "2026-09-01 02:00", "2026-09-01 01:00", "2026-09-01 02:00"],
                "lluvia_mm": [5.0, 8.0, 11.0, 20.0],
            }
        )
        hogares = pd.DataFrame({"id_hogar": ["H-1"], "id_inmueble": ["INM-1"], "acepta_notificaciones": ["sí"]})
        inmuebles = pd.DataFrame({"id_inmueble": ["INM-1"], "id_zona": ["Z-1"]})
        alertas = calcular_alertas_lluvia(lluvia, estaciones, zonas, hogares, inmuebles)
        self.assertEqual(len(alertas), 1)
        self.assertEqual(alertas[0]["id_estacion"], "E-2")
        self.assertEqual(alertas[0]["max_lluvia_registrada_mm_h"], 20.0)
        self.assertTrue(alertas[0]["en_alerta"])
        self.assertEqual(alertas[0]["hogares_notificables"], 1)

    def test_estacion_sin_lluvia_no_genera_alerta_con_nan(self) -> None:
        zonas = [{"elemento": "zona", "id_zona": "Z-1", "nombre_zona": "Zona 1", "tipo_amenaza": "inundacion", "umbral_lluvia_mm_h": 10}]
        estaciones = pd.DataFrame({"id_estacion": ["E-1"], "nombre": ["Estación 1"], "zonas_cubiertas": ["Z-1"]})
        lluvia = pd.DataFrame({"id_estacion": ["E-2"], "fecha_hora": ["2026-09-01 01:00"], "lluvia_mm": [99.0]})
        hogares = pd.DataFrame({"id_hogar": ["H-1"], "id_inmueble": ["INM-1"], "acepta_notificaciones": [True]})
        inmuebles = pd.DataFrame({"id_inmueble": ["INM-1"], "id_zona": ["Z-1"]})
        self.assertEqual(calcular_alertas_lluvia(lluvia, estaciones, zonas, hogares, inmuebles), [])


class RepositorioTests(unittest.TestCase):
    def test_snapshot_rechaza_nan_y_tipos_numpy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = TerritorioRepository(Path(tmp), DATA_DIR)
            inmuebles = pd.DataFrame(
                {
                    "id_inmueble": ["INM-X"],
                    "puntaje": [1.0],
                    "nivel": ["Bajo"],
                    "posicion_priorizacion": [1],
                    "top_razones": [["razón"]],
                    "valor_nulo": [float("nan")],
                    "numpy_int": [pd.Series([1], dtype="int64").iloc[0]],
                }
            )
            repo.guardar_resultados(
                df_inmuebles=inmuebles,
                df_hogares=pd.DataFrame({"id_hogar": ["H-1"], "id_inmueble": ["INM-X"]}),
                df_plan=pd.DataFrame({"id_zona": ["Z-1"], "valor_nulo": [float("nan")]}),
                alertas_lluvia=[{"id_zona": "Z-1", "max_lluvia_registrada_mm_h": float("nan")}],
                auditoria_limpieza={"filas_iniciales": 1},
                geojson_data={"type": "FeatureCollection", "features": []},
            )
            texto = (Path(tmp) / "datos_app.json").read_text("utf-8")
            self.assertNotIn("NaN", texto)
            self.assertNotIn("Infinity", texto)
            json.loads(texto, parse_constant=lambda valor: (_ for _ in ()).throw(ValueError(valor)))

    def test_consulta_publica_no_expone_ids_individuales(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            snapshot = {
                "auditoria_limpieza": {
                    "filas_iniciales": 10,
                    "duplicados_eliminados": 1,
                    "duplicados_ids": ["INM-1"],
                },
                "inmuebles": [{"id_inmueble": "INM-1", "barrio": "Centro"}],
                "plan_prevencion": [],
                "alertas_lluvia": [],
                "geojson": {"type": "FeatureCollection", "features": []},
            }
            (Path(tmp) / "datos_app.json").write_text(json.dumps(snapshot), encoding="utf-8")
            repo = TerritorioRepository(Path(tmp), DATA_DIR)
            datos = repo.obtener_datos_por_rol("consulta_publica")
            self.assertEqual(datos["inmuebles"], [])
            self.assertEqual(datos.get("hogares", []), [])
            self.assertNotIn("duplicados_ids", datos["auditoria_limpieza"])
            self.assertNotIn("INM-1", json.dumps(datos, ensure_ascii=False))
            self.assertEqual(repo.obtener_datos_por_rol("rol-inventado")["inmuebles"], [])


if __name__ == "__main__":
    unittest.main()

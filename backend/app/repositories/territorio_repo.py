"""Repositorio territorial para persistencia y control de privacidad (Ley 1581).

Gestiona la escritura atómica de los entregables (`resultados_riesgo.csv`,
`plan_prevencion.csv`, `territorio.db`, `datos_app.json`) y aplica el
aislamiento de datos personales según el rol (`consulta_publica` vs `funcionario`).
"""

import json
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd

from app.repositories.serialization import dumps_strict, records_from_dataframe, to_jsonable


ALERTAS_COLUMNS = [
    "id_zona",
    "nombre_zona",
    "tipo_amenaza",
    "id_estacion",
    "nombre_estacion",
    "umbral_lluvia_mm_h",
    "max_lluvia_registrada_mm_h",
    "fecha_hora_pico",
    "en_alerta",
    "exceso_mm_h",
    "hogares_notificables",
]

COLS_RIESGO = ["id_inmueble", "puntaje", "nivel", "posicion_priorizacion"]


def _auditoria_publica(auditoria: dict[str, Any] | None) -> dict[str, Any]:
    """Elimina listas de IDs individuales del reporte de auditoría público."""
    if not isinstance(auditoria, dict):
        return {}
    resultado: dict[str, Any] = {}
    for clave, valor in auditoria.items():
        if clave.endswith("_ids") or isinstance(valor, (list, tuple, set)):
            continue
        resultado[clave] = to_jsonable(valor)
    return resultado


class TerritorioRepository:
    """Repositorio de lectura/escritura sobre SQLite, CSVs y snapshot JSON."""

    def __init__(self, output_dir: Path, data_dir: Path):
        self.output_dir = output_dir
        self.data_dir = data_dir
        self.db_path = output_dir / "territorio.db"
        self.snapshot_path = output_dir / "datos_app.json"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _guardar_sqlite(self, df_inmuebles: pd.DataFrame, df_hogares: pd.DataFrame, df_plan: pd.DataFrame, alertas_lluvia: list[dict]) -> None:
        df_inm_sql = df_inmuebles.copy()
        df_inm_sql["top_razones"] = df_inm_sql["top_razones"].apply(
            lambda valor: dumps_strict(valor)
        )

        alertas_df = pd.DataFrame(alertas_lluvia)
        if alertas_df.empty:
            alertas_df = pd.DataFrame(columns=ALERTAS_COLUMNS)

        # Se escribe en una base temporal y se reemplaza al final para no dejar
        # una base parcialmente actualizada si falla una tabla.
        tmp_db = self.db_path.with_name(f".{self.db_path.name}.tmp")
        if tmp_db.exists():
            tmp_db.unlink()

        conexion: sqlite3.Connection | None = None
        try:
            conexion = sqlite3.connect(tmp_db)
            df_inm_sql.to_sql("inmuebles", conexion, if_exists="replace", index=False)
            df_hogares.to_sql("hogares", conexion, if_exists="replace", index=False)
            df_plan.to_sql("plan_prevencion", conexion, if_exists="replace", index=False)
            alertas_df.to_sql("alertas_lluvia", conexion, if_exists="replace", index=False)

            conexion.execute("CREATE INDEX IF NOT EXISTS idx_hogares_inmueble ON hogares(id_inmueble)")
            if "acepta_notificaciones" in df_hogares.columns:
                conexion.execute(
                    "CREATE INDEX IF NOT EXISTS idx_hogares_notifica ON hogares(acepta_notificaciones)"
                )
            if "id_zona" in df_inmuebles.columns:
                conexion.execute("CREATE INDEX IF NOT EXISTS idx_inmuebles_zona ON inmuebles(id_zona)")
            if "puntaje" in df_inmuebles.columns:
                conexion.execute(
                    "CREATE INDEX IF NOT EXISTS idx_inmuebles_puntaje ON inmuebles(puntaje DESC)"
                )
            conexion.commit()
        except Exception:
            if tmp_db.exists():
                tmp_db.unlink()
            raise
        finally:
            if conexion is not None:
                conexion.close()

        tmp_db.replace(self.db_path)

    def guardar_resultados(
        self,
        df_inmuebles: pd.DataFrame,
        df_hogares: pd.DataFrame,
        df_plan: pd.DataFrame,
        alertas_lluvia: list[dict],
        auditoria_limpieza: dict,
        geojson_data: dict,
    ) -> None:
        # Entregable 2 obligatorio: resultados_riesgo.csv
        df_inmuebles[COLS_RIESGO].to_csv(
            self.output_dir / "resultados_riesgo.csv",
            index=False,
            encoding="utf-8",
            na_rep="",
        )

        # Entregable 3 obligatorio: plan_prevencion.csv
        df_plan.to_csv(
            self.output_dir / "plan_prevencion.csv",
            index=False,
            encoding="utf-8",
            na_rep="",
        )

        # Persistencia relacional en SQLite (territorio.db)
        self._guardar_sqlite(df_inmuebles, df_hogares, df_plan, alertas_lluvia)

        # Snapshot JSON de respaldo: serialización estricta RFC 8259.
        snapshot = to_jsonable(
            {
                "auditoria_limpieza": auditoria_limpieza,
                "inmuebles": records_from_dataframe(df_inmuebles),
                "plan_prevencion": records_from_dataframe(df_plan),
                "alertas_lluvia": alertas_lluvia,
                "geojson": geojson_data,
            }
        )

        tmp_snapshot = self.snapshot_path.with_name(f".{self.snapshot_path.name}.tmp")
        try:
            with open(tmp_snapshot, "w", encoding="utf-8") as archivo:
                json.dump(snapshot, archivo, ensure_ascii=False, indent=2, allow_nan=False)
            tmp_snapshot.replace(self.snapshot_path)
        finally:
            if tmp_snapshot.exists():
                tmp_snapshot.unlink()

    def obtener_datos_por_rol(self, rol: str) -> dict:
        """Aplica aislamiento de privacidad Ley 1581 antes de entregar datos."""
        with open(self.snapshot_path, "r", encoding="utf-8") as archivo:
            data = json.load(archivo)

        rol_normalizado = (rol or "").strip().lower()
        auditoria_publica = _auditoria_publica(data.get("auditoria_limpieza"))

        # Fail-closed: cualquier rol no reconocido recibe la vista agregada.
        if rol_normalizado != "funcionario":
            return {
                "rol": "consulta_publica",
                "aviso_privacidad": "Vista agregada por zona conforme a la Ley 1581 de 2012 (Habeas Data).",
                "auditoria_limpieza": auditoria_publica,
                "inmuebles": [],
                "hogares": [],
                "plan_prevencion": to_jsonable(data.get("plan_prevencion", [])),
                "alertas_lluvia": to_jsonable(data.get("alertas_lluvia", [])),
                "geojson": to_jsonable(data.get("geojson", {})),
            }

        return {
            "rol": "funcionario",
            "aviso_privacidad": "Acceso autorizado con trazabilidad para gestión preventiva del riesgo.",
            "auditoria_limpieza": to_jsonable(data.get("auditoria_limpieza", {})),
            "inmuebles": to_jsonable(data.get("inmuebles", [])),
            "hogares": [],
            "plan_prevencion": to_jsonable(data.get("plan_prevencion", [])),
            "alertas_lluvia": to_jsonable(data.get("alertas_lluvia", [])),
            "geojson": to_jsonable(data.get("geojson", {})),
        }

    def obtener_hogares_notificables_zona(self, id_zona: str) -> list[dict]:
        """Consulta en SQLite los hogares de una zona con `acepta_notificaciones = 1`."""
        zona = str(id_zona).strip().upper()
        conexion = sqlite3.connect(self.db_path)
        try:
            query = """
                SELECT h.id_hogar, h.id_inmueble, i.barrio, h.canal_contacto_preferido,
                       h.telefono_enmascarado, h.num_personas
                FROM hogares h
                JOIN inmuebles i ON h.id_inmueble = i.id_inmueble
                WHERE i.id_zona = ? AND h.acepta_notificaciones = 1
                ORDER BY i.puntaje DESC
                LIMIT 5000
            """
            df = pd.read_sql_query(query, conexion, params=(zona,))
        finally:
            conexion.close()
        return records_from_dataframe(df)

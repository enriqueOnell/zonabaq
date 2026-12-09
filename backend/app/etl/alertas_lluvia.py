"""Módulo de evaluación de alertas tempranas por precipitación horaria.

Cruza las lecturas de `lluvia_horaria_sep2026.csv` con la cobertura de
`estaciones_lluvia.csv`, los umbrales de `zonas_amenaza.geojson` y la
autorización de notificaciones de `hogares.csv` (Ley 1581 de 2012).
"""

import math
from typing import Any

import numpy as np
import pandas as pd


_REQUERIDAS_LLUVIA = {"id_estacion", "fecha_hora", "lluvia_mm"}
_REQUERIDAS_ESTACIONES = {"id_estacion", "nombre", "zonas_cubiertas"}


def _safe_text(value: Any, default: str = "Sin dato") -> str:
    if value is None or value is pd.NA or value is pd.NaT:
        return default
    try:
        if pd.isna(value):
            return default
    except (TypeError, ValueError):
        pass
    texto = str(value).strip()
    if not texto or texto.lower() in {"nan", "none", "null", "nat", "<na>"}:
        return default
    return texto


def _optional_float(value: Any) -> float | None:
    try:
        if value is None or pd.isna(value):
            return None
        numero = float(value)
        return numero if math.isfinite(numero) else None
    except (TypeError, ValueError):
        return None


def _bool_value(value: Any) -> bool:
    if value is None or value is pd.NA or value is pd.NaT:
        return False
    try:
        if pd.isna(value):
            return False
    except (TypeError, ValueError):
        pass
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value) == 1
    return str(value).strip().lower() in {"true", "1", "si", "sí", "yes", "y", "t"}


def _validar_columnas(df: pd.DataFrame, requeridas: set[str], nombre: str) -> None:
    faltantes = sorted(requeridas - set(df.columns))
    if faltantes:
        raise ValueError(f"Faltan columnas requeridas en {nombre}: {faltantes}")


def _zonas_de_estacion(value: Any) -> list[str]:
    texto = _safe_text(value, "")
    if not texto:
        return []
    return [zona.strip() for zona in texto.split(",") if zona.strip()]


def calcular_alertas_lluvia(
    df_lluvia: pd.DataFrame,
    df_estaciones: pd.DataFrame,
    zonas_props: list[dict],
    df_hogares: pd.DataFrame,
    df_inmuebles: pd.DataFrame,
) -> list[dict]:
    """Detecta zonas que superaron su umbral horario y cuenta hogares notificables."""
    _validar_columnas(df_lluvia, _REQUERIDAS_LLUVIA, "lluvia_horaria")
    _validar_columnas(df_estaciones, _REQUERIDAS_ESTACIONES, "estaciones_lluvia")

    # Pico real por estación, descartando registros no numéricos.
    lluvia = df_lluvia.copy()
    lluvia["lluvia_mm"] = pd.to_numeric(lluvia["lluvia_mm"], errors="coerce")
    lluvia["id_estacion"] = lluvia["id_estacion"].astype("string").str.strip()
    lluvia = lluvia.dropna(subset=["id_estacion", "lluvia_mm"]).reset_index(drop=True)

    if lluvia.empty:
        return []

    indices_pico = lluvia.groupby("id_estacion")["lluvia_mm"].idxmax()
    max_por_estacion = (
        lluvia.loc[indices_pico, ["id_estacion", "lluvia_mm", "fecha_hora"]]
        .rename(columns={"lluvia_mm": "max_lluvia_mm_h", "fecha_hora": "fecha_hora_pico"})
        .reset_index(drop=True)
    )

    estaciones = df_estaciones.copy()
    estaciones["id_estacion"] = estaciones["id_estacion"].astype("string").str.strip()
    estaciones["nombre"] = estaciones["nombre"].map(lambda valor: _safe_text(valor, "Sin dato"))
    estaciones = estaciones.drop_duplicates(subset=["id_estacion"], keep="first")
    est_info = estaciones.merge(max_por_estacion, on="id_estacion", how="left")

    # Una zona puede estar cubierta por varias estaciones; se conservan todas.
    mapa_zona_estaciones: dict[str, list[dict[str, Any]]] = {}
    for fila in est_info.to_dict(orient="records"):
        for id_zona in _zonas_de_estacion(fila.get("zonas_cubiertas")):
            mapa_zona_estaciones.setdefault(id_zona, []).append(fila)

    # Hogares que aceptan notificaciones por zona (Ley 1581).
    hogares = df_hogares.copy()
    inmuebles = df_inmuebles[["id_inmueble", "id_zona"]].drop_duplicates(
        subset=["id_inmueble"], keep="first"
    )
    hog_zona = hogares.merge(inmuebles, on="id_inmueble", how="inner")
    if hog_zona.empty:
        notif_por_zona: dict[str, int] = {}
    else:
        acepta = hog_zona["acepta_notificaciones"].map(_bool_value)
        notif_por_zona = (
            hog_zona.loc[acepta, "id_zona"]
            .astype(str)
            .value_counts()
            .astype(int)
            .to_dict()
        )

    zonas = [
        zona
        for zona in zonas_props
        if isinstance(zona, dict) and zona.get("elemento") == "zona"
    ]
    if not zonas:
        return []

    zonas_df = pd.DataFrame(zonas)
    if "id_zona" not in zonas_df.columns:
        return []
    zonas_unicas = zonas_df.drop_duplicates(subset=["id_zona"], keep="first")

    alertas: list[dict] = []
    for _, zona in zonas_unicas.iterrows():
        id_zona = _safe_text(zona.get("id_zona"), "")
        if not id_zona:
            continue

        umbral = _optional_float(zona.get("umbral_lluvia_mm_h"))
        if umbral is None:
            continue

        candidatas = mapa_zona_estaciones.get(id_zona, [])
        validas = [
            estacion
            for estacion in candidatas
            if _optional_float(estacion.get("max_lluvia_mm_h")) is not None
        ]
        if not validas:
            continue

        estacion = max(
            validas,
            key=lambda item: _optional_float(item.get("max_lluvia_mm_h")) or 0.0,
        )
        lluvia_pico = _optional_float(estacion.get("max_lluvia_mm_h"))
        if lluvia_pico is None:
            continue

        en_alerta = lluvia_pico >= umbral
        fecha_hora = _safe_text(estacion.get("fecha_hora_pico"), "")

        alertas.append(
            {
                "id_zona": id_zona,
                "nombre_zona": _safe_text(zona.get("nombre_zona")),
                "tipo_amenaza": _safe_text(zona.get("tipo_amenaza")),
                "id_estacion": _safe_text(estacion.get("id_estacion")),
                "nombre_estacion": _safe_text(estacion.get("nombre")),
                "umbral_lluvia_mm_h": float(umbral),
                "max_lluvia_registrada_mm_h": float(lluvia_pico),
                "fecha_hora_pico": fecha_hora or None,
                "en_alerta": bool(en_alerta),
                "exceso_mm_h": round(max(0.0, lluvia_pico - umbral), 1),
                "hogares_notificables": int(notif_por_zona.get(id_zona, 0)),
            }
        )

    return sorted(alertas, key=lambda alerta: (not alerta["en_alerta"], -alerta["exceso_mm_h"]))

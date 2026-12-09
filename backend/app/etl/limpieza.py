"""Módulo de limpieza y auditoría de datos crudos de inmuebles (ZonaBQuilla).

Corrige los 5 problemas conocidos de calidad en `inmuebles.csv`:
1. Registros duplicados por `id_inmueble` (conserva el más completo).
2. Coordenadas invertidas (`latitud < 0` y `longitud > 0`) y validación WGS84.
3. Nombres de barrios en mayúsculas o con espaciado irregular.
4. Valores nulos en `estado_estructural` y `material_predominante` (imputación por moda).
5. Construcciones del año 2026 sin `fecha_ultima_visita`.
"""

import re
from typing import Any

import numpy as np
import pandas as pd


_COLUMNAS_REQUERIDAS = {
    "id_inmueble",
    "barrio",
    "latitud",
    "longitud",
    "estado_estructural",
    "material_predominante",
    "anio_construccion_aprox",
    "fecha_ultima_visita",
}

_TEXTO_FALTANTE = {"", "nan", "none", "null", "<na>", "nat", "sin dato"}


def _es_faltante(valor: Any) -> bool:
    if valor is None or valor is pd.NA or valor is pd.NaT:
        return True
    try:
        if pd.isna(valor):
            return True
    except (TypeError, ValueError):
        pass
    return str(valor).strip().lower() in _TEXTO_FALTANTE


def _normalizar_barrio(valor: Any) -> str:
    if _es_faltante(valor):
        return "Sin dato"
    texto = re.sub(r"\s+", " ", str(valor).strip()).title()
    # Minúsculas solo para conectores internos; no toca la primera palabra.
    texto = re.sub(r"(?<=\s)(Del|De|La|Las|Los)(?=\s|$)", lambda m: m.group(1).lower(), texto)
    return texto or "Sin dato"


def _normalizar_categoria(valor: Any, default: str) -> str:
    if _es_faltante(valor):
        return default
    texto = str(valor).strip()
    return texto if texto else default


def _safe_mode(serie: pd.Series, default: str) -> str:
    limpia = serie.dropna()
    if limpia.empty:
        return default
    moda = limpia.mode()
    return str(moda.iloc[0]) if not moda.empty else default


def _validar_columnas(df: pd.DataFrame) -> None:
    faltantes = sorted(_COLUMNAS_REQUERIDAS - set(df.columns))
    if faltantes:
        raise ValueError(f"Faltan columnas requeridas en inmuebles: {faltantes}")


def limpiar_inmuebles(df_raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Depura inmuebles y devuelve un reporte auditable de hallazgos."""
    _validar_columnas(df_raw)

    df = df_raw.copy()
    reporte: dict[str, Any] = {"filas_iniciales": int(len(df))}

    # ------------------------------------------------------------------
    # Normalización defensiva de identificadores y coordenadas
    # ------------------------------------------------------------------
    df["id_inmueble"] = df["id_inmueble"].astype("string").str.strip()
    if df["id_inmueble"].isna().any() or (df["id_inmueble"] == "").any():
        raise ValueError("Hay inmuebles sin id_inmueble; no se puede continuar.")

    for columna in ("latitud", "longitud", "anio_construccion_aprox"):
        df[columna] = pd.to_numeric(df[columna], errors="coerce")

    reporte["coordenadas_nulas"] = int(df[["latitud", "longitud"]].isna().any(axis=1).sum())

    # ------------------------------------------------------------------
    # 1. Duplicados: conservar el registro con mayor cantidad de campos llenos
    # ------------------------------------------------------------------
    df["_completitud"] = df.notna().sum(axis=1)
    df = df.sort_values(
        by=["_completitud", "id_inmueble"],
        ascending=[False, True],
        kind="mergesort",
    )

    ids_duplicados = (
        df.loc[df.duplicated(subset=["id_inmueble"], keep=False), "id_inmueble"]
        .drop_duplicates()
        .astype(str)
        .tolist()
    )
    conflictos = 0
    for id_inmueble in ids_duplicados:
        filas = df.loc[df["id_inmueble"] == id_inmueble].drop(columns=["_completitud"])
        if len(filas.drop_duplicates()) > 1:
            conflictos += 1

    duplicados_eliminados = df.loc[
        df.duplicated(subset=["id_inmueble"], keep="first"), "id_inmueble"
    ].astype(str).tolist()

    reporte["duplicados_eliminados"] = len(duplicados_eliminados)
    reporte["duplicados_ids"] = sorted(duplicados_eliminados)
    reporte["duplicados_con_conflicto"] = conflictos

    df = (
        df.drop_duplicates(subset=["id_inmueble"], keep="first")
        .drop(columns=["_completitud"])
        .sort_values(by="id_inmueble", kind="mergesort")
        .reset_index(drop=True)
    )

    # ------------------------------------------------------------------
    # 2. Coordenadas invertidas y rangos WGS84
    # ------------------------------------------------------------------
    mask_invertidas = (
        df["latitud"].notna()
        & df["longitud"].notna()
        & (df["latitud"] < 0)
        & (df["longitud"] > 0)
    )
    ids_invertidas = df.loc[mask_invertidas, "id_inmueble"].astype(str).tolist()

    reporte["coordenadas_invertidas_corregidas"] = int(mask_invertidas.sum())
    reporte["coordenadas_invertidas_ids"] = ids_invertidas

    if mask_invertidas.any():
        df.loc[mask_invertidas, ["latitud", "longitud"]] = df.loc[
            mask_invertidas, ["longitud", "latitud"]
        ].to_numpy()

    mask_invalidas = (
        (df["latitud"].notna() & ~df["latitud"].between(-90.0, 90.0))
        | (df["longitud"].notna() & ~df["longitud"].between(-180.0, 180.0))
    )
    reporte["coordenadas_invalidas"] = int(mask_invalidas.sum())
    reporte["coordenadas_invalidas_ids"] = (
        df.loc[mask_invalidas, "id_inmueble"].astype(str).tolist()
    )

    # ------------------------------------------------------------------
    # 3. Barrios: minúsculas/mayúsculas, espacios y conectores
    # ------------------------------------------------------------------
    barrios_originales = df["barrio"].astype("string")
    mask_mayusculas = (
        barrios_originales.notna()
        & barrios_originales.str.strip().str.upper().eq(barrios_originales.str.strip())
        & barrios_originales.str.contains(r"[A-ZÁÉÍÓÚÜÑ]", regex=True, na=False)
        & ~barrios_originales.map(_es_faltante)
    )
    ids_mayusculas = df.loc[mask_mayusculas, "id_inmueble"].astype(str).tolist()

    reporte["barrios_normalizados"] = int(mask_mayusculas.sum())
    reporte["barrios_normalizados_ids"] = ids_mayusculas

    df["barrio"] = df["barrio"].map(_normalizar_barrio)

    # ------------------------------------------------------------------
    # 4. Vacíos: imputar por moda del barrio y, si no existe, moda global
    # ------------------------------------------------------------------
    vacios_estado = int(df["estado_estructural"].isna().sum())
    vacios_material = int(df["material_predominante"].isna().sum())

    reporte["vacios_imputados_total"] = vacios_estado + vacios_material
    reporte["vacios_estado_estructural"] = vacios_estado
    reporte["vacios_material_predominante"] = vacios_material

    defaults = {
        "estado_estructural": "Sin dato",
        "material_predominante": "Sin dato",
    }
    for columna, default in defaults.items():
        df[columna] = df[columna].map(lambda valor: _normalizar_categoria(valor, default))
        moda_global = _safe_mode(df[columna], default)
        moda_por_barrio = df.groupby("barrio", dropna=False)[columna].agg(
            lambda serie: _safe_mode(serie, moda_global)
        )
        df[columna] = (
            df[columna]
            .replace({"Sin dato": pd.NA})
            .fillna(df["barrio"].map(moda_por_barrio))
            .fillna(moda_global)
            .astype("string")
        )

    # ------------------------------------------------------------------
    # 5. Construcciones 2026 sin visita técnica
    # ------------------------------------------------------------------
    df["es_construccion_2026"] = df["anio_construccion_aprox"].eq(2026)
    fechas_vacias = df["fecha_ultima_visita"].map(_es_faltante)
    df["alerta_2026_sin_visita"] = df["es_construccion_2026"] & fechas_vacias

    reporte["construcciones_2026_total"] = int(df["es_construccion_2026"].sum())
    reporte["alerta_2026_sin_visita_total"] = int(df["alerta_2026_sin_visita"].sum())
    reporte["filas_finales"] = int(len(df))

    return df, reporte


if __name__ == "__main__":
    import json
    from pathlib import Path

    data_path = Path(__file__).resolve().parents[2] / "data" / "inmuebles.csv"
    df_inmuebles = pd.read_csv(data_path, encoding="utf-8")
    df_limpio, auditoria = limpiar_inmuebles(df_inmuebles)

    print("=== AUDITORÍA DE LIMPIEZA ===")
    print(json.dumps(auditoria, indent=2, ensure_ascii=False, default=str))

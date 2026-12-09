"""Reglas de negocio puras para evaluación de riesgo territorial y plan de prevención.

Calcula el puntaje de riesgo (0–100) mediante la fórmula:
    puntaje = (amenaza * (0.5 * v_fisica + 0.5 * v_social) * exposicion) ** 0.72 * 100

Clasificación de niveles:
    - Crítico: >= 75
    - Alto: >= 50
    - Medio: >= 25
    - Bajo: < 25
    - Sin dato: valores no finitos (NaN / Inf)

Asigna además una de las 4 medidas zonales (`Reubicar`, `Mitigar`,
`Vigilar y controlar ocupación`, `Comunicar`) y estima la reducción de predios críticos.
"""

import math
from typing import Any

import numpy as np
import pandas as pd


MAPA_NIVEL_AMENAZA = {"alta": 1.0, "media": 0.62, "baja": 0.25}
MAPA_MATERIAL = {
    "Materiales recuperados": 1.0,
    "Bahareque": 0.85,
    "Madera": 0.78,
    "Mixto": 0.52,
    "Bloque/concreto": 0.25,
}
MAPA_ESTADO = {"Malo": 1.0, "Regular": 0.6, "Bueno": 0.2}
MAPA_SISBEN = {"A": 1.0, "B": 0.75, "C": 0.45, "D": 0.2, "Sin encuesta": 0.65}
MAPA_TENENCIA = {
    "Posesión sin título": 1.0,
    "Familiar/cedida": 0.65,
    "Arriendo": 0.5,
    "Propia": 0.2,
}
MAPA_OCUPACION = {"Informal": 1.0, "Formal": 0.25}

_COLUMNAS_INMUEBLES = {
    "id_inmueble",
    "id_zona",
    "tipo_amenaza",
    "nivel_amenaza",
    "distancia_cauce_m",
    "distancia_vegetacion_m",
    "pendiente_terreno_pct",
    "material_predominante",
    "estado_estructural",
    "tipo_ocupacion",
    "tiene_alcantarillado",
    "tiene_muro_contencion",
    "eventos_previos",
    "num_personas",
    "menores_5",
    "adultos_mayores",
    "personas_discapacidad",
}
_COLUMNAS_HOGARES = {"id_inmueble", "grupo_sisben", "tenencia", "acepta_notificaciones"}

PLAN_COLUMNS = [
    "id_zona",
    "nombre_zona",
    "tipo_amenaza",
    "localidad",
    "total_inmuebles",
    "criticos_antes",
    "altos_antes",
    "medios_antes",
    "bajos_antes",
    "personas_criticas",
    "poblacion_vulnerable_critica",
    "construcciones_2026_sin_visita",
    "medida_recomendada",
    "justificacion",
    "criticos_despues",
    "reduccion_criticos",
    "personas_salen_critico",
    "orden_intervencion",
]


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or pd.isna(value):
            return float(default)
        numero = float(value)
        return numero if math.isfinite(numero) else float(default)
    except (TypeError, ValueError):
        return float(default)


def _safe_int(value: Any, default: int = 0) -> int:
    return int(round(_safe_float(value, float(default))))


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


def _numeric(series: pd.Series, default: float = 0.0) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").fillna(default).astype(float)


def _safe_mode(series: pd.Series, default: str) -> str:
    limpia = series.dropna()
    if limpia.empty:
        return default
    moda = limpia.mode()
    return _safe_text(moda.iloc[0], default) if not moda.empty else default


def _tri_state_bool(series: pd.Series) -> np.ndarray:
    """1.0 = sí, 0.0 = no, NaN = dato ausente/desconocido."""
    verdaderos = {"true", "1", "si", "sí", "yes", "y", "t"}
    falsos = {"false", "0", "no", "n", "f"}
    valores: list[float] = []
    for valor in series:
        if valor is None or valor is pd.NA or valor is pd.NaT:
            valores.append(np.nan)
            continue
        try:
            if pd.isna(valor):
                valores.append(np.nan)
                continue
        except (TypeError, ValueError):
            pass
        if isinstance(valor, (bool, np.bool_)):
            valores.append(1.0 if bool(valor) else 0.0)
        elif isinstance(valor, (int, np.integer)) and int(valor) in (0, 1):
            valores.append(float(int(valor)))
        else:
            texto = str(valor).strip().lower()
            if texto in verdaderos:
                valores.append(1.0)
            elif texto in falsos:
                valores.append(0.0)
            else:
                valores.append(np.nan)
    return np.asarray(valores, dtype=float)


def _vector(value: Any) -> np.ndarray:
    if isinstance(value, pd.Series):
        arreglo = value.to_numpy(dtype=float, na_value=np.nan)
    else:
        arreglo = np.asarray(value, dtype=float)
    arreglo = np.nan_to_num(arreglo, nan=0.0, posinf=1.0, neginf=0.0)
    return np.clip(arreglo, 0.0, 1.0)


def _validar_columnas(df: pd.DataFrame, requeridas: set[str], nombre: str) -> None:
    faltantes = sorted(requeridas - set(df.columns))
    if faltantes:
        raise ValueError(f"Faltan columnas requeridas en {nombre}: {faltantes}")


def clasificar_nivel(puntaje: float) -> str:
    try:
        valor = float(puntaje)
    except (TypeError, ValueError):
        return "Sin dato"
    if not math.isfinite(valor):
        return "Sin dato"
    if valor >= 75.0:
        return "Crítico"
    if valor >= 50.0:
        return "Alto"
    if valor >= 25.0:
        return "Medio"
    return "Bajo"


def _calcular_proximidad(row: pd.Series) -> tuple[float, str]:
    tipo = _safe_text(row.get("tipo_amenaza")).lower()

    if tipo == "inundacion":
        distancia = max(0.0, _safe_float(row.get("distancia_cauce_m"), 150.0))
        score = float(np.clip(1.0 - (distancia / 280.0), 0.15, 1.0))
        return score, f"Cercanía al cauce ({int(distancia)} m)"

    if tipo == "deslizamiento":
        pendiente = max(0.0, _safe_float(row.get("pendiente_terreno_pct"), 15.0))
        score = float(np.clip(pendiente / 40.0, 0.15, 1.0))
        return score, f"Pendiente pronunciada del terreno ({pendiente:.1f}%)"

    if tipo == "incendio_forestal":
        distancia = max(0.0, _safe_float(row.get("distancia_vegetacion_m"), 100.0))
        score = float(np.clip(1.0 - (distancia / 180.0), 0.15, 1.0))
        return score, f"Proximidad a cobertura vegetal ({int(distancia)} m)"

    # Un tipo desconocido no debe heredar silenciosamente la lógica de vegetación.
    return 0.5, "Tipo de amenaza no reconocido"


def _formula_riesgo(
    amenaza: Any,
    v_fisica: Any,
    v_social: Any,
    exposicion: Any,
) -> np.ndarray:
    """Fórmula 0-100 con entradas sanitizadas; nunca devuelve NaN/Infinity."""
    a = _vector(amenaza)
    vf = _vector(v_fisica)
    vs = _vector(v_social)
    exp = _vector(exposicion)

    v_total = np.clip(0.5 * vf + 0.5 * vs, 0.0, 1.0)
    producto = np.clip(a * v_total * exp, 0.0, 1.0)
    producto = np.nan_to_num(producto, nan=0.0, posinf=1.0, neginf=0.0)
    return np.round(np.power(producto, 0.72) * 100.0, 2)


def evaluar_riesgo_inmuebles(
    df_inm: pd.DataFrame,
    df_hogares: pd.DataFrame,
    zonas_props: list[dict],
) -> pd.DataFrame:
    """Cruza inmuebles con hogares y zonas, calcula puntaje 0-100 y genera top_razones."""
    _validar_columnas(df_inm, _COLUMNAS_INMUEBLES, "inmuebles")
    _validar_columnas(df_hogares, _COLUMNAS_HOGARES, "hogares")

    df = df_inm.copy()
    df["id_inmueble"] = df["id_inmueble"].astype("string").str.strip()
    df["id_zona"] = df["id_zona"].astype("string").str.strip()

    for columna in (
        "distancia_cauce_m",
        "distancia_vegetacion_m",
        "pendiente_terreno_pct",
        "eventos_previos",
        "num_personas",
        "menores_5",
        "adultos_mayores",
        "personas_discapacidad",
    ):
        df[columna] = _numeric(df[columna], 0.0)

    for columna, default in (
        ("tipo_amenaza", "Sin dato"),
        ("nivel_amenaza", "Sin dato"),
        ("material_predominante", "Sin dato"),
        ("estado_estructural", "Sin dato"),
        ("tipo_ocupacion", "Sin dato"),
    ):
        df[columna] = df[columna].map(lambda valor: _safe_text(valor, default))

    # ------------------------------------------------------------------
    # Agregación de hogares: etiquetas con fallback para inmuebles sin hogar
    # ------------------------------------------------------------------
    hog = df_hogares.copy()
    hog["id_inmueble"] = hog["id_inmueble"].astype("string").str.strip()
    hog["sisben_score"] = hog["grupo_sisben"].map(MAPA_SISBEN).fillna(0.5).astype(float)
    hog["tenencia_score"] = hog["tenencia"].map(MAPA_TENENCIA).fillna(0.5).astype(float)
    hog["_notifica"] = _tri_state_bool(hog["acepta_notificaciones"])
    hog["_notifica"] = np.nan_to_num(hog["_notifica"], nan=0.0)

    if hog.empty:
        hog_agg = pd.DataFrame(
            columns=[
                "id_inmueble",
                "sisben_max",
                "tenencia_max",
                "hogares_notificables",
                "grupo_sisben_pred",
                "tenencia_pred",
            ]
        )
    else:
        hog_agg = hog.groupby("id_inmueble", as_index=False).agg(
            sisben_max=("sisben_score", "max"),
            tenencia_max=("tenencia_score", "max"),
            hogares_notificables=("_notifica", "sum"),
            grupo_sisben_pred=("grupo_sisben", lambda serie: _safe_mode(serie, "Sin encuesta")),
            tenencia_pred=("tenencia", lambda serie: _safe_mode(serie, "Propia")),
        )

    zonas = [
        zona
        for zona in zonas_props
        if isinstance(zona, dict) and zona.get("elemento") == "zona"
    ]
    if zonas:
        zonas_df = pd.DataFrame(zonas)
        for columna in ("id_zona", "nombre_zona", "umbral_lluvia_mm_h"):
            if columna not in zonas_df.columns:
                zonas_df[columna] = pd.NA
        zonas_df = zonas_df[["id_zona", "nombre_zona", "umbral_lluvia_mm_h"]].drop_duplicates(
            subset=["id_zona"], keep="first"
        )
    else:
        zonas_df = pd.DataFrame(columns=["id_zona", "nombre_zona", "umbral_lluvia_mm_h"])

    df = df.merge(hog_agg, on="id_inmueble", how="left").merge(zonas_df, on="id_zona", how="left")

    df["sisben_max"] = _numeric(df["sisben_max"], 0.5)
    df["tenencia_max"] = _numeric(df["tenencia_max"], 0.5)
    df["hogares_notificables"] = _numeric(df["hogares_notificables"], 0.0).round().astype(int)
    df["grupo_sisben_pred"] = df["grupo_sisben_pred"].map(
        lambda valor: _safe_text(valor, "Sin encuesta")
    )
    df["tenencia_pred"] = df["tenencia_pred"].map(lambda valor: _safe_text(valor, "Propia"))
    df["nombre_zona"] = df["nombre_zona"].map(lambda valor: _safe_text(valor, "Sin zona"))

    # 1. Dimensión Amenaza
    a_base = df["nivel_amenaza"].map(MAPA_NIVEL_AMENAZA).fillna(0.5).astype(float)
    if df.empty:
        a_prox = np.asarray([], dtype=float)
        etiquetas_prox: list[str] = []
    else:
        prox = df.apply(_calcular_proximidad, axis=1)
        a_prox = np.asarray([fila[0] for fila in prox], dtype=float)
        etiquetas_prox = [fila[1] for fila in prox]
    df["dim_amenaza"] = np.round(0.6 * a_base.to_numpy() + 0.4 * a_prox, 4)

    # 2. Dimensión Vulnerabilidad Física
    v_mat = df["material_predominante"].map(MAPA_MATERIAL).fillna(0.5).astype(float)
    v_est = df["estado_estructural"].map(MAPA_ESTADO).fillna(0.5).astype(float)
    v_ocup = df["tipo_ocupacion"].map(MAPA_OCUPACION).fillna(0.5).astype(float).to_numpy()

    muro = _tri_state_bool(df["tiene_muro_contencion"])
    alcantarillado = _tri_state_bool(df["tiene_alcantarillado"])
    es_deslizamiento = df["tipo_amenaza"].eq("deslizamiento").to_numpy()
    v_infra = np.where(
        es_deslizamiento,
        np.where(np.isnan(muro), 0.5, np.where(muro >= 0.5, 0.2, 0.95)),
        np.where(np.isnan(alcantarillado), 0.5, np.where(alcantarillado >= 0.5, 0.25, 0.9)),
    )
    v_evt = np.clip(_numeric(df["eventos_previos"], 0.0).to_numpy() / 3.0, 0.0, 1.0)

    df["dim_v_fisica"] = np.round(
        0.25 * v_mat.to_numpy()
        + 0.25 * v_est.to_numpy()
        + 0.20 * v_ocup
        + 0.15 * v_infra
        + 0.15 * v_evt,
        4,
    )

    # 3. Dimensión Vulnerabilidad Social (sin 0/0)
    num_personas = _numeric(df["num_personas"], 0.0).clip(lower=0.0)
    vulnerables_brutos = (
        _numeric(df["menores_5"], 0.0)
        + _numeric(df["adultos_mayores"], 0.0)
        + _numeric(df["personas_discapacidad"], 0.0)
    ).clip(lower=0.0)
    vulnerables = np.where(
        num_personas.to_numpy() > 0,
        np.minimum(vulnerables_brutos.to_numpy(), num_personas.to_numpy()),
        0.0,
    )
    ratio_vulnerabilidad = np.divide(
        vulnerables,
        num_personas.to_numpy(),
        out=np.zeros_like(vulnerables, dtype=float),
        where=num_personas.to_numpy() > 0,
    )
    v_demog = np.clip(ratio_vulnerabilidad * 1.5, 0.0, 1.0)
    df["poblacion_vulnerable"] = np.rint(vulnerables_brutos.to_numpy()).astype(int)
    df["dim_v_social"] = np.round(
        0.45 * v_demog + 0.35 * df["sisben_max"].to_numpy() + 0.20 * df["tenencia_max"].to_numpy(),
        4,
    )

    # 4. Dimensión Exposición
    df["dim_exposicion"] = np.where(
        num_personas.to_numpy() > 0,
        np.round(np.clip(0.68 + (num_personas.to_numpy() / 10.0) * 0.32, 0.68, 1.0), 4),
        0.0,
    )

    # 5. Puntaje final y nivel
    df["puntaje"] = _formula_riesgo(
        df["dim_amenaza"],
        df["dim_v_fisica"],
        df["dim_v_social"],
        df["dim_exposicion"],
    )
    df["nivel"] = [clasificar_nivel(valor) for valor in df["puntaje"]]

    # 6. Explicabilidad ANTES de ordenar, para que los índices sigan alineados.
    razones_lista: list[list[str]] = []
    for posicion, (_, row) in enumerate(df.iterrows()):
        infra_texto = (
            "Sin muro de contención en ladera"
            if row["tipo_amenaza"] == "deslizamiento"
            else "Sin conexión a alcantarillado"
        )
        factores = [
            (_safe_float(a_base.iloc[posicion]), f"Zona en amenaza {row['nivel_amenaza']} ({row['tipo_amenaza']})"),
            (_safe_float(a_prox[posicion]), etiquetas_prox[posicion]),
            (_safe_float(v_mat.iloc[posicion]), f"Material vulnerable: {row['material_predominante']}"),
            (_safe_float(v_est.iloc[posicion]), f"Estado estructural {row['estado_estructural'].lower()}"),
            (_safe_float(v_ocup[posicion]), f"Ocupación {row['tipo_ocupacion'].lower()}"),
            (_safe_float(v_infra[posicion]), infra_texto),
            (
                _safe_float(v_evt[posicion]),
                f"Historial de {_safe_int(row['eventos_previos'])} eventos previos",
            ),
            (
                _safe_float(v_demog[posicion]),
                f"{_safe_int(row['poblacion_vulnerable'])} personas vulnerables (<5 años, 60+ o discapacidad)",
            ),
            (
                _safe_float(row["sisben_max"]),
                f"Vulnerabilidad socioeconómica SISBÉN {row['grupo_sisben_pred']}",
            ),
            (_safe_float(row["tenencia_max"]), f"Tenencia: {row['tenencia_pred']}"),
        ]
        top3 = [
            texto
            for _, texto in sorted(factores, key=lambda elemento: elemento[0], reverse=True)[:3]
        ]
        razones_lista.append(top3)

    df["top_razones"] = razones_lista

    df = df.sort_values(
        by=["puntaje", "poblacion_vulnerable", "num_personas", "id_inmueble"],
        ascending=[False, False, False, True],
        kind="mergesort",
    ).reset_index(drop=True)
    df["posicion_priorizacion"] = np.arange(1, len(df) + 1)
    return df


def generar_plan_prevencion(df_eval: pd.DataFrame) -> pd.DataFrame:
    """Agrupa zonas, asigna medida, orden de atención y meta de reducción."""
    if df_eval.empty:
        return pd.DataFrame(columns=PLAN_COLUMNS)

    df = df_eval.copy()
    df["id_zona"] = df["id_zona"].map(lambda valor: _safe_text(valor, "Sin zona"))
    registros: list[dict[str, Any]] = []

    for id_zona, grp in df.groupby("id_zona", sort=False):
        total = int(len(grp))
        criticos_antes = int((grp["nivel"] == "Crítico").sum())
        altos_antes = int((grp["nivel"] == "Alto").sum())
        medios_antes = int((grp["nivel"] == "Medio").sum())
        bajos_antes = int((grp["nivel"] == "Bajo").sum())

        personas_criticas = _safe_int(_numeric(grp.loc[grp["nivel"] == "Crítico", "num_personas"], 0.0).sum())
        vuln_critica = _safe_int(
            _numeric(grp.loc[grp["nivel"] == "Crítico", "poblacion_vulnerable"], 0.0).sum()
        )
        obras_2026_sv = _safe_int(np.nansum(_tri_state_bool(grp["alerta_2026_sin_visita"])))
        pct_amenaza_alta = (
            float((grp["nivel_amenaza"] == "alta").mean() * 100.0) if total else 0.0
        )
        pct_altos = (altos_antes / total) * 100.0 if total else 0.0

        if criticos_antes >= 4 or (pct_amenaza_alta >= 60.0 and criticos_antes >= 2):
            medida = "Reubicar"
            justificacion = (
                f"{criticos_antes} predios críticos y {pct_amenaza_alta:.0f}% del área en amenaza alta "
                "no mitigable en sitio; requiere reubicación prioritaria."
            )
            exposicion_post = np.where(
                grp["nivel"].to_numpy() == "Crítico",
                0.0,
                grp["dim_exposicion"].to_numpy(),
            )
            puntaje_post = _formula_riesgo(
                grp["dim_amenaza"],
                grp["dim_v_fisica"],
                grp["dim_v_social"],
                exposicion_post,
            )
        elif criticos_antes >= 1 or pct_altos >= 35.0:
            medida = "Mitigar"
            justificacion = (
                f"{criticos_antes} predios críticos y {altos_antes} en riesgo alto mitigables "
                "mediante obras de control (drenaje/contención) y reforzamiento estructural."
            )
            puntaje_post = _formula_riesgo(
                grp["dim_amenaza"].to_numpy() * 0.60,
                grp["dim_v_fisica"].to_numpy() * 0.50,
                grp["dim_v_social"].to_numpy(),
                grp["dim_exposicion"].to_numpy(),
            )
        elif obras_2026_sv >= 2:
            medida = "Vigilar y controlar ocupación"
            justificacion = (
                f"Sin predios críticos actuales, pero registra {obras_2026_sv} construcciones nuevas "
                "de 2026 sin visita técnica en zona de amenaza."
            )
            puntaje_post = grp["puntaje"].to_numpy() * 0.90
        else:
            medida = "Comunicar"
            justificacion = (
                "Riesgo predominante medio/bajo sin inmuebles críticos; focalizar en alertas "
                "preventivas comunitarias y rutas de evacuación."
            )
            puntaje_post = grp["puntaje"].to_numpy() * 0.85

        niveles_post = np.asarray([clasificar_nivel(valor) for valor in puntaje_post])
        criticos_despues = int((niveles_post == "Crítico").sum())
        reduccion_criticos = criticos_antes - criticos_despues
        salen_critico = (grp["nivel"].to_numpy() == "Crítico") & (niveles_post != "Crítico")
        personas_beneficiadas = _safe_int(
            _numeric(grp.loc[salen_critico, "num_personas"], 0.0).sum()
        )

        registros.append(
            {
                "id_zona": str(id_zona),
                "nombre_zona": _safe_text(grp["nombre_zona"].iloc[0], "Sin zona"),
                "tipo_amenaza": _safe_text(grp["tipo_amenaza"].iloc[0]),
                "localidad": _safe_text(grp["localidad"].iloc[0]) if "localidad" in grp else "Sin dato",
                "total_inmuebles": total,
                "criticos_antes": criticos_antes,
                "altos_antes": altos_antes,
                "medios_antes": medios_antes,
                "bajos_antes": bajos_antes,
                "personas_criticas": personas_criticas,
                "poblacion_vulnerable_critica": vuln_critica,
                "construcciones_2026_sin_visita": obras_2026_sv,
                "medida_recomendada": medida,
                "justificacion": justificacion,
                "criticos_despues": criticos_despues,
                "reduccion_criticos": reduccion_criticos,
                "personas_salen_critico": personas_beneficiadas,
            }
        )

    plan_df = pd.DataFrame(registros, columns=PLAN_COLUMNS)
    plan_df = plan_df.sort_values(
        by=[
            "criticos_antes",
            "poblacion_vulnerable_critica",
            "altos_antes",
            "construcciones_2026_sin_visita",
        ],
        ascending=[False, False, False, False],
        kind="mergesort",
    ).reset_index(drop=True)
    plan_df["orden_intervencion"] = np.arange(1, len(plan_df) + 1)
    return plan_df

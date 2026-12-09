"""Utilidades de serialización estricta para la capa de persistencia.

Convierte tipos de pandas/numpy a tipos nativos de Python y garantiza que
ningún valor no finito llegue a un JSON RFC 8259. Esto evita errores 500 en
FastAPI cuando `JSONResponse` serializa el snapshot o las consultas SQLite.
"""

from __future__ import annotations

import json
import math
from datetime import date, datetime
from typing import Any

import numpy as np
import pandas as pd


def to_jsonable(value: Any) -> Any:
    """Convierte recursivamente un valor a algo serializable por `json.dumps`."""
    if value is None:
        return None

    if isinstance(value, (np.bool_, bool)):
        return bool(value)

    if isinstance(value, np.integer):
        return int(value)

    if isinstance(value, (np.floating, float)):
        numero = float(value)
        return numero if math.isfinite(numero) else None

    if isinstance(value, (pd.Timestamp, datetime, date)):
        return value.isoformat()

    if value is pd.NA or value is pd.NaT:
        return None

    if isinstance(value, dict):
        return {str(clave): to_jsonable(valor) for clave, valor in value.items()}

    if isinstance(value, (list, tuple, set, np.ndarray)):
        return [to_jsonable(elemento) for elemento in value]

    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass

    return value


def records_from_dataframe(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Convierte un DataFrame a registros JSON-safe, sin pasar por to_json."""
    return to_jsonable(df.to_dict(orient="records"))


def dumps_strict(value: Any) -> str:
    """Serializa con `allow_nan=False` y sin tipos numpy."""
    return json.dumps(to_jsonable(value), ensure_ascii=False, allow_nan=False)

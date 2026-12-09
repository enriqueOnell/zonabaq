"""API REST de ZonaBQuilla construida con FastAPI.

Expone los datos territoriales, el plan de prevención por zonas, las alertas
tempranas por lluvia y la simulación de notificaciones con control de acceso
por rol conforme a la Ley 1581 de 2012 (Habeas Data).
"""

import logging
import os
import secrets
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.etl.run_pipeline import ejecutar_pipeline
from app.repositories.territorio_repo import TerritorioRepository


logger = logging.getLogger("zonabquilla.api")

BACKEND_DIR = Path(__file__).resolve().parents[2]
repo = TerritorioRepository(
    output_dir=BACKEND_DIR / "output",
    data_dir=BACKEND_DIR / "data",
)

# La clave es opcional para el modo demo/hackatón. En producción se define
# ZONABQUILLA_FUNCIONARIO_API_KEY y el rol funcionario exige el header X-API-Key.
FUNCIONARIO_API_KEY = os.getenv("ZONABQUILLA_FUNCIONARIO_API_KEY", "").strip()

_ORIGINS_ENV = os.getenv("ZONABQUILLA_CORS_ORIGINS", "")
if _ORIGINS_ENV.strip():
    CORS_ORIGINS = [origen.strip() for origen in _ORIGINS_ENV.split(",") if origen.strip()]
else:
    CORS_ORIGINS = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:4173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:4173",
    ]


def _archivos_requeridos() -> list[Path]:
    return [
        repo.db_path,
        repo.snapshot_path,
        BACKEND_DIR / "output" / "resultados_riesgo.csv",
        BACKEND_DIR / "output" / "plan_prevencion.csv",
    ]


def _asegurar_datos() -> None:
    if all(archivo.exists() for archivo in _archivos_requeridos()):
        return
    try:
        ejecutar_pipeline()
    except Exception as exc:  # se reporta como 503, nunca como stacktrace HTTP
        logger.exception("No fue posible regenerar los datos del pipeline")
        raise HTTPException(
            status_code=503,
            detail="Los datos territoriales no están disponibles en este momento.",
        ) from exc
    if not all(archivo.exists() for archivo in _archivos_requeridos()):
        raise HTTPException(
            status_code=503,
            detail="El pipeline no generó todos los entregables requeridos.",
        )


def _autorizar_funcionario(x_api_key: str | None, *, exigir_clave_configurada: bool = False) -> None:
    if not FUNCIONARIO_API_KEY:
        if exigir_clave_configurada:
            raise HTTPException(
                status_code=403,
                detail="El detalle individual requiere configurar ZONABQUILLA_FUNCIONARIO_API_KEY.",
            )
        return  # Modo demo/hackatón para la vista completa agregada.
    if not x_api_key or not secrets.compare_digest(x_api_key, FUNCIONARIO_API_KEY):
        raise HTTPException(
            status_code=403,
            detail="El rol funcionario requiere una clave de acceso válida.",
        )


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        _asegurar_datos()
    except HTTPException:
        logger.exception("Arranque sin datos; los endpoints responderán 503 hasta regenerarlos")
    yield


app = FastAPI(
    title="ZonaBQuilla API",
    description="API de análisis de riesgo territorial, planes de prevención y alertas tempranas.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key"],
)


@app.exception_handler(FileNotFoundError)
async def archivo_no_encontrado(_: Request, exc: FileNotFoundError) -> JSONResponse:
    logger.warning("Archivo de datos no encontrado: %s", exc)
    return JSONResponse(
        status_code=503,
        content={"detail": "Los datos territoriales no están disponibles."},
    )


@app.exception_handler(sqlite3.Error)
async def error_sqlite(_: Request, exc: sqlite3.Error) -> JSONResponse:
    logger.exception("Error de persistencia SQLite")
    return JSONResponse(
        status_code=503,
        content={"detail": "La base de datos territorial no está disponible."},
    )


@app.exception_handler(Exception)
async def error_no_controlado(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("Error no controlado en la API")
    return JSONResponse(
        status_code=500,
        content={"detail": "Error interno del servidor."},
    )


@app.get(
    "/api/territorio",
    summary="Consultar datos territoriales por rol",
    description=(
        "Devuelve el estado territorial filtrado según el rol (`consulta_publica` o "
        "`funcionario`). En `consulta_publica` omite registros individuales de inmuebles "
        "y listas de IDs (Ley 1581). El rol `funcionario` valida `X-API-Key` si "
        "`ZONABQUILLA_FUNCIONARIO_API_KEY` está configurada."
    ),
)
def get_territorio(
    rol: Literal["funcionario", "consulta_publica"] = Query(
        default="consulta_publica",
        description="Control de acceso según Ley 1581 de 2012",
    ),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    if rol == "funcionario":
        _autorizar_funcionario(x_api_key)
    _asegurar_datos()
    return repo.obtener_datos_por_rol(rol)


@app.get(
    "/api/plan-prevencion",
    summary="Consultar plan de prevención por zonas",
    description="Retorna la matriz agregada de las 14 zonas con medida recomendada, orden de intervención y reducción estimada de predios críticos.",
)
def get_plan_prevencion():
    _asegurar_datos()
    datos = repo.obtener_datos_por_rol("consulta_publica")
    return {"plan": datos["plan_prevencion"]}


@app.get(
    "/api/alertas-lluvia",
    summary="Consultar alertas tempranas por lluvia",
    description="Retorna las zonas evaluadas frente a su umbral horario de precipitación, el pico registrado y el conteo de hogares notificables.",
)
def get_alertas_lluvia():
    _asegurar_datos()
    datos = repo.obtener_datos_por_rol("consulta_publica")
    return {"alertas": datos["alertas_lluvia"]}


@app.post(
    "/api/simular-notificacion/{id_zona}",
    summary="Simular envío de alertas a hogares autorizados",
    description=(
        "Cuenta o lista los hogares de `id_zona` con `acepta_notificaciones = True`. "
        "Si `incluir_detalle=true`, exige `ZONABQUILLA_FUNCIONARIO_API_KEY` configurada "
        "y un header `X-API-Key` válido."
    ),
)
def simular_notificacion(
    id_zona: str,
    incluir_detalle: bool = Query(
        default=False,
        description="Solo un funcionario autorizado puede recibir datos individuales.",
    ),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
):
    _asegurar_datos()
    destinatarios = repo.obtener_hogares_notificables_zona(id_zona.upper())
    if not destinatarios:
        raise HTTPException(
            status_code=404,
            detail=f"No se encontraron hogares con autorización de notificación en {id_zona}",
        )

    if incluir_detalle:
        _autorizar_funcionario(x_api_key, exigir_clave_configurada=True)

    return {
        "id_zona": id_zona.upper(),
        "total_enviados": len(destinatarios),
        "detalle_incluido": bool(incluir_detalle),
        "cumplimiento_habeas_data": "Solo hogares con acepta_notificaciones = True",
        "destinatarios": destinatarios if incluir_detalle else [],
    }

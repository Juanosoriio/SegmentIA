"""
Punto de entrada de la API FastAPI para SegmentIA.

Esta aplicación expone los endpoints para cargar datos, segmentar clientes,
predecir recompra, consultar resultados y exportar CSV.

Incluye:
- Logging básico (solo ruta y tipo de excepción, sin datos sensibles).
- Manejo de errores con mensajes en español y sin detalles internos.
- CORS para el frontend local.
- Middleware HTTP para excepciones no controladas (500 genérico).
"""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.cors import CORSMiddleware

from api.rutas import router
from repositorio.repositorio_datos import ErrorRepositorio
from servicios.carga_datos import ErrorValidacionCSV
from servicios.segmentacion import ErrorSegmentacion
from servicios.prediccion import ErrorPrediccion

# --- Configuración de logging (M1) ---
# Solo se registra la ruta y el tipo de excepción. Nunca exc_info, traceback,
# str(exc) ni datos de clientes.
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("segmentia")

# --- Mensaje único para errores 500 (M2) ---
MENSAJE_ERROR_INESPERADO = (
    "Ocurrió un problema inesperado. Intente de nuevo; "
    "si continúa, revise el archivo cargado."
)

# Instancia principal de la aplicación FastAPI
app = FastAPI(
    title="SegmentIA API",
    description="API para segmentación de clientes y predicción de recompra",
    version="1.0.0",
)

# --- Middleware HTTP para excepciones no controladas (M3) ---
# Se registra ANTES de add_middleware(CORSMiddleware) para que CORS quede
# como la capa más externa y sus cabeceras se apliquen también a las respuestas
# de error 500 generadas por este middleware.
@app.middleware("http")
async def unexpected_error_middleware(request: Request, call_next):
    """
    Middleware que captura cualquier excepción no controlada durante el
    procesamiento de la petición y devuelve un 500 con un mensaje genérico.

    Registra solo la ruta y el tipo de excepción. No expone detalles internos.
    """
    try:
        return await call_next(request)
    except Exception as exc:
        logger.error(
            "Excepción no controlada en %s: %s",
            request.url.path,
            type(exc).__name__,
        )
        return JSONResponse(
            status_code=500,
            content={"detalle": MENSAJE_ERROR_INESPERADO},
        )

# --- CORS (M4) ---
# Registrado después del middleware de errores para que sea la capa más externa.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

# --- Handlers de excepción propios (M5) ---

@app.exception_handler(ErrorValidacionCSV)
async def validacion_csv_handler(request: Request, exc: ErrorValidacionCSV):
    """Error de validación del CSV subido -> 400 con el mensaje exacto del servicio."""
    return JSONResponse(
        status_code=400,
        content={"detalle": str(exc)},
    )


@app.exception_handler(ErrorSegmentacion)
async def segmentacion_handler(request: Request, exc: ErrorSegmentacion):
    """Error de segmentación -> 400 con el mensaje exacto del servicio."""
    return JSONResponse(
        status_code=400,
        content={"detalle": str(exc)},
    )


@app.exception_handler(ErrorPrediccion)
async def prediccion_handler(request: Request, exc: ErrorPrediccion):
    """Error de predicción -> 400 con el mensaje exacto del servicio."""
    return JSONResponse(
        status_code=400,
        content={"detalle": str(exc)},
    )


@app.exception_handler(ErrorRepositorio)
async def repositorio_handler(request: Request, exc: ErrorRepositorio):
    """Error de repositorio -> 500 con mensaje genérico, registrando solo ruta y tipo."""
    logger.error(
        "ErrorRepositorio en %s: %s",
        request.url.path,
        type(exc).__name__,
    )
    return JSONResponse(
        status_code=500,
        content={"detalle": MENSAJE_ERROR_INESPERADO},
    )


@app.exception_handler(StarletteHTTPException)
async def starlette_http_exception_handler(request: Request, exc: StarletteHTTPException):
    """
    Excepciones HTTP de Starlette.
    - 404 -> mensaje en español.
    - 405 -> mensaje en español.
    - Otros estados (p. ej. 409) -> exc.detail tal cual.
    """
    if exc.status_code == 404:
        detalle = "No se encontró la página solicitada."
    elif exc.status_code == 405:
        detalle = "Esta acción no está permitida."
    else:
        detalle = exc.detail
    return JSONResponse(
        status_code=exc.status_code,
        content={"detalle": detalle},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Errores de validación de Pydantic / multipart -> 400 con mensajes en español
    y sin términos técnicos. Nunca se devuelven los textos originales de Pydantic.

    Reglas:
    - Campo 'file' ausente (multipart) -> "No se recibió ningún archivo. Seleccione un archivo CSV."
    - Campo 'k' ausente -> "Indique cuántos segmentos desea."
    - Cualquier otro caso -> "Los datos enviados no son válidos. Revise el archivo y vuelva a intentarlo."
    """
    errores = exc.errors()
    if not errores:
        return JSONResponse(
            status_code=400,
            content={"detalle": "Los datos enviados no son válidos. Revise el archivo y vuelva a intentarlo."},
        )

    for error in errores:
        loc = error.get("loc", [])
        # Detectar campo faltante 'file' (multipart)
        if any(str(part) == "file" for part in loc):
            return JSONResponse(
                status_code=400,
                content={"detalle": "No se recibió ningún archivo. Seleccione un archivo CSV."},
            )
        # Detectar campo faltante 'k'
        if any(str(part) == "k" for part in loc):
            return JSONResponse(
                status_code=400,
                content={"detalle": "Indique cuántos segmentos desea."},
            )

    return JSONResponse(
        status_code=400,
        content={"detalle": "Los datos enviados no son válidos. Revise el archivo y vuelva a intentarlo."},
    )

# --- Incluir el router de la API (M6) ---
app.include_router(router)

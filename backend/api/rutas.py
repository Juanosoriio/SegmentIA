"""
Endpoints de la API de SegmentIA.

Define los 4 endpoints de la capa API (capa de entrada):
- POST /api/datos     : recibe CSV, lo valida, guarda ventas e invalida resultados.
- POST /api/analisis  : segmenta clientes, predice recompra y guarda resultados.
- GET  /api/resultados: devuelve los resultados guardados.
- GET  /api/exportar  : descarga los resultados como CSV.

Todos los endpoints son sincronos (def, no async def).
No hay logging aqui (el middleware del Paso 3 lo maneja).
El router no se conecta a main.py aqui (se hace en el Paso 3).
"""

import csv
import io
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response

from modelos.esquemas import (
    RespuestaAnalisis,
    RespuestaDatos,
    RespuestaError,
    SolicitudAnalisis,
)
from repositorio.repositorio_datos import (
    DatosNoEncontradosError,
    borrar_resultados,
    guardar_resultados,
    leer_resultados,
    leer_ventas,
)
from servicios.carga_datos import TAMANO_MAXIMO_BYTES, procesar_csv
from servicios.prediccion import predecir_recompra
from servicios.segmentacion import segmentar_clientes

router = APIRouter()

# Mensajes de error en espanol con tildes (sin terminos tecnicos).
MENSAJE_SIN_VENTAS = (
    "No hay ventas cargadas. Primero cargue un archivo CSV."
)
MENSAJE_SIN_RESULTADOS = (
    "No hay resultados de análisis. "
    "Ejecute el análisis para ver y descargar los resultados."
)


def get_carpeta_datos() -> Optional[Path]:
    """
    Devuelve None para que el repositorio use su carpeta por defecto.

    Las pruebas sobrescriben esta dependencia con tmp_path via
    dependency_overrides. Nunca retorna una ruta relativa hardcodeada.
    """
    return None


@router.post(
    "/api/datos",
    response_model=RespuestaDatos,
    responses={
        400: {"model": RespuestaError},
        500: {"model": RespuestaError},
    },
)
def cargar_datos(
    archivo: UploadFile = File(..., alias="file"),
    carpeta: Optional[Path] = Depends(get_carpeta_datos),
) -> RespuestaDatos:
    """
    POST /api/datos.

    Recibe el archivo CSV (campo multipart "file"), lo valida y guarda las
    ventas. Si todo sale bien, borra resultados.json para invalidar el
    analisis anterior. No valida nada mas del CSV: delega toda la
    validacion a procesar_csv.

    Pasos exactos:
      1. Lee el contenido con un byte de mas para detectar exceso de tamano.
      2. Llama a procesar_csv (valida Y guarda ventas.json).
      3. Solo si no hubo excepcion, llama a borrar_resultados.
      4. Devuelve RespuestaDatos(filas, clientes_unicos).
    """
    nombre = archivo.filename or ""
    contenido = archivo.file.read(TAMANO_MAXIMO_BYTES + 1)  # SIN await
    resumen = procesar_csv(nombre, contenido, carpeta=carpeta)
    borrar_resultados(carpeta=carpeta)
    return RespuestaDatos(
        filas=resumen["filas"],
        clientes_unicos=resumen["clientes_unicos"],
    )


@router.post(
    "/api/analisis",
    response_model=RespuestaAnalisis,
    responses={
        400: {"model": RespuestaError},
        409: {"model": RespuestaError},
        500: {"model": RespuestaError},
    },
)
def ejecutar_analisis(
    solicitud: SolicitudAnalisis,
    carpeta: Optional[Path] = Depends(get_carpeta_datos),
) -> RespuestaAnalisis:
    """
    POST /api/analisis.

    Recibe k, segmenta clientes, predice recompra y guarda los resultados.
    ErrorSegmentacion y ErrorPrediccion NO se capturan aqui (el handler del
    Paso 3 los convierte en 400 con el mensaje real del servicio).

    Pasos exactos:
      1. leer_ventas(carpeta) -> si DatosNoEncontradosError, HTTP 409.
      2. segmentar_clientes(ventas, k).
      3. predecir_recompra(ventas).
      4. Validar que fecha_corte coincida y que los conjuntos de id_cliente
         de segmentacion y prediccion sean IGUALES. Si no, RuntimeError.
      5. Construir el diccionario resultado con clientes unidos por id_cliente.
      6. guardar_resultados(resultado, carpeta) solo si todo salio bien.
      7. Devolver resultado (response_model=RespuestaAnalisis).
    """
    # Paso 1: leer ventas (409 si no hay)
    try:
        ventas = leer_ventas(carpeta=carpeta)
    except DatosNoEncontradosError:
        raise HTTPException(status_code=409, detail=MENSAJE_SIN_VENTAS)

    # Paso 2: segmentar (ErrorSegmentacion no se captura aqui)
    segmentacion = segmentar_clientes(ventas, solicitud.k)

    # Paso 3: predecir recompra (ErrorPrediccion no se captura aqui)
    prediccion = predecir_recompra(ventas)

    # Paso 4: validar consistencia entre segmentacion y prediccion
    if segmentacion["fecha_corte"] != prediccion["fecha_corte"]:
        raise RuntimeError(
            "Los resultados de segmentación y predicción no coinciden."
        )
    ids_segmentacion = {c["id_cliente"] for c in segmentacion["clientes"]}
    ids_prediccion = {p["id_cliente"] for p in prediccion["predicciones"]}
    if ids_segmentacion != ids_prediccion:
        raise RuntimeError(
            "Los resultados de segmentación y predicción no coinciden."
        )

    # Paso 5: construir mapa de probabilidades por id_cliente
    probabilidades_por_cliente = {
        p["id_cliente"]: p["probabilidad_recompra"]
        for p in prediccion["predicciones"]
    }

    # Paso 6: unir clientes de segmentacion con sus probabilidades (dicts planos)
    clientes_unidos = []
    for cliente in segmentacion["clientes"]:
        clientes_unidos.append(
            {
                "id_cliente": cliente["id_cliente"],
                "recencia": cliente["recencia"],
                "frecuencia": cliente["frecuencia"],
                "monto_total": cliente["monto_total"],
                "segmento": cliente["segmento"],
                "probabilidad_recompra": probabilidades_por_cliente[
                    cliente["id_cliente"]
                ],
            }
        )

    # Paso 7: resumenes directamente de segmentacion["resumen"] (ya son dicts planos)
    resumenes = segmentacion["resumen"]

    # Paso 8: ensamblar resultado
    resultado = {
        "fecha_corte": segmentacion["fecha_corte"],
        "fecha_corte_entrenamiento": prediccion["fecha_corte_entrenamiento"],
        "k": segmentacion["k"],
        "clientes_entrenamiento": prediccion["clientes_entrenamiento"],
        "aviso": prediccion["aviso"],
        "resumen": resumenes,
        "clientes": clientes_unidos,
    }

    # Paso 9: guardar resultados solo si todo salio bien
    guardar_resultados(resultado, carpeta=carpeta)

    return resultado


@router.get(
    "/api/resultados",
    response_model=RespuestaAnalisis,
    responses={
        409: {"model": RespuestaError},
        500: {"model": RespuestaError},
    },
)
def obtener_resultados(
    carpeta: Optional[Path] = Depends(get_carpeta_datos),
) -> RespuestaAnalisis:
    """
    GET /api/resultados.

    Devuelve los resultados del analisis guardados en resultados.json.
    Si no hay resultados, HTTP 409 con MENSAJE_SIN_RESULTADOS.
    """
    try:
        datos = leer_resultados(carpeta=carpeta)
    except DatosNoEncontradosError:
        raise HTTPException(status_code=409, detail=MENSAJE_SIN_RESULTADOS)
    return datos


@router.get(
    "/api/exportar",
    responses={
        409: {"model": RespuestaError},
        500: {"model": RespuestaError},
    },
)
def exportar_csv(
    carpeta: Optional[Path] = Depends(get_carpeta_datos),
) -> Response:
    """
    GET /api/exportar.

    Genera un CSV con cabecera exacta id_cliente,segmento,probabilidad_recompra
    y una fila por cliente en el orden de resultados["clientes"].
    Devuelve Response con media_type text/csv y Content-Disposition para
    descarga como archivo resultados_segmentia.csv.
    Si no hay resultados, HTTP 409 con MENSAJE_SIN_RESULTADOS.
    """
    try:
        datos = leer_resultados(carpeta=carpeta)
    except DatosNoEncontradosError:
        raise HTTPException(status_code=409, detail=MENSAJE_SIN_RESULTADOS)

    buffer = io.StringIO()
    escritor = csv.writer(buffer)
    escritor.writerow(["id_cliente", "segmento", "probabilidad_recompra"])
    for cliente in datos["clientes"]:
        escritor.writerow(
            [cliente["id_cliente"], cliente["segmento"], cliente["probabilidad_recompra"]]
        )

    return Response(
        content=buffer.getvalue(),
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="resultados_segmentia.csv"'
        },
    )

"""
Esquemas Pydantic v2 para la API de SegmentIA.

Define los modelos de request y response para los endpoints:
- POST /api/datos
- POST /api/analisis
- GET  /api/resultados
- GET  /api/exportar

Nombres en espanol, comentarios abundantes, tipos nativos de Python.
Sin Field(ge=2, le=6) ni restricciones de k: el servicio de segmentacion
es la unica fuente de las reglas de k (RN-02).
"""

from typing import Any, Dict, List

from pydantic import BaseModel


class SolicitudAnalisis(BaseModel):
    """
    Request de POST /api/analisis.

    k: numero de segmentos. No hay validacion Pydantic (ni Field, ni ge/le)
    porque el servicio de segmentacion es la unica fuente de las reglas
    de k (RN-02). Aceptamos Any para que ErrorSegmentacion sea el unico
    validador y devuelva el mensaje real en espanol.
    """
    k: Any


class RespuestaDatos(BaseModel):
    """
    Response de POST /api/datos.

    filas: numero total de filas de ventas validadas.
    clientes_unicos: numero de id_cliente distintos en el archivo.
    """
    filas: int
    clientes_unicos: int


class ResumenSegmento(BaseModel):
    """
    Resumen de un segmento en la respuesta de analisis.
    """
    nombre: str
    descripcion: str
    cantidad_clientes: int
    frecuencia_media: float
    monto_promedio: float
    monto_total: float
    recencia_media: float
    accion_sugerida: str


class ClienteResultado(BaseModel):
    """
    Un cliente con sus datos de segmento y probabilidad de recompra.
    """
    id_cliente: str
    recencia: int
    frecuencia: int
    monto_total: float
    segmento: str
    probabilidad_recompra: float


class RespuestaAnalisis(BaseModel):
    """
    Response de POST /api/analisis y GET /api/resultados.

    Contiene fecha de corte, fecha de corte de entrenamiento, k, cantidad
    de clientes de entrenamiento, aviso de estimacion, resumen por segmento
    y lista de clientes con su probabilidad de recompra.
    """
    fecha_corte: str
    fecha_corte_entrenamiento: str
    k: int
    clientes_entrenamiento: int
    aviso: str
    resumen: List[ResumenSegmento]
    clientes: List[ClienteResultado]


class RespuestaError(BaseModel):
    """
    Modelo para documentar errores en /docs. El campo se llama "detalle"
    (eleccion unica y coherente, no definida en los documentos del proyecto).
    """
    detalle: str

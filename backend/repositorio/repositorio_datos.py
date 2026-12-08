"""
Capa de repositorio de datos para SegmentIA.

Esta es la UNICA capa que lee y escribe archivos JSON. Los servicios (carga,
segmentacion, prediccion) deben usar estas funciones y NO acceder a los
archivos directamente. Esto permite cambiar el almacenamiento a una base de
datos en el futuro sin modificar el resto del codigo.

IMPORTANTE: Los datos que se pasen a las funciones de guardado DEBEN ser
serializables por json.dump. Los servicios deben convertir tipos de NumPy
(int64, float64, ndarray) y pandas (Timestamp, Series, DataFrame) a tipos
nativos de Python (int, float, str, list, dict) antes de llamar a estas
funciones. Ejemplos de conversion:
  - numpy.int64(5) -> int(5)
  - numpy.float64(3.14) -> float(3.14)
  - pandas.Timestamp('2026-01-01') -> '2026-01-01' (str)
  - pandas.Series -> list(series)
  - pandas.DataFrame -> df.to_dict(orient='records')

Si se intenta guardar algo no serializable, se lanza ErrorRepositorio
sin crear ni el archivo temporal ni el archivo final.
"""

import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Union


# Carpeta por defecto: backend/datos/ (relativa a este archivo)
RUTA_DATOS_POR_DEFECTO = Path(__file__).resolve().parent.parent / "datos"


class DatosNoEncontradosError(Exception):
    """Excepcion cuando se solicita un archivo que no existe."""
    pass


class ErrorRepositorio(Exception):
    """Excepcion para errores de escritura, JSON danado o sistema de archivos."""
    pass


def _obtener_carpeta(carpeta: Optional[Union[str, Path]]) -> Path:
    """Resuelve la carpeta a usar. Si es None, usa la por defecto."""
    if carpeta is None:
        return RUTA_DATOS_POR_DEFECTO
    return Path(carpeta)


def _escribir_atomico(ruta_destino: Path, datos: Any) -> None:
    """
    Escribe datos en JSON de forma atomica: crea archivo temporal,
    escribe ahi, y luego reemplaza el destino con os.replace.

    Si falla cualquier paso, borra el temporal y lanza ErrorRepositorio.
    El archivo destino original queda intacto.
    """
    carpeta = ruta_destino.parent
    temp_fd = None
    temp_path = None
    try:
        carpeta.mkdir(parents=True, exist_ok=True)

        # Crear archivo temporal en la misma carpeta (mismo filesystem para os.replace atomico)
        temp_fd, temp_path_str = tempfile.mkstemp(
            dir=carpeta, prefix=".tmp_", suffix=".json", text=True
        )
        temp_path = Path(temp_path_str)

        # Escribir JSON en el temporal
        with os.fdopen(temp_fd, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, separators=(",", ":"))
            f.flush()
            os.fsync(f.fileno())

        # Reemplazar atomico
        os.replace(temp_path, ruta_destino)

    except (TypeError, ValueError) as e:
        # Datos no serializables
        if temp_path and temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass
        raise ErrorRepositorio(
            "Los datos contienen valores que no se pueden guardar en JSON. "
            "Convierta tipos de NumPy/pandas a tipos nativos de Python (int, float, str)."
        ) from e
    except (OSError, IOError) as e:
        # Error de sistema de archivos
        if temp_path and temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass
        raise ErrorRepositorio("Error al escribir en el almacenamiento de datos.") from e


def _leer_json(ruta_archivo: Path) -> Any:
    """Lee un archivo JSON y maneja errores comunes."""
    try:
        with open(ruta_archivo, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        # El mensaje especifico se pone en la funcion publica
        raise
    except json.JSONDecodeError as e:
        raise ErrorRepositorio("El archivo de datos está dañado o tiene un formato inválido.") from e
    except (OSError, IOError) as e:
        raise ErrorRepositorio("Error al leer el almacenamiento de datos.") from e


# --- Funciones publicas para VENTAS ---

def guardar_ventas(datos: List[Dict], carpeta: Optional[Union[str, Path]] = None) -> None:
    """
    Guarda la lista de ventas validadas en ventas.json.

    Args:
        datos: Lista de diccionarios con las ventas (cada venta: id_cliente, fecha_compra, monto, producto).
        carpeta: Carpeta donde guardar (opcional). Si es None, usa backend/datos/.

    Raises:
        ErrorRepositorio: Si hay error de serializacion o escritura.
    """
    ruta = _obtener_carpeta(carpeta) / "ventas.json"
    _escribir_atomico(ruta, datos)


def leer_ventas(carpeta: Optional[Union[str, Path]] = None) -> List[Dict]:
    """
    Lee las ventas desde ventas.json.

    Args:
        carpeta: Carpeta donde buscar (opcional). Si es None, usa backend/datos/.

    Returns:
        Lista de diccionarios con las ventas.

    Raises:
        DatosNoEncontradosError: Si no existe el archivo de ventas.
        ErrorRepositorio: Si el archivo existe pero esta danado o hay error de lectura.
    """
    ruta = _obtener_carpeta(carpeta) / "ventas.json"
    try:
        return _leer_json(ruta)
    except FileNotFoundError:
        raise DatosNoEncontradosError(
            "No hay ventas cargadas. Cargue un archivo CSV primero."
        )


# --- Funciones publicas para RESULTADOS ---

def guardar_resultados(datos: Dict, carpeta: Optional[Union[str, Path]] = None) -> None:
    """
    Guarda los resultados del analisis (segmentos y predicciones) en resultados.json.

    Args:
        datos: Diccionario con la estructura de resultados (segmentos, predicciones, resumenes).
        carpeta: Carpeta donde guardar (opcional). Si es None, usa backend/datos/.

    Raises:
        ErrorRepositorio: Si hay error de serializacion o escritura.
    """
    ruta = _obtener_carpeta(carpeta) / "resultados.json"
    _escribir_atomico(ruta, datos)


def leer_resultados(carpeta: Optional[Union[str, Path]] = None) -> Dict:
    """
    Lee los resultados del analisis desde resultados.json.

    Args:
        carpeta: Carpeta donde buscar (opcional). Si es None, usa backend/datos/.

    Returns:
        Diccionario con los resultados (segmentos, predicciones, resumenes).

    Raises:
        DatosNoEncontradosError: Si no existe el archivo de resultados.
        ErrorRepositorio: Si el archivo existe pero esta danado o hay error de lectura.
    """
    ruta = _obtener_carpeta(carpeta) / "resultados.json"
    try:
        return _leer_json(ruta)
    except FileNotFoundError:
        raise DatosNoEncontradosError(
            "No hay resultados de análisis. Ejecute la segmentación y la predicción primero."
        )


def borrar_resultados(carpeta: Optional[Union[str, Path]] = None) -> None:
    """
    Borra el archivo de resultados (resultados.json) si existe.

    Esta funcion invalida los resultados de un analisis anterior cuando se
    carga un nuevo archivo CSV. No es error si el archivo no existe.
    NO toca ventas.json.

    Args:
        carpeta: Carpeta donde buscar (opcional). Si es None, usa backend/datos/.

    Raises:
        ErrorRepositorio: Si falla el borrado del archivo.
    """
    ruta = _obtener_carpeta(carpeta) / "resultados.json"
    try:
        # missing_ok=True evita error si el archivo no existe
        ruta.unlink(missing_ok=True)
    except OSError as e:
        raise ErrorRepositorio("No se pudieron borrar los resultados anteriores.") from e
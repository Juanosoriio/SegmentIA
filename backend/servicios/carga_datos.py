"""
Servicio de carga y validacion de archivos CSV para SegmentIA.

Este modulo es responsable de:
- Validar el archivo CSV subido por el usuario (tamano, extension, formato, columnas, valores).
- Convertir los datos a tipos nativos de Python (int, float, str) para que sean serializables en JSON.
- Guardar las ventas validadas usando la capa de repositorio (NO escribe JSON directamente).

Todas las validaciones fallan rapido: si CUALQUIER validacion falla, NO se guarda nada.
"""

import csv
import re
import numpy as np
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd

from repositorio.repositorio_datos import guardar_ventas
from repositorio.repositorio_datos import ErrorRepositorio


# Constantes
TAMANO_MAXIMO_BYTES = 5 * 1024 * 1024  # 5 MB
COLUMNAS_PERMITIDAS = ["id_cliente", "fecha_compra", "monto", "producto"]
PATRON_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PATRON_MONTO = re.compile(r"^[+-]?\d+(\.\d+)?$")


class ErrorValidacionCSV(Exception):
    """Excepcion para errores de validacion del CSV. Mensajes en español, sin detalles internos."""
    pass


def _normalizar_nombre_columna(nombre: str) -> str:
    """Normaliza nombre de columna: strip y lower para comparacion."""
    return nombre.strip().lower()


def _validar_tamano(contenido: bytes) -> None:
    """Valida que el archivo no supere 5 MB."""
    if len(contenido) > TAMANO_MAXIMO_BYTES:
        raise ErrorValidacionCSV("El archivo supera el tamaño máximo de 5 MB")


def _validar_extension(nombre_archivo: str) -> None:
    """Valida que la extension sea .csv (case-insensitive)."""
    if not nombre_archivo.lower().endswith(".csv"):
        raise ErrorValidacionCSV("El archivo debe tener formato .csv")


def _validar_no_vacio(contenido: bytes) -> None:
    """Valida que el archivo no este vacio."""
    if len(contenido) == 0:
        raise ErrorValidacionCSV("El archivo no contiene datos")


def _decodificar_contenido(contenido: bytes) -> str:
    """
    Decodifica el contenido como UTF-8, aceptando BOM (utf-8-sig).
    Lanza ErrorValidacionCSV si la codificacion no es valida.
    """
    try:
        return contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ErrorValidacionCSV("El archivo no tiene codificación UTF-8 válida")


def _leer_csv_pandas(texto_csv: str) -> pd.DataFrame:
    """
    Lee el CSV ya validado estructuralmente usando pandas.
    Mantiene los nombres de columna tal como vienen (pueden tener espacios/case).
    Desactiva la interpretacion automatica de NA/NaN para tratar todo como texto.
    """
    from io import StringIO
    return pd.read_csv(StringIO(texto_csv), keep_default_na=False, na_filter=False)


def _es_fila_vacia(fila: List[str]) -> bool:
    """Determina si una fila leida por csv.reader esta vacia (lista vacia o solo string vacio)."""
    return len(fila) == 0 or (len(fila) == 1 and fila[0] == "")


def _validar_estructura_csv(texto_csv: str) -> tuple[List[str], List[str]]:
    """
    Valida la estructura del CSV usando el modulo csv ANTES de pandas.
    - Lee encabezado, normaliza (strip + lower), detecta duplicados.
    - Verifica que CADA fila de datos tenga exactamente tantos campos como el encabezado.
    - Detecta lineas en blanco intermedias (error) e ignora las del final.
    Retorna tupla (encabezado_original, encabezado_normalizado) en orden canonico.
    Lanza ErrorValidacionCSV con mensaje claro si hay problemas.
    """
    from io import StringIO

    # Parsear con csv.reader para validacion estructural
    reader = csv.reader(StringIO(texto_csv))
    filas = list(reader)

    if not filas:
        raise ErrorValidacionCSV("El archivo no contiene datos")

    # Encabezado: fila 0 (original, sin strip para mapeo posterior)
    encabezado_original = filas[0]
    num_campos_esperados = len(encabezado_original)

    if num_campos_esperados == 0:
        raise ErrorValidacionCSV("El encabezado está vacío")

    # Normalizar nombres de columna (strip + lower) PARA VALIDACION
    encabezado_normalizado = [_normalizar_nombre_columna(c) for c in encabezado_original]

    # Detectar duplicados en encabezado
    vistos = set()
    duplicados = set()
    for c in encabezado_normalizado:
        if c in vistos:
            duplicados.add(c)
        vistos.add(c)

    # Verificar columnas permitidas
    permitidas_set = set(COLUMNAS_PERMITIDAS)
    actuales_set = set(encabezado_normalizado)

    faltantes = permitidas_set - actuales_set
    extras = actuales_set - permitidas_set

    # Preparar partes del mensaje (prioridad: anonimizados > duplicados > faltantes)
    partes_error = []

    if duplicados:
        partes_error.append(f"El archivo tiene columnas duplicadas: {', '.join(sorted(duplicados))}")

    if extras:
        partes_error.append(
            "El archivo contiene columnas no permitidas. "
            "Solo se admiten datos anonimizados con las columnas: "
            "id_cliente, fecha_compra, monto, producto"
        )
    if faltantes:
        partes_error.append(f"Faltan las columnas requeridas: {', '.join(sorted(faltantes))}")

    if partes_error:
        raise ErrorValidacionCSV("; ".join(partes_error))

    # Validar filas de datos
    errores_filas = []
    num_filas_datos = 0

    for i, fila in enumerate(filas[1:], start=1):  # i = 1 es primera fila de datos (fila 2 del archivo)
        # Detectar fila vacia (lista vacia o [""])
        if _es_fila_vacia(fila):
            # Verificar si son solo lineas en blanco FINALES (todas las restantes son vacias)
            restantes = filas[i+1:]  # +1 porque i empieza en 1 y filas[1:] es la primera data
            todas_vacias = all(_es_fila_vacia(f) for f in restantes)
            if todas_vacias:
                break  # ignorar lineas en blanco al final
            # Linea en blanco intermedia -> error
            errores_filas.append(f"Fila {i + 1}: línea vacía")
            continue

        # Verificar numero de campos
        if len(fila) != num_campos_esperados:
            errores_filas.append(
                f"Fila {i + 1}: tiene {len(fila)} campos y el encabezado tiene {num_campos_esperados}. "
                "Si un valor contiene comas, debe ir entre comillas"
            )
            # Solo reportar primeros 5
            if len(errores_filas) >= 5:
                errores_filas.append(f"y {len(filas) - 1 - 4} más")
                break

        num_filas_datos += 1

    if num_filas_datos == 0:
        raise ErrorValidacionCSV("El archivo no contiene datos")

    if errores_filas:
        raise ErrorValidacionCSV("; ".join(errores_filas))

    return encabezado_original, encabezado_normalizado


def _validar_y_normalizar_columnas(df: pd.DataFrame, encabezado_original: List[str]) -> pd.DataFrame:
    """
    Renombra las columnas del DataFrame al orden canonico usando el encabezado original.
    El encabezado_original viene tal como lo leyo csv.reader (sin strip).
    """
    # Normalizar el encabezado original (strip + lower) para hacer el mapeo
    encabezado_normalizado = [_normalizar_nombre_columna(c) for c in encabezado_original]
    # Mapeo: nombre normalizado -> nombre canonico
    mapeo = {norm: canon for norm, canon in zip(encabezado_normalizado, COLUMNAS_PERMITIDAS)}
    # Normalizar las columnas del DataFrame (pandas las lee tal cual vienen en el CSV)
    df_cols_normalizadas = [_normalizar_nombre_columna(c) for c in df.columns]
    # Renombrar columnas del DataFrame a sus versiones normalizadas
    df = df.rename(columns=dict(zip(df.columns, df_cols_normalizadas)))
    # Renombrar usando el mapeo (normalizado -> canonico)
    df = df.rename(columns=mapeo)
    df = df[COLUMNAS_PERMITIDAS]
    return df


def _validar_fecha_es_fecha_real(aaaa: int, mm: int, dd: int) -> bool:
    """Verifica si una fecha es real en el calendario gregoriano."""
    try:
        import datetime
        datetime.date(aaaa, mm, dd)
        return True
    except ValueError:
        return False


def _validar_valores_vectorizado(df: pd.DataFrame) -> List[str]:
    """
    Valida los valores de forma vectorizada donde sea posible.
    Retorna lista de errores (max 5 por tipo + "y N más").
    La numeracion de filas: fila 1 = encabezado, primera data = fila 2.
    Asume que df tiene columnas canonicas y indice entero 0-based.
    """
    errores = []

    # 1. Campos vacios (tras strip)
    for col in COLUMNAS_PERMITIDAS:
        serie = df[col].astype(str).str.strip()
        vacios = serie[serie == ""]
        if len(vacios) > 0:
            posiciones = vacios.index.tolist()
            fila_ejemplos = [str(pos + 2) for pos in posiciones[:5]]
            msg = f"Fila {', '.join(fila_ejemplos)}: campo vacío en columna {col}"
            if len(vacios) > 5:
                msg += f" y {len(vacios) - 5} más"
            errores.append(msg)

    # 2. Fecha: formato AAAA-MM-DD Y fecha real
    serie_fecha = df["fecha_compra"].astype(str).str.strip()
    formato_invalido = serie_fecha[~serie_fecha.str.match(PATRON_FECHA)]
    if len(formato_invalido) > 0:
        posiciones = formato_invalido.index.tolist()
        fila_ejemplos = [str(pos + 2) for pos in posiciones[:5]]
        msg = f"Fila {', '.join(fila_ejemplos)}: fecha inválida en columna fecha_compra (formato esperado: AAAA-MM-DD)"
        if len(formato_invalido) > 5:
            msg += f" y {len(formato_invalido) - 5} más"
        errores.append(msg)

    mask_formato_ok = serie_fecha.str.match(PATRON_FECHA)
    if mask_formato_ok.any():
        fechas_ok = serie_fecha[mask_formato_ok]
        aaaa = fechas_ok.str[:4].astype(int)
        mm = fechas_ok.str[5:7].astype(int)
        dd = fechas_ok.str[8:10].astype(int)
        es_real = pd.Series(
            [ _validar_fecha_es_fecha_real(a, m, d) for a, m, d in zip(aaaa, mm, dd) ],
            index=fechas_ok.index
        )
        fechas_invalidas = fechas_ok[~es_real]
        if len(fechas_invalidas) > 0:
            posiciones = fechas_invalidas.index.tolist()
            fila_ejemplos = [str(pos + 2) for pos in posiciones[:5]]
            msg = f"Fila {', '.join(fila_ejemplos)}: fecha inválida en columna fecha_compra (fecha no existe en el calendario)"
            if len(fechas_invalidas) > 5:
                msg += f" y {len(fechas_invalidas) - 5} más"
            errores.append(msg)

    # 3. Monto: solo numeros con punto decimal opcional, finitos
    serie_monto = df["monto"].astype(str).str.strip()
    formato_invalido = serie_monto[~serie_monto.str.match(PATRON_MONTO)]
    if len(formato_invalido) > 0:
        posiciones = formato_invalido.index.tolist()
        fila_ejemplos = [str(pos + 2) for pos in posiciones[:5]]
        msg = f"Fila {', '.join(fila_ejemplos)}: monto inválido en columna monto (debe ser un número)"
        if len(formato_invalido) > 5:
            msg += f" y {len(formato_invalido) - 5} más"
        errores.append(msg)

    mask_formato_ok = serie_monto.str.match(PATRON_MONTO)
    if mask_formato_ok.any():
        montos_ok = serie_monto[mask_formato_ok].astype(float)
        no_finitos = montos_ok[~np.isfinite(montos_ok)]
        if len(no_finitos) > 0:
            posiciones = no_finitos.index.tolist()
            fila_ejemplos = [str(pos + 2) for pos in posiciones[:5]]
            msg = f"Fila {', '.join(fila_ejemplos)}: monto inválido en columna monto (debe ser un número finito)"
            if len(no_finitos) > 5:
                msg += f" y {len(no_finitos) - 5} más"
            errores.append(msg)

    return errores


def _convertir_a_tipos_nativos(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """
    Convierte el DataFrame validado a lista de diccionarios con tipos nativos de Python.
    - id_cliente: str (strip)
    - fecha_compra: str "AAAA-MM-DD" (strip, ya validado)
    - monto: float
    - producto: str (strip)
    """
    df_limpio = df.copy()
    df_limpio["id_cliente"] = df_limpio["id_cliente"].astype(str).str.strip()
    df_limpio["fecha_compra"] = df_limpio["fecha_compra"].astype(str).str.strip()
    df_limpio["monto"] = df_limpio["monto"].astype(str).str.strip().astype(float)
    df_limpio["producto"] = df_limpio["producto"].astype(str).str.strip()

    registros = df_limpio[COLUMNAS_PERMITIDAS].to_dict(orient="records")

    for reg in registros:
        reg["id_cliente"] = str(reg["id_cliente"])
        reg["fecha_compra"] = str(reg["fecha_compra"])
        reg["monto"] = float(reg["monto"])
        reg["producto"] = str(reg["producto"])

    return registros


def procesar_csv(
    nombre_archivo: str,
    contenido: bytes,
    carpeta: Optional[Union[str, Path]] = None
) -> Dict[str, int]:
    """
    Funcion principal: valida y procesa un archivo CSV de ventas.

    Args:
        nombre_archivo: Nombre original del archivo (para validar extension).
        contenido: Bytes del archivo.
        carpeta: Carpeta donde guardar (opcional). Si None, usa backend/datos/.

    Returns:
        Diccionario con {"filas": N, "clientes_unicos": M}

    Raises:
        ErrorValidacionCSV: Si cualquier validacion falla (mensaje en español, sin detalles internos).
        ErrorRepositorio: Si hay error al guardar (se propaga desde el repositorio).
    """
    # 1. Validaciones basicas (fallo rapido, sin tocar pandas)
    _validar_tamano(contenido)
    _validar_extension(nombre_archivo)
    _validar_no_vacio(contenido)

    # 2. Decodificar
    texto_csv = _decodificar_contenido(contenido)

    # 3. Validar estructura con modulo csv (ANTES de pandas)
    encabezado_original, encabezado_normalizado = _validar_estructura_csv(texto_csv)

    # 4. Leer con pandas (estructura ya validada)
    df = _leer_csv_pandas(texto_csv)

    # Verificar que pandas leyo el mismo numero de filas
    # (la validacion estructural ya conto las filas validas)

    # 5. Renombrar columnas al orden canonico
    df = _validar_y_normalizar_columnas(df, encabezado_original)

    # 6. Validar valores (vectorizado)
    errores_valores = _validar_valores_vectorizado(df)
    if errores_valores:
        raise ErrorValidacionCSV("; ".join(errores_valores))

    # 7. Convertir a tipos nativos
    registros = _convertir_a_tipos_nativos(df)

    # 8. Guardar via repositorio (SOLO si todo valido)
    guardar_ventas(registros, carpeta=carpeta)

    # 9. Resumen
    clientes_unicos = len(set(r["id_cliente"] for r in registros))
    return {"filas": len(registros), "clientes_unicos": clientes_unicos}
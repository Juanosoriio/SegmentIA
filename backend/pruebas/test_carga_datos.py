"""
Pruebas para el servicio de carga y validacion de CSV (carga_datos.py).

Todas las pruebas usan tmp_path de pytest para NO tocar backend/datos/ real.
"""

import time
from pathlib import Path
import pytest

from servicios.carga_datos import procesar_csv, ErrorValidacionCSV
from repositorio.repositorio_datos import leer_ventas, ErrorRepositorio


# --- Helpers para crear CSV de prueba ---

def _csv_bytes(texto: str) -> bytes:
    return texto.encode("utf-8")


def _csv_con_bom(texto: str) -> bytes:
    return b"\xef\xbb\xbf" + texto.encode("utf-8")


# --- Pruebas CP-01 a CP-04 y casos base ---

def test_cp01_csv_valido(tmp_path: Path):
    """CP-01: CSV valido devuelve resumen correcto y guarda datos."""
    csv_valido = """id_cliente,fecha_compra,monto,producto
C001,2026-01-15,15000.00,pan_frances
C002,2026-01-16,8500.50,croissant
C001,2026-01-20,12000.00,torta_chocolate
"""
    res = procesar_csv("ventas.csv", _csv_bytes(csv_valido), carpeta=tmp_path)
    assert res == {"filas": 3, "clientes_unicos": 2}

    ventas = leer_ventas(carpeta=tmp_path)
    assert len(ventas) == 3
    assert ventas[0]["id_cliente"] == "C001"
    assert isinstance(ventas[0]["monto"], float)


def test_cp02_extension_no_csv(tmp_path: Path):
    """CP-02: Archivo .txt rechazado."""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.txt", _csv_bytes("id,fecha,monto,prod\nC001,2026-01-01,1000,pan"), carpeta=tmp_path)
    assert "formato .csv" in str(exc.value).lower()


def test_cp03_falta_columna_monto(tmp_path: Path):
    """CP-03: Falta la columna monto -> error nombra 'monto'."""
    csv_sin_monto = """id_cliente,fecha_compra,producto
C001,2026-01-15,pan
"""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_sin_monto), carpeta=tmp_path)
    assert "monto" in str(exc.value).lower()


def test_cp04_columna_correo_rechazado_nada_guardado(tmp_path: Path):
    """CP-04: Columna 'correo' -> rechazado, mensaje anonimizados, NADA guardado."""
    csv_con_correo = """id_cliente,fecha_compra,monto,producto,correo
C001,2026-01-15,15000.00,pan_frances,cliente@email.com
"""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_con_correo), carpeta=tmp_path)

    msg = str(exc.value).lower()
    assert "anonimizad" in msg or "anonimizado" in msg

    assert not (tmp_path / "ventas.json").exists()
    temporales = list(tmp_path.glob(".tmp_*.json"))
    assert len(temporales) == 0


# --- Pruebas adicionales de validaciones basicas ---

def test_archivo_vacio(tmp_path: Path):
    """Archivo vacio (0 bytes) -> 'El archivo no contiene datos'."""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", b"", carpeta=tmp_path)
    assert "no contiene datos" in str(exc.value).lower()


def test_solo_encabezado(tmp_path: Path):
    """Solo encabezado sin filas de datos -> 'El archivo no contiene datos'."""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes("id_cliente,fecha_compra,monto,producto\n"), carpeta=tmp_path)
    assert "no contiene datos" in str(exc.value).lower()


def test_mas_de_5mb(tmp_path: Path):
    """Archivo > 5 MB rechazado."""
    contenido_grande = b"x" * (5 * 1024 * 1024 + 1)
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", contenido_grande, carpeta=tmp_path)
    assert "5 mb" in str(exc.value).lower() or "tama" in str(exc.value).lower()


# --- Pruebas de validacion de valores ---

def test_fecha_invalida_formato(tmp_path: Path):
    """Fecha con formato invalido (2026-1-5) -> error con fila y columna."""
    csv_fecha_mal = """id_cliente,fecha_compra,monto,producto
C001,2026-1-5,15000.00,pan
"""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_fecha_mal), carpeta=tmp_path)
    msg = str(exc.value).lower()
    assert "fila 2" in msg
    assert "fecha" in msg
    assert "invalida" in msg or "inválida" in msg


def test_fecha_inexistente_2026_02_30(tmp_path: Path):
    """Fecha inexistente 2026-02-30 -> error."""
    csv_fecha_inex = """id_cliente,fecha_compra,monto,producto
C001,2026-02-30,15000.00,pan
"""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_fecha_inex), carpeta=tmp_path)
    msg = str(exc.value).lower()
    assert "fila 2" in msg
    assert "fecha" in msg
    assert "calendario" in msg or "existe" in msg


def test_monto_con_coma_sin_comillas(tmp_path: Path):
    """Monto con coma SIN comillas '1,5' -> error de numero de campos (la coma crea columna extra)."""
    csv_monto_coma = """id_cliente,fecha_compra,monto,producto
C001,2026-01-15,1,5,pan
"""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_monto_coma), carpeta=tmp_path)
    msg = str(exc.value).lower()
    assert "fila 2" in msg
    assert "campos" in msg  # validacion estructural detecta 5 campos vs 4 esperados


def test_monto_con_coma_entre_comillas(tmp_path: Path):
    """Monto con coma ENTRE COMILLAS '"1,5"' -> se lee como una celda, se rechaza por formato de monto."""
    csv_monto_comillas = '''id_cliente,fecha_compra,monto,producto
C001,2026-01-15,"1,5",pan
'''
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_monto_comillas), carpeta=tmp_path)
    msg = str(exc.value).lower()
    assert "fila 2" in msg
    assert "monto" in msg
    assert "invalido" in msg or "inválido" in msg


def test_producto_con_coma_entre_comillas(tmp_path: Path):
    """Producto con coma entre comillas '"pan, integral"' -> se acepta y guarda tal cual."""
    csv_producto_comillas = '''id_cliente,fecha_compra,monto,producto
C001,2026-01-15,15000.00,"pan, integral"
'''
    res = procesar_csv("ventas.csv", _csv_bytes(csv_producto_comillas), carpeta=tmp_path)
    assert res == {"filas": 1, "clientes_unicos": 1}
    ventas = leer_ventas(carpeta=tmp_path)
    assert ventas[0]["producto"] == "pan, integral"


def test_monto_con_underscore(tmp_path: Path):
    """Monto '1_000' -> error."""
    csv_monto_us = """id_cliente,fecha_compra,monto,producto
C001,2026-01-15,1_000,pan
"""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_monto_us), carpeta=tmp_path)
    msg = str(exc.value).lower()
    assert "fila 2" in msg
    assert "monto" in msg


def test_monto_nan(tmp_path: Path):
    """Monto 'nan' -> error."""
    csv_monto_nan = """id_cliente,fecha_compra,monto,producto
C001,2026-01-15,nan,pan
"""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_monto_nan), carpeta=tmp_path)
    msg = str(exc.value).lower()
    assert "fila 2" in msg
    assert "monto" in msg


def test_campo_vacio(tmp_path: Path):
    """Campo vacio -> error con fila y columna."""
    csv_vacio = """id_cliente,fecha_compra,monto,producto
C001,,15000.00,pan
"""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_vacio), carpeta=tmp_path)
    msg = str(exc.value).lower()
    assert "fila 2" in msg
    assert "vacio" in msg or "vacío" in msg


def test_encabezado_con_mayusculas_y_espacios(tmp_path: Path):
    """Encabezado con mayusculas/espacios -> se normaliza y acepta."""
    csv_mayus = """ ID_CLIENTE , FECHA_COMPRA , MONTO , PRODUCTO 
C001,2026-01-15,15000.00,pan
"""
    res = procesar_csv("ventas.csv", _csv_bytes(csv_mayus), carpeta=tmp_path)
    assert res == {"filas": 1, "clientes_unicos": 1}


def test_csv_con_bom_utf8(tmp_path: Path):
    """CSV con BOM UTF-8 -> se decodifica correctamente."""
    csv_bom = "id_cliente,fecha_compra,monto,producto\nC001,2026-01-15,15000.00,pan\n"
    res = procesar_csv("ventas.csv", _csv_con_bom(csv_bom), carpeta=tmp_path)
    assert res == {"filas": 1, "clientes_unicos": 1}


def test_utf8_invalido_latin1(tmp_path: Path):
    """Bytes en latin-1 (no UTF-8 valido) -> error de codificacion."""
    contenido_latin1 = b"id_cliente,fecha_compra,monto,producto\nC001,2026-01-15,15000.00,pa\xf1\n"
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", contenido_latin1, carpeta=tmp_path)
    assert "codificac" in str(exc.value).lower() or "utf-8" in str(exc.value).lower()


def test_fila_con_mas_campos_que_encabezado(tmp_path: Path):
    """Fila con mas campos que el encabezado -> ErrorValidacionCSV con mensaje de numero de campos."""
    csv_mal = """id_cliente,fecha_compra,monto,producto
C001,2026-01-15,15000.00,pan,extra
"""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_mal), carpeta=tmp_path)
    msg = str(exc.value).lower()
    assert "fila 2" in msg
    assert "campos" in msg
    assert "4" in msg  # encabezado tiene 4
    assert "5" in msg  # fila tiene 5


def test_error_primera_fila_datos_es_fila_2(tmp_path: Path):
    """Error en primera fila de datos se reporta como 'Fila 2'."""
    csv_error = """id_cliente,fecha_compra,monto,producto
C001,fecha_mala,15000.00,pan
"""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_error), carpeta=tmp_path)
    assert "fila 2" in str(exc.value).lower()


# --- Pruebas de integridad y tipos ---

def test_tipos_nativos_guardados_y_leidos(tmp_path: Path):
    """Datos guardados son tipos nativos y se leen de vuelta."""
    csv_valido = """id_cliente,fecha_compra,monto,producto
C001,2026-01-15,15000.00,pan
C002,2026-01-16,8500.50,croissant
"""
    procesar_csv("ventas.csv", _csv_bytes(csv_valido), carpeta=tmp_path)
    ventas = leer_ventas(carpeta=tmp_path)

    for v in ventas:
        assert isinstance(v["id_cliente"], str)
        assert isinstance(v["fecha_compra"], str)
        assert isinstance(v["monto"], float)
        assert isinstance(v["producto"], str)
        assert type(v["monto"]) is float


def test_guardar_valido_luego_invalido_datos_anteriores_intactos(tmp_path: Path):
    """Guardar CSV valido y luego intentar uno invalido: datos anteriores intactos, sin .tmp."""
    csv_valido = """id_cliente,fecha_compra,monto,producto
C001,2026-01-15,15000.00,pan
"""
    csv_invalido = """id_cliente,fecha_compra,monto,producto
C002,fecha_mala,20000.00,torta
"""
    procesar_csv("ventas.csv", _csv_bytes(csv_valido), carpeta=tmp_path)
    ventas_1 = leer_ventas(carpeta=tmp_path)
    assert len(ventas_1) == 1

    with pytest.raises(ErrorValidacionCSV):
        procesar_csv("ventas.csv", _csv_bytes(csv_invalido), carpeta=tmp_path)

    ventas_2 = leer_ventas(carpeta=tmp_path)
    assert len(ventas_2) == 1
    assert ventas_2[0]["id_cliente"] == "C001"

    temporales = list(tmp_path.glob(".tmp_*.json"))
    assert len(temporales) == 0


# --- Pruebas con archivos reales de T04 ---

def test_ventas_sinteticas_real(tmp_path: Path):
    """Archivo real ventas_sinteticas.csv: 1808 filas, 100 clientes unicos."""
    from pathlib import Path
    ruta_datos = Path(__file__).resolve().parents[2] / "datos_ejemplo" / "ventas_sinteticas.csv"
    contenido = ruta_datos.read_bytes()

    inicio = time.perf_counter()
    res = procesar_csv("ventas_sinteticas.csv", contenido, carpeta=tmp_path)
    duracion = time.perf_counter() - inicio

    print(f"\n[REFERENCIA] ventas_sinteticas.csv: {res['filas']} filas, {res['clientes_unicos']} clientes, {duracion:.3f}s")
    assert res["filas"] == 1808
    assert res["clientes_unicos"] == 100


def test_ventas_10000_real(tmp_path: Path):
    """Archivo real ventas_10000.csv: 10000 filas, 499 clientes unicos. Imprime tiempo."""
    from pathlib import Path
    ruta_datos = Path(__file__).resolve().parents[2] / "datos_ejemplo" / "ventas_10000.csv"
    contenido = ruta_datos.read_bytes()

    inicio = time.perf_counter()
    res = procesar_csv("ventas_10000.csv", contenido, carpeta=tmp_path)
    duracion = time.perf_counter() - inicio

    print(f"\n[REFERENCIA] ventas_10000.csv: {res['filas']} filas, {res['clientes_unicos']} clientes, {duracion:.3f}s")
    assert res["filas"] == 10000
    assert res["clientes_unicos"] == 499


# --- Pruebas de columnas duplicadas ---

def test_fila_c001_x_5_campos_rechazada(tmp_path: Path):
    """Fila C001,X,2026-01-15,15000.00,pan bajo 4 columnas -> rechazada por número de campos."""
    csv_mal = """id_cliente,fecha_compra,monto,producto
C001,X,2026-01-15,15000.00,pan
"""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_mal), carpeta=tmp_path)
    msg = str(exc.value).lower()
    assert "fila 2" in msg
    assert "campos" in msg


def test_columnas_duplicadas(tmp_path: Path):
    """Columnas duplicadas tras normalizar -> error claro con 'duplicad'."""
    csv_dup = """id_cliente,fecha_compra,monto,producto,id_cliente
C001,2026-01-15,15000.00,pan
"""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_dup), carpeta=tmp_path)
    msg = str(exc.value).lower()
    assert "duplicad" in msg


# --- Pruebas de columnas extra + faltantes en mismo mensaje ---

def test_columnas_extra_y_faltantes_mismo_mensaje(tmp_path: Path):
    """Columnas extra (correo) y faltantes (monto) -> mensaje con ambos."""
    csv_mixto = """id_cliente,fecha_compra,producto,correo
C001,2026-01-15,pan,cliente@email.com
"""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_mixto), carpeta=tmp_path)
    msg = str(exc.value).lower()
    assert "anonimizad" in msg  # prioridad
    assert "monto" in msg  # faltante incluido


# --- NUEVAS PRUEBAS ESPECIFICAS ---

def test_valor_na_en_producto_se_acepta_como_texto(tmp_path: Path):
    """Valor 'NA' en producto se acepta como texto y NO se trata como vacio."""
    csv_na = """id_cliente,fecha_compra,monto,producto
C001,2026-01-15,15000.00,NA
"""
    res = procesar_csv("ventas.csv", _csv_bytes(csv_na), carpeta=tmp_path)
    assert res == {"filas": 1, "clientes_unicos": 1}
    ventas = leer_ventas(carpeta=tmp_path)
    assert ventas[0]["producto"] == "NA"


def test_linea_en_blanco_intermedia_error(tmp_path: Path):
    """Linea en blanco intermedia da error 'línea vacía'."""
    csv_linea_vacia = """id_cliente,fecha_compra,monto,producto
C001,2026-01-15,15000.00,pan

C002,2026-01-16,20000.00,torta
"""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_linea_vacia), carpeta=tmp_path)
    msg = str(exc.value).lower()
    assert "fila" in msg
    assert "línea vacía" in msg


def test_saltos_linea_al_final_no_error(tmp_path: Path):
    """Saltos de linea al final del archivo NO dan error (se ignoran)."""
    csv_final_nl = """id_cliente,fecha_compra,monto,producto
C001,2026-01-15,15000.00,pan


"""
    res = procesar_csv("ventas.csv", _csv_bytes(csv_final_nl), carpeta=tmp_path)
    assert res == {"filas": 1, "clientes_unicos": 1}


def test_mensajes_con_tildes_se_verifican(tmp_path: Path):
    """Los mensajes de error contienen tildes reales (inválida, número, codificación, etc.)."""
    # Fecha inválida
    csv_fecha = """id_cliente,fecha_compra,monto,producto
C001,2026-1-5,15000.00,pan
"""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_fecha), carpeta=tmp_path)
    msg = str(exc.value)
    # Verificar que el mensaje tiene la tilde real
    assert "inválida" in msg  # tilde real

    # Monto inválido
    csv_monto = """id_cliente,fecha_compra,monto,producto
C001,2026-01-15,1_000,pan
"""
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", _csv_bytes(csv_monto), carpeta=tmp_path)
    msg = str(exc.value)
    assert "número" in msg  # tilde real

    # Codificación
    latin1 = b"id_cliente,fecha_compra,monto,producto\nC001,2026-01-15,15000.00,pa\xf1\n"
    with pytest.raises(ErrorValidacionCSV) as exc:
        procesar_csv("ventas.csv", latin1, carpeta=tmp_path)
    msg = str(exc.value)
    assert "codificación" in msg  # tilde real
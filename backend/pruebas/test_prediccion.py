"""
Pruebas para el servicio de prediccion (prediccion.py) - TANDAS 1 y 2.

Tanda 1: variables de entrenamiento, ventana de 30 dias, fuga de datos y errores.
Tanda 2: salida del servicio (CP-07), todos los clientes, reproducibilidad, tipos y CSV reales.
Todas las pruebas usan datos en memoria o tmp_path; ninguna toca backend/datos/ real.
"""

import copy
import json
import time
from pathlib import Path

import pandas as pd
import pytest

from repositorio.repositorio_datos import leer_ventas
from servicios.carga_datos import procesar_csv
from servicios.prediccion import (
    ErrorPrediccion,
    predecir_recompra,
    _calcular_variables_prediccion,  # se prueba directo: variables de TODOS los clientes
    _calcular_variables_y_etiqueta,  # se prueba directo a proposito: es el nucleo del entrenamiento
)

# Corte de entrenamiento de los ejemplos: fecha de corte 2026-03-31 menos 30 dias.
CORTE_ENTRENAMIENTO = pd.Timestamp("2026-03-01")

# Mensajes EXACTOS que ve el usuario (con tildes). Se escriben literales a proposito
# para detectar cualquier cambio de texto.
MSG_SIN_VENTAS = "No hay ventas para predecir."
MSG_SIN_HISTORIAL = (
    "No hay historial anterior a los últimos 30 días para estimar la probabilidad de recompra. "
    "Cargue un archivo cuyo historial cubra más de 30 días."
)
MSG_POCOS_CLIENTES = (
    "Hay muy pocos clientes con historial anterior a los últimos 30 días para estimar la probabilidad de recompra: "
    "se necesitan al menos 10. Cargue más datos."
)
MSG_SIN_DIFERENCIA = (
    "Los datos no muestran suficiente diferencia entre los clientes que volvieron a comprar y los que no: "
    "se necesitan al menos 2 de cada tipo. Cargue más datos o un periodo con más variación."
)


# --- Ayudas para crear ventas de prueba ---

def _venta(id_cliente, fecha, monto=1000.0, producto="pan"):
    return {"id_cliente": id_cliente, "fecha_compra": fecha, "monto": monto, "producto": producto}


def _clientes_con_una_compra(cantidad, fecha):
    """Clientes C001..C0NN con una sola compra cada uno en la fecha indicada."""
    return [_venta(f"C{i:03d}", fecha) for i in range(1, cantidad + 1)]


def _ventas_base():
    """
    Fecha de corte (maxima) = 2026-03-31; corte de entrenamiento = 2026-03-01.
    C001: 2026-01-10 (100.0) y 2026-02-20 (50.0) -> historial, sin recompra
    C002: 2026-02-01 (200.0) y 2026-03-01 (80.0) -> compra EXACTA en el corte = recompra
    C003: 2026-01-15 (300.0) y 2026-02-28 (70.0) -> un dia antes del corte = sin recompra
    C004: 2026-01-05 (500.0) y 2026-03-31 (60.0) -> recompra (y fija la fecha de corte)
    C005: 2026-03-15 (90.0) -> solo dentro de la ventana: sin historial anterior
    """
    return [
        _venta("C001", "2026-01-10", 100.0),
        _venta("C001", "2026-02-20", 50.0),
        _venta("C002", "2026-02-01", 200.0),
        _venta("C002", "2026-03-01", 80.0),
        _venta("C003", "2026-01-15", 300.0),
        _venta("C003", "2026-02-28", 70.0),
        _venta("C004", "2026-01-05", 500.0),
        _venta("C004", "2026-03-31", 60.0),
        _venta("C005", "2026-03-15", 90.0),
    ]


def _mensaje_de_error(ventas):
    """Ejecuta la prediccion esperando un ErrorPrediccion y devuelve su mensaje."""
    with pytest.raises(ErrorPrediccion) as exc:
        predecir_recompra(ventas)
    return str(exc.value)


# --- Variables de entrenamiento y ventana de 30 dias ---

def test_variables_y_etiqueta_de_entrenamiento():
    """Variables solo con compras anteriores al corte; cliente sin historial no entra."""
    X, y = _calcular_variables_y_etiqueta(_ventas_base(), CORTE_ENTRENAMIENTO)
    assert list(X.index) == ["C001", "C002", "C003", "C004"]
    assert list(X.columns) == ["recencia", "frecuencia", "monto_total"]
    esperado = {
        "C001": (9, 2, 150.0),
        "C002": (28, 1, 200.0),
        "C003": (1, 2, 370.0),
        "C004": (55, 1, 500.0),
    }
    for id_cliente, (recencia, frecuencia, monto_total) in esperado.items():
        assert X.loc[id_cliente, "recencia"] == recencia
        assert X.loc[id_cliente, "frecuencia"] == frecuencia
        assert X.loc[id_cliente, "monto_total"] == monto_total
    assert list(y.index) == ["C001", "C002", "C003", "C004"]
    assert list(y) == [0, 1, 0, 1]
    assert "C005" not in X.index


def test_compra_exactamente_en_corte_cuenta_como_recompra():
    """Una compra con fecha IGUAL al corte de entrenamiento es recompra (etiqueta 1)."""
    ventas = [_venta("C001", "2026-02-01"), _venta("C001", "2026-03-01")]
    X, y = _calcular_variables_y_etiqueta(ventas, CORTE_ENTRENAMIENTO)
    assert list(y) == [1]
    # La compra del 2026-03-01 no entra a las variables (no es anterior al corte).
    assert X.loc["C001", "recencia"] == 28
    assert X.loc["C001", "frecuencia"] == 1
    assert X.loc["C001", "monto_total"] == 1000.0


def test_compra_un_dia_antes_del_corte_no_es_recompra():
    """Una compra un dia ANTES del corte no es recompra (etiqueta 0) y cuenta en las variables."""
    ventas = [_venta("C001", "2026-02-01"), _venta("C001", "2026-02-28")]
    X, y = _calcular_variables_y_etiqueta(ventas, CORTE_ENTRENAMIENTO)
    assert list(y) == [0]
    assert X.loc["C001", "recencia"] == 1
    assert X.loc["C001", "frecuencia"] == 2
    assert X.loc["C001", "monto_total"] == 2000.0


def test_fuga_compra_intermedia_no_cambia_variables_de_entrenamiento():
    """Una compra entre el corte de entrenamiento y el corte puede cambiar la etiqueta, nunca las variables."""
    ventas = _ventas_base()
    X1, y1 = _calcular_variables_y_etiqueta(ventas, CORTE_ENTRENAMIENTO)
    ventas_con_extra = ventas + [_venta("C003", "2026-03-10", 999.0)]
    X2, y2 = _calcular_variables_y_etiqueta(ventas_con_extra, CORTE_ENTRENAMIENTO)
    pd.testing.assert_frame_equal(X1, X2)
    assert list(y1) == [0, 1, 0, 1]
    assert list(y2) == [0, 1, 1, 1]


# --- Errores (mensajes exactos y orden de validacion) ---

def test_error_ventas_vacias():
    assert _mensaje_de_error([]) == MSG_SIN_VENTAS


def test_error_sin_historial_anterior():
    """
    Todas las compras caen dentro de los ultimos 30 dias (C003 justo en el corte de
    entrenamiento, que no es historial). Tambien faltarian clientes y clases:
    el primer error en el orden es el de falta de historial.
    """
    ventas = [
        _venta("C001", "2026-03-31"),
        _venta("C002", "2026-03-20"),
        _venta("C003", "2026-03-01"),
    ]
    assert _mensaje_de_error(ventas) == MSG_SIN_HISTORIAL


def test_error_pocos_clientes_antes_que_falta_de_clases():
    """
    3 clientes de entrenamiento, todos sin recompra: faltan clientes Y faltan clases.
    Manda el error de pocos clientes.
    """
    ventas = _clientes_con_una_compra(3, "2026-02-01") + [_venta("C004", "2026-03-31")]
    assert _mensaje_de_error(ventas) == MSG_POCOS_CLIENTES


def test_error_con_9_clientes_de_entrenamiento():
    """9 clientes (2 con recompra y 7 sin ella): el minimo es 10, asi que falla por pocos clientes."""
    ventas = _clientes_con_una_compra(9, "2026-02-01") + [
        _venta("C001", "2026-03-31"),
        _venta("C002", "2026-03-31"),
    ]
    assert _mensaje_de_error(ventas) == MSG_POCOS_CLIENTES


def test_error_sin_clientes_que_recompraron():
    """10 clientes de entrenamiento, ninguno recompro (C011 solo compra en la ventana)."""
    ventas = _clientes_con_una_compra(10, "2026-02-01") + [_venta("C011", "2026-03-31")]
    assert _mensaje_de_error(ventas) == MSG_SIN_DIFERENCIA


def test_error_con_un_solo_cliente_que_recompro():
    """10 clientes de entrenamiento, solo 1 con recompra: el minimo por resultado es 2."""
    ventas = _clientes_con_una_compra(10, "2026-02-01") + [_venta("C001", "2026-03-31")]
    assert _mensaje_de_error(ventas) == MSG_SIN_DIFERENCIA


def test_limite_exacto_10_clientes_y_2_con_recompra_no_da_error():
    """Justo en los minimos (10 clientes; 2 con recompra y 8 sin ella) la prediccion funciona."""
    ventas = _clientes_con_una_compra(10, "2026-02-01") + [
        _venta("C001", "2026-03-31"),
        _venta("C002", "2026-03-31"),
    ]
    resultado = predecir_recompra(ventas)
    assert resultado["clientes_entrenamiento"] == 10
    assert len(resultado["predicciones"]) == 10
    assert resultado["fecha_corte"] == "2026-03-31"
    assert resultado["fecha_corte_entrenamiento"] == "2026-03-01"


# =====================================================================
# TANDA 2: salida del servicio, CP-07, reproducibilidad y archivos reales
# =====================================================================

AVISO_ESPERADO = (
    "Esta probabilidad es una estimación y puede ser errónea. "
    "No garantiza que el cliente vuelva a comprar."
)


def _ventas_modelo():
    """
    12 clientes. Corte = 2026-03-31; corte de entrenamiento = 2026-03-01.
    C001..C010: una compra de historial el 2026-02-i (monto 100*i), i = 1..10 -> 10 clientes de entrenamiento.
    C001 (2026-03-31), C002 (2026-03-10) y C003 (2026-03-15): recompra -> 3 positivos y 7 negativos.
    C011 (2026-03-20) y C012 (2026-03-25): una sola compra, dentro de la ventana -> sin historial anterior.
    """
    ventas = [_venta(f"C{i:03d}", f"2026-02-{i:02d}", 100.0 * i) for i in range(1, 11)]
    ventas += [
        _venta("C001", "2026-03-31", 50.0),
        _venta("C002", "2026-03-10", 50.0),
        _venta("C003", "2026-03-15", 50.0),
        _venta("C011", "2026-03-20", 70.0),
        _venta("C012", "2026-03-25", 80.0),
    ]
    return ventas


def _cargar_ventas_csv(nombre_archivo, tmp_path):
    """Carga un CSV de datos_ejemplo con procesar_csv en una carpeta temporal y lo lee del repositorio."""
    ruta = Path(__file__).resolve().parent.parent.parent / "datos_ejemplo" / nombre_archivo
    procesar_csv(nombre_archivo, ruta.read_bytes(), carpeta=tmp_path)
    return leer_ventas(carpeta=tmp_path)


def test_cp07_probabilidades_entre_0_y_1_y_aviso_exacto():
    resultado = predecir_recompra(_ventas_modelo())
    assert resultado["aviso"] == AVISO_ESPERADO
    assert len(resultado["predicciones"]) > 0
    for p in resultado["predicciones"]:
        assert 0.0 <= p["probabilidad_recompra"] <= 1.0


def test_todos_los_clientes_reciben_probabilidad_ordenados_por_id():
    """Incluye C011 y C012 (una sola compra dentro de la ventana). La entrada llega al reves."""
    ventas = _ventas_modelo()
    resultado = predecir_recompra(list(reversed(ventas)))
    ids = [p["id_cliente"] for p in resultado["predicciones"]]
    assert ids == [f"C{i:03d}" for i in range(1, 13)]
    assert resultado["clientes_entrenamiento"] == 10
    assert resultado["fecha_corte"] == "2026-03-31"
    assert resultado["fecha_corte_entrenamiento"] == "2026-03-01"
    # El orden de las ventas de entrada no cambia el resultado.
    assert resultado == predecir_recompra(ventas)


def test_variables_de_prediccion_usan_ultima_compra_y_todas_las_compras():
    """Recencia = dias desde la ULTIMA compra; frecuencia y monto cuentan TODAS las compras."""
    ventas = [
        _venta("C001", "2026-01-01", 100.0),
        _venta("C001", "2026-03-01", 200.0),
        _venta("C001", "2026-03-21", 300.0),
        _venta("C002", "2026-02-10", 50.0),
        _venta("C002", "2026-03-31", 25.0),
        _venta("C003", "2026-03-11", 10.0),
    ]
    X = _calcular_variables_prediccion(ventas, pd.Timestamp("2026-03-31"))
    assert list(X.index) == ["C001", "C002", "C003"]
    esperado = {
        "C001": (10, 3, 600.0),
        "C002": (0, 2, 75.0),
        "C003": (20, 1, 10.0),
    }
    for id_cliente, (recencia, frecuencia, monto_total) in esperado.items():
        assert X.loc[id_cliente, "recencia"] == recencia
        assert X.loc[id_cliente, "frecuencia"] == frecuencia
        assert X.loc[id_cliente, "monto_total"] == monto_total


def test_reproducible_dos_llamadas_iguales():
    ventas = _ventas_modelo()
    assert predecir_recompra(ventas) == predecir_recompra(ventas)


def test_claves_y_tipos_nativos_exactos():
    resultado = predecir_recompra(_ventas_modelo())
    assert set(resultado.keys()) == {
        "fecha_corte",
        "fecha_corte_entrenamiento",
        "clientes_entrenamiento",
        "aviso",
        "predicciones",
    }
    assert type(resultado["fecha_corte"]) is str
    assert type(resultado["fecha_corte_entrenamiento"]) is str
    assert type(resultado["clientes_entrenamiento"]) is int
    assert type(resultado["aviso"]) is str
    assert type(resultado["predicciones"]) is list
    for p in resultado["predicciones"]:
        assert set(p.keys()) == {"id_cliente", "probabilidad_recompra"}
        assert type(p["id_cliente"]) is str
        assert type(p["probabilidad_recompra"]) is float
        assert p["probabilidad_recompra"] == round(p["probabilidad_recompra"], 4)
    json.dumps(resultado)  # debe poder convertirse a JSON sin fallar


def test_la_entrada_no_se_modifica():
    ventas = _ventas_modelo()
    copia = copy.deepcopy(ventas)
    predecir_recompra(ventas)
    assert ventas == copia


def test_csv_sintetico_100_clientes(tmp_path):
    ventas = _cargar_ventas_csv("ventas_sinteticas.csv", tmp_path)
    resultado = predecir_recompra(ventas)
    assert resultado["clientes_entrenamiento"] == 99
    assert len(resultado["predicciones"]) == 100
    assert [p["id_cliente"] for p in resultado["predicciones"]] == sorted({v["id_cliente"] for v in ventas})
    assert resultado["fecha_corte"] == "2026-11-28"
    assert resultado["fecha_corte_entrenamiento"] == "2026-10-29"
    assert resultado["aviso"] == AVISO_ESPERADO
    for p in resultado["predicciones"]:
        assert 0.0 <= p["probabilidad_recompra"] <= 1.0


def test_csv_10000_filas_prediccion_rapida(tmp_path):
    ventas = _cargar_ventas_csv("ventas_10000.csv", tmp_path)
    inicio = time.perf_counter()
    resultado = predecir_recompra(ventas)
    duracion = time.perf_counter() - inicio
    assert duracion < 10.0  # RNF-01 (solo la prediccion)
    assert resultado["clientes_entrenamiento"] == 482
    assert len(resultado["predicciones"]) == 499
    assert [p["id_cliente"] for p in resultado["predicciones"]] == sorted({v["id_cliente"] for v in ventas})
    assert resultado["fecha_corte"] == "2026-11-28"
    assert resultado["fecha_corte_entrenamiento"] == "2026-10-29"
    for p in resultado["predicciones"]:
        assert 0.0 <= p["probabilidad_recompra"] <= 1.0
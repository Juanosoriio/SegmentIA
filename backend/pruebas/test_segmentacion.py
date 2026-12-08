"""
Pruebas para el servicio de segmentacion (segmentacion.py).

Todas las pruebas usan datos en memoria; ninguna toca backend/datos/ real.
"""

import pytest
import copy
import json
import math
import time
from pathlib import Path

from servicios.segmentacion import segmentar_clientes, ErrorSegmentacion
from servicios.carga_datos import procesar_csv
from repositorio.repositorio_datos import leer_ventas


# --- Helper para crear ventas de prueba ---

def _venta(id_cliente, fecha, monto=1000.0, producto="pan"):
    return {"id_cliente": id_cliente, "fecha_compra": fecha, "monto": monto, "producto": producto}


# --- Pruebas de validacion ---

def test_ventas_vacias():
    """Lista vacia de ventas -> error 'No hay ventas para segmentar'."""
    with pytest.raises(ErrorSegmentacion) as exc:
        segmentar_clientes([], 3)
    msg = str(exc.value)
    assert "No hay ventas para segmentar" in msg


def test_cp06_k_mayor_que_clientes():
    """2 clientes distintos con k=3 -> error de menos clientes que segmentos."""
    ventas = [_venta("C001", "2026-01-10"), _venta("C002", "2026-01-11")]
    with pytest.raises(ErrorSegmentacion) as exc:
        segmentar_clientes(ventas, 3)
    msg = str(exc.value)
    assert "Hay menos clientes que segmentos" in msg
    assert "valor de k menor" in msg


@pytest.mark.parametrize("k", [0, 1, 7, -1])
def test_k_fuera_de_rango(k):
    """k fuera de 2..6 -> error 'entre 2 y 6'."""
    ventas = [_venta(f"C{i:03d}", "2026-01-10") for i in range(10)]
    with pytest.raises(ErrorSegmentacion) as exc:
        segmentar_clientes(ventas, k)
    msg = str(exc.value)
    assert "entre 2 y 6" in msg


@pytest.mark.parametrize("k", [3.0, "3", None, True])
def test_k_no_entero(k):
    """k no entero (incluye bool) -> error 'entre 2 y 6'."""
    ventas = [_venta(f"C{i:03d}", "2026-01-10") for i in range(10)]
    with pytest.raises(ErrorSegmentacion) as exc:
        segmentar_clientes(ventas, k)
    msg = str(exc.value)
    assert "entre 2 y 6" in msg


def test_orden_validaciones():
    """Ventas vacias primero; rango antes que k > clientes."""
    with pytest.raises(ErrorSegmentacion) as exc:
        segmentar_clientes([], 1)
    msg = str(exc.value)
    assert "No hay ventas para segmentar" in msg

    ventas = [_venta("C001", "2026-01-10"), _venta("C002", "2026-01-11"), _venta("C003", "2026-01-12")]
    with pytest.raises(ErrorSegmentacion) as exc:
        segmentar_clientes(ventas, 7)
    msg = str(exc.value)
    assert "entre 2 y 6" in msg
    assert "menos clientes" not in msg


def test_valores_identicos():
    """5 clientes identicos, k=2 -> 'No hay suficiente variación'."""
    ventas = [_venta(f"C{i:03d}", "2026-01-10", monto=1000.0) for i in range(5)]
    with pytest.raises(ErrorSegmentacion) as exc:
        segmentar_clientes(ventas, 2)
    msg = str(exc.value)
    assert "No hay suficiente variación" in msg


def test_menos_puntos_distintos_que_k():
    """6 clientes con solo 2 puntos distintos, k=3 -> 'No hay suficiente variación'."""
    ventas = (
        [_venta(f"A{i}", "2026-01-10", monto=1000.0) for i in range(3)]
        + [_venta(f"B{i}", "2026-01-10", monto=5000.0) for i in range(3)]
    )
    with pytest.raises(ErrorSegmentacion) as exc:
        segmentar_clientes(ventas, 3)
    msg = str(exc.value)
    assert "No hay suficiente variación" in msg


# --- Helper para datos de prueba con 3 grupos bien separados ---

def _ventas_tres_grupos():
    """15 clientes en 3 grupos bien separados. Fecha de corte: 2026-03-31."""
    ventas = []
    for i in range(5):
        # Frecuentes: 10 compras, una por día del 2026-03-22 al 2026-03-31, monto 20000 + 100*i
        for dia in range(22, 32):
            ventas.append(_venta(f"F{i}", f"2026-03-{dia:02d}", monto=20000.0 + 100 * i))
        # Ocasionales: 3 compras, monto 8000 + 100*i
        for fecha in ("2026-03-05", "2026-03-12", "2026-03-20"):
            ventas.append(_venta(f"O{i}", fecha, monto=8000.0 + 100 * i))
        # En riesgo: 2 compras, monto 5000 + 100*i
        for fecha in ("2026-01-05", "2026-01-12"):
            ventas.append(_venta(f"R{i}", fecha, monto=5000.0 + 100 * i))
    return ventas


# --- Pruebas de segmentación con 3 grupos ---

def test_cp05_k3_tres_segmentos_y_suma():
    """CP05: k=3 produce 3 segmentos, 15 clientes, suma correcta, orden por recencia media."""
    resultado = segmentar_clientes(_ventas_tres_grupos(), 3)

    assert len(resultado["resumen"]) == 3
    assert len(resultado["clientes"]) == 15

    suma_cantidades = sum(r["cantidad_clientes"] for r in resultado["resumen"])
    assert suma_cantidades == 15

    nombres = [r["nombre"] for r in resultado["resumen"]]
    assert nombres == ["Frecuentes", "Ocasionales", "En riesgo"]

    for r in resultado["resumen"]:
        assert r["cantidad_clientes"] == 5

    assert resultado["k"] == 3
    assert resultado["fecha_corte"] == "2026-03-31"


def test_asignacion_correcta_por_grupo():
    """Cada cliente cae en el segmento correcto según su prefijo (F/O/R). Un solo segmento por cliente."""
    resultado = segmentar_clientes(_ventas_tres_grupos(), 3)

    for c in resultado["clientes"]:
        idc = c["id_cliente"]
        if idc.startswith("F"):
            assert c["segmento"] == "Frecuentes"
        elif idc.startswith("O"):
            assert c["segmento"] == "Ocasionales"
        elif idc.startswith("R"):
            assert c["segmento"] == "En riesgo"

    # Cada id_cliente aparece una sola vez
    ids = [c["id_cliente"] for c in resultado["clientes"]]
    assert len(ids) == len(set(ids)) == 15


def test_variables_calculadas_a_mano():
    """Valores exactos de recencia, frecuencia y montos para F0, O0, R0 y resúmenes por segmento."""
    resultado = segmentar_clientes(_ventas_tres_grupos(), 3)

    clientes = {c["id_cliente"]: c for c in resultado["clientes"]}

    # F0: 10 compras del 22 al 31 marzo, monto 20000 + 0*100 = 20000 c/u -> total 200000
    f0 = clientes["F0"]
    assert f0["recencia"] == 0
    assert f0["frecuencia"] == 10
    assert f0["monto_total"] == 200000.0

    # O0: 3 compras (5, 12, 20 marzo), monto 8000 c/u -> total 24000, recencia = 31-20 = 11
    o0 = clientes["O0"]
    assert o0["recencia"] == 11
    assert o0["frecuencia"] == 3
    assert o0["monto_total"] == 24000.0

    # R0: 2 compras (5 y 12 enero), monto 5000 c/u -> total 10000, recencia = 31 marzo - 12 enero = 78
    r0 = clientes["R0"]
    assert r0["recencia"] == 78
    assert r0["frecuencia"] == 2
    assert r0["monto_total"] == 10000.0

    resumen = {r["nombre"]: r for r in resultado["resumen"]}

    # Frecuentes: 5 clientes, cada uno freq=10, recencia=0, monto_total=200000+201000+202000+203000+204000 = 1010000
    fr = resumen["Frecuentes"]
    assert fr["frecuencia_media"] == 10.0
    assert fr["recencia_media"] == 0.0
    assert fr["monto_total"] == 1010000.0
    assert fr["monto_promedio"] == 202000.0

    # Ocasionales: 5 clientes, freq=3, recencia=11, montos: 24000+24300+24600+24900+25200 = 123000
    oc = resumen["Ocasionales"]
    assert oc["frecuencia_media"] == 3.0
    assert oc["recencia_media"] == 11.0
    assert oc["monto_total"] == 123000.0
    assert oc["monto_promedio"] == 24600.0

    # En riesgo: 5 clientes, freq=2, recencia=78, montos: 10000+10200+10400+10600+10800 = 52000
    er = resumen["En riesgo"]
    assert er["frecuencia_media"] == 2.0
    assert er["recencia_media"] == 78.0
    assert er["monto_total"] == 52000.0
    assert er["monto_promedio"] == 10400.0


def test_textos_de_segmentos_k3():
    """Descripciones y acciones sugeridas no vacías; textos específicos para Frecuentes y En riesgo."""
    resultado = segmentar_clientes(_ventas_tres_grupos(), 3)

    resumen = {r["nombre"]: r for r in resultado["resumen"]}

    # Frecuentes
    fr = resumen["Frecuentes"]
    assert fr["descripcion"] and fr["accion_sugerida"]
    assert fr["accion_sugerida"] == (
        "Mantener la buena atención y reconocer su fidelidad con un agradecimiento o un beneficio por continuidad."
    )

    # En riesgo
    er = resumen["En riesgo"]
    assert er["descripcion"] and er["accion_sugerida"]
    assert er["accion_sugerida"].startswith("Contactarlos de forma respetuosa")

    # Ocasionales también tiene textos
    oc = resumen["Ocasionales"]
    assert oc["descripcion"] and oc["accion_sugerida"]


def test_reproducibilidad():
    """Dos llamadas con los mismos datos producen resultados idénticos (dict equality)."""
    r1 = segmentar_clientes(_ventas_tres_grupos(), 3)
    r2 = segmentar_clientes(_ventas_tres_grupos(), 3)
    assert r1 == r2


# --- Pruebas de límites, tipos y entrada intacta ---

def _verificar_tipos_nativos(valor):
    """Recorre el resultado y exige tipos nativos EXACTOS (str, int, float), sin NaN ni infinito."""
    if isinstance(valor, dict):
        for clave, val in valor.items():
            assert type(clave) is str
            _verificar_tipos_nativos(val)
    elif isinstance(valor, list):
        for item in valor:
            _verificar_tipos_nativos(item)
    else:
        assert type(valor) in (str, int, float)
        if type(valor) is float:
            assert math.isfinite(valor)


@pytest.mark.parametrize("k", [2, 6])
def test_k_limites(k):
    """Límites k=2 y k=6: resumen con k segmentos, nombres 'Segmento 1'..'Segmento k', 15 clientes."""
    resultado = segmentar_clientes(_ventas_tres_grupos(), k)

    assert len(resultado["resumen"]) == k
    assert resultado["k"] == k

    nombres = [r["nombre"] for r in resultado["resumen"]]
    assert nombres == [f"Segmento {i}" for i in range(1, k + 1)]

    suma_cantidades = sum(r["cantidad_clientes"] for r in resultado["resumen"])
    assert suma_cantidades == 15
    assert len(resultado["clientes"]) == 15

    for r in resultado["resumen"]:
        assert r["cantidad_clientes"] >= 1

    assert set(c["segmento"] for c in resultado["clientes"]) == set(nombres)

    for r in resultado["resumen"]:
        assert r["descripcion"] and r["accion_sugerida"]


def test_tipos_nativos_y_claves_exactas():
    """Tipos nativos exactos, claves exactas, JSON serializable sin pérdidas."""
    for k in (2, 3):
        resultado = segmentar_clientes(_ventas_tres_grupos(), k)

        _verificar_tipos_nativos(resultado)

        assert json.loads(json.dumps(resultado, ensure_ascii=False)) == resultado

        assert set(resultado.keys()) == {"fecha_corte", "k", "clientes", "resumen"}

        claves_cliente = {"id_cliente", "recencia", "frecuencia", "monto_total", "segmento"}
        for c in resultado["clientes"]:
            assert set(c.keys()) == claves_cliente

        claves_resumen = {
            "nombre", "descripcion", "cantidad_clientes", "frecuencia_media",
            "monto_promedio", "monto_total", "recencia_media", "accion_sugerida"
        }
        for r in resultado["resumen"]:
            assert set(r.keys()) == claves_resumen


def test_no_modifica_la_entrada():
    """La lista de ventas de entrada no se modifica (ni sus dicts internos)."""
    ventas = _ventas_tres_grupos()
    copia = copy.deepcopy(ventas)
    segmentar_clientes(ventas, 3)
    assert ventas == copia


# --- Pruebas con los CSV sintéticos reales ---

def test_csv_sintetico_100_clientes_k3(tmp_path: Path):
    """Archivo real ventas_sinteticas.csv: 100 clientes, k=3 -> 3 segmentos, 100 clientes."""
    from pathlib import Path
    ruta_datos = Path(__file__).resolve().parents[2] / "datos_ejemplo" / "ventas_sinteticas.csv"
    contenido = ruta_datos.read_bytes()

    procesar_csv("ventas_sinteticas.csv", contenido, carpeta=tmp_path)
    ventas = leer_ventas(carpeta=tmp_path)

    resultado = segmentar_clientes(ventas, 3)

    assert resultado["fecha_corte"] == "2026-11-28"
    assert len(resultado["clientes"]) == 100

    suma_cantidades = sum(r["cantidad_clientes"] for r in resultado["resumen"])
    assert suma_cantidades == 100

    assert len(resultado["resumen"]) == 3
    nombres = {r["nombre"] for r in resultado["resumen"]}
    assert nombres == {"Frecuentes", "Ocasionales", "En riesgo"}

    for r in resultado["resumen"]:
        assert r["cantidad_clientes"] >= 1

    ids = [c["id_cliente"] for c in resultado["clientes"]]
    assert len(ids) == len(set(ids)) == 100
    assert all(c["segmento"] in nombres for c in resultado["clientes"])

    _verificar_tipos_nativos(resultado)
    json.dumps(resultado)

    # Reproducibilidad
    r2 = segmentar_clientes(ventas, 3)
    assert r2 == resultado


def test_csv_10000_filas_segmentacion_rapida(tmp_path: Path):
    """Archivo real ventas_10000.csv: 499 clientes, k=3, tiempo < 10 s (RNF-01)."""
    from pathlib import Path
    ruta_datos = Path(__file__).resolve().parents[2] / "datos_ejemplo" / "ventas_10000.csv"
    contenido = ruta_datos.read_bytes()

    procesar_csv("ventas_10000.csv", contenido, carpeta=tmp_path)
    ventas = leer_ventas(carpeta=tmp_path)

    inicio = time.perf_counter()
    resultado = segmentar_clientes(ventas, 3)
    duracion = time.perf_counter() - inicio

    assert len(resultado["clientes"]) == 499
    suma_cantidades = sum(r["cantidad_clientes"] for r in resultado["resumen"])
    assert suma_cantidades == 499
    assert duracion < 10.0

    print(f"[REFERENCIA] segmentacion 10000 filas, 499 clientes: {duracion:.3f}s")
    for r in resultado["resumen"]:
        print(f"  Segmento: {r['nombre']}, cantidad={r['cantidad_clientes']}, "
              f"recencia_media={r['recencia_media']}, frecuencia_media={r['frecuencia_media']}, "
              f"monto_promedio={r['monto_promedio']}")

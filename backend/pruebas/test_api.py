"""
Pruebas de la API de SegmentIA (main.py y api/rutas.py) - TANDA 1.

Usan el TestClient de FastAPI y una carpeta temporal (tmp_path) inyectada con
dependency_overrides. Ninguna prueba toca backend/datos/ real.
Los mensajes de error de los servicios se comparan contra el texto REAL que
lanza cada servicio; la Tanda 2 fija esos textos literales.
"""

import csv
import io
import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.rutas import get_carpeta_datos
from main import app
from repositorio.repositorio_datos import (
    DatosNoEncontradosError,
    ErrorRepositorio,
    guardar_resultados,
    guardar_ventas,
    leer_resultados,
    leer_ventas,
)
from servicios.carga_datos import ErrorValidacionCSV, procesar_csv
from servicios.prediccion import ErrorPrediccion, predecir_recompra
from servicios.segmentacion import ErrorSegmentacion, segmentar_clientes

CARPETA_DATOS_REAL = Path(__file__).resolve().parent.parent / "datos"
ORIGEN_1 = "http://localhost:5173"
ORIGEN_2 = "http://127.0.0.1:5173"
ORIGEN_NO_PERMITIDO = "http://sitio-ajeno.example.com"
AVISO_ESPERADO = (
    "Esta probabilidad es una estimación y puede ser errónea. "
    "No garantiza que el cliente vuelva a comprar."
)
MENSAJE_500 = (
    "Ocurrió un problema inesperado. Intente de nuevo; "
    "si continúa, revise el archivo cargado."
)
MENSAJE_GENERICO = (
    "Los datos enviados no son válidos. Revise el archivo y vuelva a intentarlo."
)
TERMINOS_TECNICOS = [
    "traceback", "exception", "pydantic", "validation",
    "json", "null", "server", "detail",
]


# ---------------------------------------------------------------------
# Fixtures y ayudas
# ---------------------------------------------------------------------

def _listar_carpeta_real():
    if not CARPETA_DATOS_REAL.exists():
        return []
    return sorted(p.name for p in CARPETA_DATOS_REAL.iterdir())


@pytest.fixture(autouse=True)
def vigilar_carpeta_real():
    """backend/datos/ real debe quedar igual antes y despues de cada prueba."""
    antes = _listar_carpeta_real()
    yield
    assert _listar_carpeta_real() == antes


@pytest.fixture
def carpeta(tmp_path):
    app.dependency_overrides[get_carpeta_datos] = lambda: tmp_path
    yield tmp_path
    app.dependency_overrides.clear()


@pytest.fixture
def cliente(carpeta):
    return TestClient(app, raise_server_exceptions=False)


def _filas_modelo():
    """
    12 clientes. Corte = 2026-03-31; corte de entrenamiento = 2026-03-01.
    C001..C010: una compra el 2026-02-i por 100*i.
    C001 (03-31), C002 (03-10) y C003 (03-15) recompran por 50.
    C011 (03-20, 70) y C012 (03-25, 80) compran una sola vez.
    Total: 15 filas y 12 clientes unicos.
    """
    filas = [(f"C{i:03d}", f"2026-02-{i:02d}", 100.0 * i) for i in range(1, 11)]
    filas += [
        ("C001", "2026-03-31", 50.0),
        ("C002", "2026-03-10", 50.0),
        ("C003", "2026-03-15", 50.0),
        ("C011", "2026-03-20", 70.0),
        ("C012", "2026-03-25", 80.0),
    ]
    return filas


def _csv_modelo():
    lineas = ["id_cliente,fecha_compra,monto,producto"]
    for id_cliente, fecha, monto in _filas_modelo():
        lineas.append(f"{id_cliente},{fecha},{monto:.2f},pan")
    return ("\n".join(lineas) + "\n").encode("utf-8")


def _subir(cliente, contenido, nombre="ventas.csv", cabeceras=None):
    return cliente.post(
        "/api/datos",
        files={"file": (nombre, contenido, "text/csv")},
        headers=cabeceras,
    )


def _cargar_y_analizar(cliente, k=3):
    assert _subir(cliente, _csv_modelo()).status_code == 200
    respuesta = cliente.post("/api/analisis", json={"k": k})
    assert respuesta.status_code == 200
    return respuesta.json()


def _sin_terminos_tecnicos(texto):
    minuscula = texto.lower()
    for termino in TERMINOS_TECNICOS:
        assert termino not in minuscula, f"termino tecnico '{termino}' en: {texto}"


RESULTADO_MANUAL = {
    "fecha_corte": "2026-03-31",
    "fecha_corte_entrenamiento": "2026-03-01",
    "k": 3,
    "clientes_entrenamiento": 10,
    "aviso": AVISO_ESPERADO,
    "resumen": [
        {
            "nombre": "Leales",
            "descripcion": "Compran seguido y gastan más.",
            "cantidad_clientes": 2,
            "frecuencia_media": 3.0,
            "monto_promedio": 150.0,
            "monto_total": 300.0,
            "recencia_media": 1.0,
            "accion_sugerida": "Agradézcales con una promoción especial.",
        },
        {
            "nombre": "Ocasionales, nuevos",
            "descripcion": "Compraron pocas veces.",
            "cantidad_clientes": 1,
            "frecuencia_media": 1.0,
            "monto_promedio": 50.0,
            "monto_total": 50.0,
            "recencia_media": 5.0,
            "accion_sugerida": "Invítelos a volver con un descuento.",
        },
        {
            "nombre": "Reactivación",
            "descripcion": "Hace tiempo que no compran.",
            "cantidad_clientes": 1,
            "frecuencia_media": 1.0,
            "monto_promedio": 30.0,
            "monto_total": 30.0,
            "recencia_media": 40.0,
            "accion_sugerida": "Ofrézcales un incentivo para regresar.",
        },
    ],
    "clientes": [
        {"id_cliente": "C001", "recencia": 0, "frecuencia": 4, "monto_total": 200.0,
         "segmento": "Leales", "probabilidad_recompra": 0.8},
        {"id_cliente": "C002", "recencia": 5, "frecuencia": 1, "monto_total": 50.0,
         "segmento": "Ocasionales, nuevos", "probabilidad_recompra": 0.1235},
        {"id_cliente": "C003", "recencia": 2, "frecuencia": 2, "monto_total": 100.0,
         "segmento": "Leales", "probabilidad_recompra": 1.0},
        {"id_cliente": "C004", "recencia": 40, "frecuencia": 1, "monto_total": 30.0,
         "segmento": "Reactivación", "probabilidad_recompra": 0.0},
    ],
}


# ---------------------------------------------------------------------
# Estructura de la aplicacion
# ---------------------------------------------------------------------

def test_get_carpeta_datos_devuelve_none():
    assert get_carpeta_datos() is None


def test_openapi_sin_parametro_carpeta_y_con_las_4_rutas():
    esquema = app.openapi()
    assert set(esquema["paths"].keys()) == {
        "/api/datos", "/api/analisis", "/api/resultados", "/api/exportar",
    }
    nombres = [
        parametro["name"]
        for ruta in esquema["paths"].values()
        for operacion in ruta.values()
        for parametro in operacion.get("parameters", [])
    ]
    assert "carpeta" not in nombres


# ---------------------------------------------------------------------
# Flujo completo con valores calculados a mano
# ---------------------------------------------------------------------

def test_flujo_completo_cargar_analizar_resultados_exportar(cliente, carpeta):
    carga = _subir(cliente, _csv_modelo())
    assert carga.status_code == 200
    assert carga.json() == {"filas": 15, "clientes_unicos": 12}

    analisis = cliente.post("/api/analisis", json={"k": 3})
    assert analisis.status_code == 200
    cuerpo = analisis.json()
    assert set(cuerpo.keys()) == {
        "fecha_corte", "fecha_corte_entrenamiento", "k",
        "clientes_entrenamiento", "aviso", "resumen", "clientes",
    }
    assert cuerpo["fecha_corte"] == "2026-03-31"
    assert cuerpo["fecha_corte_entrenamiento"] == "2026-03-01"
    assert cuerpo["k"] == 3
    assert cuerpo["clientes_entrenamiento"] == 10
    assert cuerpo["aviso"] == AVISO_ESPERADO
    assert [c["id_cliente"] for c in cuerpo["clientes"]] == [
        f"C{i:03d}" for i in range(1, 13)
    ]

    # (recencia en dias desde la ULTIMA compra hasta 2026-03-31, frecuencia, monto total)
    esperado = {
        "C001": (0, 2, 150.0),
        "C002": (21, 2, 250.0),
        "C003": (16, 2, 350.0),
        "C004": (55, 1, 400.0),
        "C005": (54, 1, 500.0),
        "C006": (53, 1, 600.0),
        "C007": (52, 1, 700.0),
        "C008": (51, 1, 800.0),
        "C009": (50, 1, 900.0),
        "C010": (49, 1, 1000.0),
        "C011": (11, 1, 70.0),
        "C012": (6, 1, 80.0),
    }
    for c in cuerpo["clientes"]:
        recencia, frecuencia, monto_total = esperado[c["id_cliente"]]
        assert c["recencia"] == recencia
        assert c["frecuencia"] == frecuencia
        assert c["monto_total"] == monto_total
        assert 0.0 <= c["probabilidad_recompra"] <= 1.0

    nombres = {r["nombre"] for r in cuerpo["resumen"]}
    assert len(cuerpo["resumen"]) == 3
    assert sum(r["cantidad_clientes"] for r in cuerpo["resumen"]) == 12
    assert round(sum(r["monto_total"] for r in cuerpo["resumen"]), 2) == 5800.0
    assert {c["segmento"] for c in cuerpo["clientes"]} <= nombres

    # GET /api/resultados devuelve el mismo cuerpo, y es lo que quedo guardado.
    resultados = cliente.get("/api/resultados")
    assert resultados.status_code == 200
    assert resultados.json() == cuerpo
    assert leer_resultados(carpeta=carpeta) == cuerpo

    # La exportacion coincide fila por fila con los resultados.
    exportacion = cliente.get("/api/exportar")
    assert exportacion.status_code == 200
    filas = list(csv.reader(io.StringIO(exportacion.content.decode("utf-8"))))
    assert filas[0] == ["id_cliente", "segmento", "probabilidad_recompra"]
    assert len(filas) == 13
    assert filas[1:] == [
        [c["id_cliente"], c["segmento"], str(c["probabilidad_recompra"])]
        for c in cuerpo["clientes"]
    ]


@pytest.mark.parametrize("k", [2, 6])
def test_analisis_acepta_k_2_y_k_6(cliente, k):
    resultado = _cargar_y_analizar(cliente, k)
    assert resultado["k"] == k
    assert len(resultado["resumen"]) == k


# ---------------------------------------------------------------------
# Errores de k (el mensaje es el REAL del servicio de segmentacion)
# ---------------------------------------------------------------------

@pytest.mark.parametrize("k_invalido", [1, 7, 99, "3", 3.5, True, None])
def test_k_invalido_devuelve_400_con_el_mensaje_del_servicio(cliente, carpeta, k_invalido):
    assert _subir(cliente, _csv_modelo()).status_code == 200
    ventas = leer_ventas(carpeta=carpeta)
    with pytest.raises(ErrorSegmentacion) as esperado:
        segmentar_clientes(ventas, k_invalido)
    respuesta = cliente.post("/api/analisis", json={"k": k_invalido})
    assert respuesta.status_code == 400
    assert respuesta.json() == {"detalle": str(esperado.value)}
    _sin_terminos_tecnicos(respuesta.json()["detalle"])
    with pytest.raises(DatosNoEncontradosError):
        leer_resultados(carpeta=carpeta)


# ---------------------------------------------------------------------
# Errores 409, 404, 405 y cuerpos invalidos (textos literales)
# ---------------------------------------------------------------------

def test_analisis_sin_ventas_devuelve_409(cliente):
    respuesta = cliente.post("/api/analisis", json={"k": 3})
    assert respuesta.status_code == 409
    assert respuesta.json() == {
        "detalle": "No hay ventas cargadas. Primero cargue un archivo CSV."
    }


@pytest.mark.parametrize("ruta", ["/api/resultados", "/api/exportar"])
def test_resultados_y_exportar_sin_analisis_devuelven_409(cliente, ruta):
    respuesta = cliente.get(ruta)
    assert respuesta.status_code == 409
    assert respuesta.json() == {
        "detalle": (
            "No hay resultados de análisis. "
            "Ejecute el análisis para ver y descargar los resultados."
        )
    }


def test_ruta_inexistente_404_y_metodo_no_permitido_405(cliente):
    inexistente = cliente.get("/api/noexiste")
    assert inexistente.status_code == 404
    assert inexistente.json() == {"detalle": "No se encontró la página solicitada."}
    for metodo, ruta in [
        ("GET", "/api/datos"),
        ("GET", "/api/analisis"),
        ("POST", "/api/resultados"),
        ("DELETE", "/api/exportar"),
    ]:
        respuesta = cliente.request(metodo, ruta)
        assert respuesta.status_code == 405, (metodo, ruta)
        assert respuesta.json() == {"detalle": "Esta acción no está permitida."}


def test_cuerpos_invalidos_de_analisis(cliente):
    vacio = cliente.post("/api/analisis", json={})
    assert vacio.status_code == 400
    assert vacio.json() == {"detalle": "Indique cuántos segmentos desea."}

    sin_cuerpo = cliente.post("/api/analisis")
    assert sin_cuerpo.status_code == 400
    assert sin_cuerpo.json() == {"detalle": MENSAJE_GENERICO}

    no_objeto = cliente.post("/api/analisis", json=[1, 2, 3])
    assert no_objeto.status_code == 400
    assert no_objeto.json() == {"detalle": MENSAJE_GENERICO}


def test_carga_sin_archivo_devuelve_400(cliente):
    respuesta = cliente.post("/api/datos")
    assert respuesta.status_code == 400
    assert respuesta.json() == {
        "detalle": "No se recibió ningún archivo. Seleccione un archivo CSV."
    }


def test_carga_con_archivo_sin_nombre_devuelve_400(cliente):
    respuesta = cliente.post(
        "/api/datos", files={"file": ("", _csv_modelo(), "text/csv")}
    )
    assert respuesta.status_code == 400
    assert respuesta.json() == {
        "detalle": "No se recibió ningún archivo. Seleccione un archivo CSV."
    }


# ---------------------------------------------------------------------
# Cargas fallidas y exitosas frente a lo ya guardado
# ---------------------------------------------------------------------

@pytest.mark.parametrize(
    "nombre, contenido",
    [("ventas.csv", b""), ("ventas.txt", _csv_modelo())],
)
def test_carga_invalida_devuelve_400_y_no_borra_nada(cliente, carpeta, nombre, contenido):
    primero = _cargar_y_analizar(cliente, 3)
    ventas_antes = leer_ventas(carpeta=carpeta)
    respuesta = _subir(cliente, contenido, nombre)
    assert respuesta.status_code == 400
    assert list(respuesta.json().keys()) == ["detalle"]
    assert respuesta.json()["detalle"]
    _sin_terminos_tecnicos(respuesta.json()["detalle"])
    assert leer_ventas(carpeta=carpeta) == ventas_antes
    assert cliente.get("/api/resultados").json() == primero


def test_carga_exitosa_invalida_los_resultados_anteriores(cliente, carpeta):
    _cargar_y_analizar(cliente, 3)
    assert (carpeta / "resultados.json").exists()
    assert _subir(cliente, _csv_modelo()).status_code == 200
    assert not (carpeta / "resultados.json").exists()
    assert len(leer_ventas(carpeta=carpeta)) == 15
    assert cliente.get("/api/resultados").status_code == 409
    assert cliente.get("/api/exportar").status_code == 409


def test_analisis_fallido_no_sobrescribe_resultados(cliente, carpeta):
    primero = _cargar_y_analizar(cliente, 3)
    guardado = leer_resultados(carpeta=carpeta)
    fallido = cliente.post("/api/analisis", json={"k": 99})
    assert fallido.status_code == 400
    assert cliente.get("/api/resultados").json() == primero
    assert leer_resultados(carpeta=carpeta) == guardado


def test_error_de_prediccion_devuelve_400_y_no_sobrescribe(cliente, carpeta):
    primero = _cargar_y_analizar(cliente, 3)
    # 4 clientes con una compra en marzo: segmentan, pero no hay historial anterior.
    ventas_pequenas = [
        {"id_cliente": f"P{i}", "fecha_compra": f"2026-03-0{i}", "monto": 10.0, "producto": "pan"}
        for i in range(1, 5)
    ]
    guardar_ventas(ventas_pequenas, carpeta=carpeta)
    segmentar_clientes(ventas_pequenas, 2)  # no debe fallar
    with pytest.raises(ErrorPrediccion) as esperado:
        predecir_recompra(ventas_pequenas)
    respuesta = cliente.post("/api/analisis", json={"k": 2})
    assert respuesta.status_code == 400
    assert respuesta.json() == {"detalle": str(esperado.value)}
    assert cliente.get("/api/resultados").json() == primero


def test_archivo_mayor_de_5_mb_devuelve_400(cliente, carpeta):
    contenido = b"x" * (5 * 1024 * 1024 + 1)
    with pytest.raises(ErrorValidacionCSV) as esperado:
        procesar_csv("ventas.csv", contenido, carpeta=carpeta)
    respuesta = _subir(cliente, contenido)
    assert respuesta.status_code == 400
    assert respuesta.json() == {"detalle": str(esperado.value)}
    with pytest.raises(DatosNoEncontradosError):
        leer_ventas(carpeta=carpeta)


# ---------------------------------------------------------------------
# Exportacion con contenido exacto
# ---------------------------------------------------------------------

def test_exportar_contenido_exacto_con_resultados_conocidos(cliente, carpeta):
    guardar_resultados(RESULTADO_MANUAL, carpeta=carpeta)
    resultados = cliente.get("/api/resultados")
    assert resultados.status_code == 200
    assert resultados.json() == RESULTADO_MANUAL

    exportacion = cliente.get("/api/exportar")
    esperado = (
        "id_cliente,segmento,probabilidad_recompra\r\n"
        "C001,Leales,0.8\r\n"
        'C002,"Ocasionales, nuevos",0.1235\r\n'
        "C003,Leales,1.0\r\n"
        "C004,Reactivación,0.0\r\n"
    )
    assert exportacion.status_code == 200
    assert exportacion.content == esperado.encode("utf-8")
    assert exportacion.headers["content-type"] == "text/csv; charset=utf-8"
    assert (
        exportacion.headers["content-disposition"]
        == 'attachment; filename="resultados_segmentia.csv"'
    )


# ---------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------

@pytest.mark.parametrize("origen", [ORIGEN_1, ORIGEN_2])
def test_cors_origen_permitido(cliente, origen):
    respuesta = cliente.get("/api/resultados", headers={"Origin": origen})
    assert respuesta.status_code == 409
    assert respuesta.headers["access-control-allow-origin"] == origen
    assert "access-control-allow-credentials" not in respuesta.headers


def test_cors_origen_no_permitido(cliente):
    respuesta = cliente.get("/api/resultados", headers={"Origin": ORIGEN_NO_PERMITIDO})
    assert respuesta.status_code == 409
    assert "access-control-allow-origin" not in respuesta.headers




# =====================================================================
# TANDA 2: textos literales de error (tomados del codigo real de los servicios)
# =====================================================================

MENSAJE_K = "El n\u00famero de segmentos k debe estar entre 2 y 6."
MENSAJE_K_GRANDE = (
    "Hay menos clientes que segmentos. Ingrese m\u00e1s datos o un valor de k menor."
)
MENSAJE_SIN_HISTORIAL = (
    "No hay historial anterior a los \u00faltimos 30 d\u00edas para estimar la "
    "probabilidad de recompra. Cargue un archivo cuyo historial cubra m\u00e1s de 30 d\u00edas."
)
MENSAJE_COLUMNAS_EXTRA = (
    "El archivo contiene columnas no permitidas. Solo se admiten datos "
    "anonimizados con las columnas: id_cliente, fecha_compra, monto, producto"
)
CABECERA_CSV = "id_cliente,fecha_compra,monto,producto\n"

# Cada caso: (nombre del archivo, contenido en bytes, mensaje literal esperado)
CASOS_CSV_INVALIDOS = [
    pytest.param(
        "v.csv",
        "id_cliente,fecha_compra,monto\nC001,2026-03-01,10.00\n".encode("utf-8"),
        "Faltan las columnas requeridas: producto",
        id="falta_producto",
    ),
    pytest.param(
        "v.csv",
        "id_cliente,fecha_compra,monto,producto,correo\nC001,2026-03-01,10.00,pan,a@b.com\n".encode("utf-8"),
        MENSAJE_COLUMNAS_EXTRA,
        id="columna_extra_correo",
    ),
    pytest.param(
        "v.csv",
        "id_cliente,fecha_compra,monto,correo\nC001,2026-03-01,10.00,a@b.com\n".encode("utf-8"),
        MENSAJE_COLUMNAS_EXTRA + "; Faltan las columnas requeridas: producto",
        id="falta_y_extra",
    ),
    pytest.param(
        "v.csv",
        (CABECERA_CSV + "C001,2026-03-01,abc,pan\n").encode("utf-8"),
        "Fila 2: monto inv\u00e1lido en columna monto (debe ser un n\u00famero)",
        id="monto_texto",
    ),
    pytest.param(
        "v.csv",
        (CABECERA_CSV + "C001,2026-13-45,10.00,pan\n").encode("utf-8"),
        "Fila 2: fecha inv\u00e1lida en columna fecha_compra (fecha no existe en el calendario)",
        id="fecha_invalida",
    ),
    pytest.param(
        "v.csv",
        (CABECERA_CSV + ",2026-03-01,10.00,pan\n").encode("utf-8"),
        "Fila 2: campo vac\u00edo en columna id_cliente",
        id="id_vacio",
    ),
    pytest.param(
        "v.csv",
        (CABECERA_CSV + "C001,2026-03-01,10.00,\n").encode("utf-8"),
        "Fila 2: campo vac\u00edo en columna producto",
        id="producto_vacio",
    ),
    pytest.param(
        "v.csv",
        b"\xff\xfe\x00bad",
        "El archivo no tiene codificaci\u00f3n UTF-8 v\u00e1lida",
        id="no_utf8",
    ),
    pytest.param(
        "v.txt",
        (CABECERA_CSV + "C001,2026-03-01,10.00,pan\n").encode("utf-8"),
        "El archivo debe tener formato .csv",
        id="extension_txt",
    ),
    pytest.param(
        "v.csv",
        b"",
        "El archivo no contiene datos",
        id="archivo_vacio",
    ),
    pytest.param(
        "v.csv",
        b"x" * (5 * 1024 * 1024 + 1),
        "El archivo supera el tama\u00f1o m\u00e1ximo de 5 MB",
        id="mayor_de_5_mb",
    ),
]


@pytest.mark.parametrize("k_invalido", [1, 7, 99, "3", 3.5, True, None])
def test_k_invalido_mensaje_literal(cliente, k_invalido):
    # Con ventas cargadas, un k invalido debe devolver el texto exacto del servicio.
    assert _subir(cliente, _csv_modelo()).status_code == 200
    respuesta = cliente.post("/api/analisis", json={"k": k_invalido})
    assert respuesta.status_code == 400
    assert respuesta.json() == {"detalle": MENSAJE_K}


def test_k_mayor_que_los_clientes_mensaje_literal(cliente):
    # Solo 2 clientes unicos y k=3: el servicio de segmentacion lo rechaza.
    contenido = (
        CABECERA_CSV + "C001,2026-03-01,10.00,pan\nC002,2026-03-02,20.00,pan\n"
    ).encode("utf-8")
    assert _subir(cliente, contenido).status_code == 200
    respuesta = cliente.post("/api/analisis", json={"k": 3})
    assert respuesta.status_code == 400
    assert respuesta.json() == {"detalle": MENSAJE_K_GRANDE}


def test_error_de_prediccion_mensaje_literal_y_sin_resultados(cliente, carpeta):
    # 4 clientes con una sola compra en marzo: segmentan con k=2, pero no hay historial anterior.
    ventas_pequenas = [
        {"id_cliente": f"P{i}", "fecha_compra": f"2026-03-0{i}", "monto": 10.0, "producto": "pan"}
        for i in range(1, 5)
    ]
    guardar_ventas(ventas_pequenas, carpeta=carpeta)
    respuesta = cliente.post("/api/analisis", json={"k": 2})
    assert respuesta.status_code == 400
    assert respuesta.json() == {"detalle": MENSAJE_SIN_HISTORIAL}
    # No debe haberse guardado ningun resultado.
    with pytest.raises(DatosNoEncontradosError):
        leer_resultados(carpeta=carpeta)


@pytest.mark.parametrize("nombre, contenido, mensaje", CASOS_CSV_INVALIDOS)
def test_carga_invalida_mensaje_literal_y_no_guarda_nada(cliente, carpeta, nombre, contenido, mensaje):
    respuesta = _subir(cliente, contenido, nombre)
    assert respuesta.status_code == 400
    assert respuesta.json() == {"detalle": mensaje}
    # El mensaje no repite datos del archivo (por ejemplo el correo).
    assert "a@b.com" not in respuesta.text
    # Una carga invalida no guarda ventas ni resultados.
    with pytest.raises(DatosNoEncontradosError):
        leer_ventas(carpeta=carpeta)
    with pytest.raises(DatosNoEncontradosError):
        leer_resultados(carpeta=carpeta)


# =====================================================================
# Pruebas restauradas (CORS preflight y errores 500)
# =====================================================================

def test_cors_preflight_permitido_y_no_permitido(cliente):
    cabeceras = {
        "Origin": ORIGEN_1,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    }
    permitido = cliente.options("/api/analisis", headers=cabeceras)
    assert permitido.status_code == 200
    assert permitido.headers["access-control-allow-origin"] == ORIGEN_1
    assert "POST" in permitido.headers["access-control-allow-methods"]
    assert "content-type" in permitido.headers["access-control-allow-headers"].lower()

    cabeceras["Origin"] = ORIGEN_NO_PERMITIDO
    rechazado = cliente.options("/api/analisis", headers=cabeceras)
    assert rechazado.status_code == 400
    assert "access-control-allow-origin" not in rechazado.headers


def test_error_inesperado_devuelve_500_generico_con_cors_y_log_limpio(
    cliente, carpeta, monkeypatch, caplog
):
    assert _subir(cliente, _csv_modelo()).status_code == 200

    def segmentar_roto(ventas, k):
        raise ValueError("dato secreto del cliente C001")

    monkeypatch.setattr("api.rutas.segmentar_clientes", segmentar_roto)
    with caplog.at_level(logging.INFO, logger="segmentia"):
        respuesta = cliente.post(
            "/api/analisis", json={"k": 3}, headers={"Origin": ORIGEN_1}
        )
    assert respuesta.status_code == 500
    assert respuesta.json() == {"detalle": MENSAJE_500}
    assert respuesta.headers["access-control-allow-origin"] == ORIGEN_1
    texto = respuesta.text.lower()
    for prohibido in ["secreto", "c001", "valueerror", "traceback"]:
        assert prohibido not in texto

    registros = [r for r in caplog.records if r.name == "segmentia"]
    assert len(registros) == 1
    mensaje = registros[0].getMessage()
    assert "/api/analisis" in mensaje
    assert "ValueError" in mensaje
    assert "secreto" not in mensaje
    assert "C001" not in mensaje
    assert registros[0].exc_info is None


def test_error_de_repositorio_devuelve_500_generico_con_cors(
    cliente, carpeta, monkeypatch, caplog
):
    def borrar_roto(carpeta=None):
        raise ErrorRepositorio("ruta interna secreta")

    monkeypatch.setattr("api.rutas.borrar_resultados", borrar_roto)
    with caplog.at_level(logging.INFO, logger="segmentia"):
        respuesta = _subir(cliente, _csv_modelo(), cabeceras={"Origin": ORIGEN_1})
    assert respuesta.status_code == 500
    assert respuesta.json() == {"detalle": MENSAJE_500}
    assert respuesta.headers["access-control-allow-origin"] == ORIGEN_1
    assert "secreta" not in respuesta.text.lower()

    registros = [r for r in caplog.records if r.name == "segmentia"]
    assert len(registros) == 1
    mensaje = registros[0].getMessage()
    assert "/api/datos" in mensaje
    assert "ErrorRepositorio" in mensaje
    assert "secreta" not in mensaje
    assert "C001" not in mensaje
    # Riesgo residual conocido: las ventas ya se habian guardado.
    assert len(leer_ventas(carpeta=carpeta)) == 15


def test_mensajes_de_error_sin_terminos_tecnicos(cliente):
    respuestas = [
        cliente.get("/api/noexiste"),
        cliente.delete("/api/datos"),
        cliente.post("/api/analisis", json={}),
        cliente.post("/api/analisis"),
        cliente.post("/api/datos"),
        cliente.post("/api/analisis", json={"k": 3}),
        cliente.get("/api/resultados"),
        cliente.get("/api/exportar"),
        _subir(cliente, b""),
    ]
    for respuesta in respuestas:
        assert respuesta.status_code in (400, 404, 405, 409)
        cuerpo = respuesta.json()
        assert list(cuerpo.keys()) == ["detalle"]
        _sin_terminos_tecnicos(cuerpo["detalle"])

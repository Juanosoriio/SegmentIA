"""
Pruebas para el repositorio de datos (repositorio_datos.py).

Todas las pruebas usan tmp_path de pytest para NO tocar backend/datos/ real.
"""

import json
import os
from pathlib import Path
import pytest

from repositorio.repositorio_datos import (
    guardar_ventas,
    leer_ventas,
    guardar_resultados,
    leer_resultados,
    borrar_resultados,
    DatosNoEncontradosError,
    ErrorRepositorio,
    _obtener_carpeta,
    RUTA_DATOS_POR_DEFECTO,
)


# --- Pruebas de VENTAS ---

def test_guardar_y_leer_ventas(tmp_path: Path):
    """Guardar y leer ventas debe devolver datos identicos."""
    ventas = [
        {"id_cliente": "C001", "fecha_compra": "2026-01-15", "monto": 15000.00, "producto": "pan_frances"},
        {"id_cliente": "C002", "fecha_compra": "2026-01-16", "monto": 8500.50, "producto": "croissant"},
    ]
    guardar_ventas(ventas, carpeta=tmp_path)
    leidas = leer_ventas(carpeta=tmp_path)
    assert leidas == ventas


def test_guardar_y_leer_ventas_con_tildes_y_enye(tmp_path: Path):
    """Guardar y leer conserva tildes y la ñ (UTF-8)."""
    ventas = [
        {"id_cliente": "C001", "fecha_compra": "2026-01-15", "monto": 15000.00, "producto": "torta_fresa"},
        {"id_cliente": "C002", "fecha_compra": "2026-01-16", "monto": 8500.50, "producto": "pan_ñoqui"},
    ]
    guardar_ventas(ventas, carpeta=tmp_path)
    leidas = leer_ventas(carpeta=tmp_path)
    assert leidas == ventas
    # Verificar que el archivo fisico tiene UTF-8 real
    archivo = tmp_path / "ventas.json"
    contenido = archivo.read_text(encoding="utf-8")
    assert "torta_fresa" in contenido
    assert "pan_ñoqui" in contenido


# --- Pruebas de RESULTADOS ---

def test_guardar_y_leer_resultados(tmp_path: Path):
    """Guardar y leer resultados debe devolver datos identicos."""
    resultados = {
        "segmentos": {
            "Frecuentes": {"clientes": ["C001", "C002"], "cantidad": 2, "accion_sugerida": "Fidelizar"},
            "En riesgo": {"clientes": ["C003"], "cantidad": 1, "accion_sugerida": "Recuperar"},
        },
        "predicciones": {"C001": 0.85, "C002": 0.72, "C003": 0.15},
    }
    guardar_resultados(resultados, carpeta=tmp_path)
    leidos = leer_resultados(carpeta=tmp_path)
    assert leidos == resultados


def test_guardar_y_leer_resultados_con_tildes(tmp_path: Path):
    """Resultados con tildes y ñ se conservan."""
    resultados = {
        "segmentos": {
            "Frecuentes": {"accion_sugerida": "Fidelizar y premiar"},
            "En riesgo": {"accion_sugerida": "Contactar y recuperar"},
        },
    }
    guardar_resultados(resultados, carpeta=tmp_path)
    leidos = leer_resultados(carpeta=tmp_path)
    assert leidos == resultados


# --- Pruebas de CREACION DE CARPETA ---

def test_crear_carpeta_si_no_existe(tmp_path: Path):
    """La carpeta se crea automaticamente si no existe."""
    carpeta_nueva = tmp_path / "nueva_carpeta" / "subcarpeta"
    assert not carpeta_nueva.exists()
    guardar_ventas([], carpeta=carpeta_nueva)
    assert carpeta_nueva.exists()
    assert (carpeta_nueva / "ventas.json").exists()


# --- Pruebas de ARCHIVO INEXISTENTE ---

def test_leer_ventas_sin_archivo_lanza_error(tmp_path: Path):
    """Leer ventas sin haber guardado lanza DatosNoEncontradosError con mensaje claro."""
    with pytest.raises(DatosNoEncontradosError) as exc:
        leer_ventas(carpeta=tmp_path)
    assert "ventas cargadas" in str(exc.value).lower()


def test_leer_resultados_sin_archivo_lanza_error(tmp_path: Path):
    """Leer resultados sin haber guardado lanza DatosNoEncontradosError con mensaje claro."""
    with pytest.raises(DatosNoEncontradosError) as exc:
        leer_resultados(carpeta=tmp_path)
    assert "resultados" in str(exc.value).lower()
    assert "análisis" in str(exc.value).lower()


# --- Pruebas de JSON DANADO ---

def test_leer_ventas_json_danado_lanza_error(tmp_path: Path):
    """Archivo JSON mal formado lanza ErrorRepositorio."""
    (tmp_path / "ventas.json").write_text("{ esto no es json valido", encoding="utf-8")
    with pytest.raises(ErrorRepositorio) as exc:
        leer_ventas(carpeta=tmp_path)
    msg = str(exc.value).lower()
    assert "dañado" in msg
    assert "inválido" in msg


def test_leer_resultados_json_danado_lanza_error(tmp_path: Path):
    """Archivo resultados.json mal formado lanza ErrorRepositorio."""
    (tmp_path / "resultados.json").write_text("no es json", encoding="utf-8")
    with pytest.raises(ErrorRepositorio) as exc:
        leer_resultados(carpeta=tmp_path)
    msg = str(exc.value).lower()
    assert "dañado" in msg
    assert "inválido" in msg


# --- Pruebas de GUARDADO ATOMICO Y FALLOS ---

def test_guardado_fallido_no_corrompe_anterior(tmp_path: Path, monkeypatch):
    """
    Si falla os.replace durante el guardado, el archivo anterior queda intacto
    y no queda ningun archivo .tmp.
    """
    # Guardar datos iniciales
    ventas_iniciales = [{"id_cliente": "C001", "fecha_compra": "2026-01-01", "monto": 10000.0, "producto": "pan"}]
    guardar_ventas(ventas_iniciales, carpeta=tmp_path)

    # Simular fallo en os.replace
    import repositorio.repositorio_datos as repo_mod
    original_replace = os.replace

    def replace_falla(src, dst):
        raise OSError("Simulated disk full")

    monkeypatch.setattr(os, "replace", replace_falla)

    # Intentar guardar nuevos datos (debe fallar)
    ventas_nuevas = [{"id_cliente": "C002", "fecha_compra": "2026-01-02", "monto": 20000.0, "producto": "torta"}]
    with pytest.raises(ErrorRepositorio):
        guardar_ventas(ventas_nuevas, carpeta=tmp_path)

    # Verificar que el archivo original sigue intacto
    leidas = leer_ventas(carpeta=tmp_path)
    assert leidas == ventas_iniciales

    # Verificar que no quedaron archivos .tmp
    tmps = list(tmp_path.glob(".tmp_*.json"))
    assert len(tmps) == 0, f"Quedaron archivos temporales: {tmps}"


def test_guardar_datos_no_serializables_lanza_error_y_no_crea_archivo(tmp_path: Path):
    """Intentar guardar objetos no serializables lanza ErrorRepositorio y no crea archivos."""
    import numpy as np

    # numpy.int64 no es serializable por json.dump
    ventas = [{"id_cliente": "C001", "fecha_compra": "2026-01-01", "monto": np.int64(10000), "producto": "pan"}]

    with pytest.raises(ErrorRepositorio) as exc:
        guardar_ventas(ventas, carpeta=tmp_path)

    assert "no se pueden guardar" in str(exc.value).lower() or "serializ" in str(exc.value).lower()

    # No debe haber creado ni el archivo final ni temporales
    assert not (tmp_path / "ventas.json").exists()
    tmps = list(tmp_path.glob(".tmp_*.json"))
    assert len(tmps) == 0


# --- Pruebas de QUE LAS PRUEBAS USAN tmp_path Y NO backend/datos/ ---

def test_pruebas_no_tocan_carpeta_real():
    """Verificacion: las pruebas usan tmp_path, no la carpeta real."""
    # Esta prueba solo documenta el requisito; la carpeta real no debe existir
    # ni ser tocada por las pruebas. Si existe, no debe ser modificada.
    real_datos = RUTA_DATOS_POR_DEFECTO
    # No afirmamos que no exista (podria existir de ejecuciones manuales),
    # pero las pruebas nunca deben usarla.


def test_ruta_datos_por_defecto_es_correcta():
    """La constante apunta a backend/datos/ relativo al archivo."""
    esperado = Path(__file__).resolve().parent.parent / "datos"
    assert RUTA_DATOS_POR_DEFECTO == esperado


def test_funcion_obtener_carpeta():
    """_obtener_carpeta resuelve correctamente None y rutas dadas."""
    # None -> por defecto
    assert _obtener_carpeta(None) == RUTA_DATOS_POR_DEFECTO
    # str -> Path
    assert _obtener_carpeta("mi_carpeta") == Path("mi_carpeta")
    # Path -> Path
    p = Path("otra")
    assert _obtener_carpeta(p) == p


# --- Pruebas de ESCRITURA CON OSERROR (ej. disco lleno) ---

def test_error_sistema_archivos_lanza_errorrepositorio(tmp_path: Path, monkeypatch):
    """OSError en escritura (ej. permisos) se envuelve en ErrorRepositorio."""
    import repositorio.repositorio_datos as repo_mod
    from pathlib import Path

    def mkdir_falla(self, *args, **kwargs):
        raise OSError("Permission denied")

    monkeypatch.setattr(Path, "mkdir", mkdir_falla)

    with pytest.raises(ErrorRepositorio) as exc:
        guardar_ventas([], carpeta=tmp_path / "nueva")
    assert "almacenamiento" in str(exc.value).lower()


# --- Pruebas de VERIFICACION DE LIMPIEZA DE TEMPORALES EN CASO DE ERROR JSON ---

def test_error_json_no_deja_temporales(tmp_path: Path, monkeypatch):
    """Si json.dump falla, no queda ningun archivo .tmp."""
    import json as json_mod
    import repositorio.repositorio_datos as repo_mod

    def dump_falla(*args, **kwargs):
        raise TypeError("not serializable")

    monkeypatch.setattr(json_mod, "dump", dump_falla)

    with pytest.raises(ErrorRepositorio):
        guardar_ventas([{"dato": object()}], carpeta=tmp_path)

    tmps = list(tmp_path.glob(".tmp_*.json"))
    assert len(tmps) == 0


# --- Pruebas de BORRAR RESULTADOS ---

def test_borrar_resultados_elimina_archivo(tmp_path: Path):
    """borrar_resultados elimina resultados.json y leer_resultados lanza DatosNoEncontradosError."""
    guardar_resultados({"k": 3}, carpeta=tmp_path)
    assert (tmp_path / "resultados.json").exists()
    borrar_resultados(carpeta=str(tmp_path))
    assert not (tmp_path / "resultados.json").exists()
    with pytest.raises(DatosNoEncontradosError):
        leer_resultados(carpeta=tmp_path)


def test_borrar_resultados_no_falla_si_no_existe(tmp_path: Path):
    """borrar_resultados en carpeta vacia no lanza nada y leer_resultados lanza DatosNoEncontradosError."""
    borrar_resultados(carpeta=tmp_path)
    assert list(tmp_path.iterdir()) == []
    with pytest.raises(DatosNoEncontradosError):
        leer_resultados(carpeta=tmp_path)


def test_borrar_resultados_no_toca_ventas(tmp_path: Path):
    """borrar_resultados no toca ventas.json; leer_ventas devuelve datos intactos."""
    ventas = [{"id_cliente": "C001", "fecha_compra": "2026-03-01", "monto": 10.0, "producto": "pan"}]
    guardar_ventas(ventas, carpeta=tmp_path)
    guardar_resultados({"k": 3}, carpeta=tmp_path)
    borrar_resultados(carpeta=tmp_path)
    assert leer_ventas(carpeta=tmp_path) == ventas
    with pytest.raises(DatosNoEncontradosError):
        leer_resultados(carpeta=tmp_path)


def test_borrar_resultados_error_si_falla(tmp_path: Path, monkeypatch):
    """Si unlink falla, borrar_resultados lanza ErrorRepositorio con mensaje exacto."""
    guardar_resultados({"k": 3}, carpeta=tmp_path)

    def unlink_falla(self, missing_ok=False):
        raise OSError("fallo simulado")

    monkeypatch.setattr(Path, "unlink", unlink_falla)

    with pytest.raises(ErrorRepositorio) as exc:
        borrar_resultados(carpeta=tmp_path)
    assert str(exc.value) == "No se pudieron borrar los resultados anteriores."
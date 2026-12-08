"""
Servicio de segmentacion de clientes para SegmentIA.

Este modulo es responsable de:
- Calcular recencia, frecuencia y monto total por cliente.
- Escalar las variables y aplicar K-Means para agrupar clientes.
- Nombrar cada segmento segun sus promedios y asignarle una accion sugerida.

No accede a archivos ni al repositorio: recibe la lista de ventas ya cargadas
y devuelve el resultado. La API (T09) se encarga de guardarlo.
"""

import json
from typing import Any, Dict, List

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler


# Textos fijos por segmento (k = 3)
TEXTO_FRECUENTES = {
    "descripcion": "Compran con frecuencia y de forma reciente.",
    "accion_sugerida": "Mantener la buena atención y reconocer su fidelidad con un agradecimiento o un beneficio por continuidad.",
}
TEXTO_OCASIONALES = {
    "descripcion": "Compran de vez en cuando.",
    "accion_sugerida": "Conocer qué productos prefieren y darles información útil sobre ellos, sin presionar la compra.",
}
TEXTO_EN_RIESGO = {
    "descripcion": "Hace tiempo que no compran.",
    "accion_sugerida": "Contactarlos de forma respetuosa para saber cómo mejorar su experiencia e invitarlos a volver, sin presión.",
}

ACCION_LEJANO_POCO_FRECUENTE = "Preguntarles de forma respetuosa si siguen interesados, sin presionar la compra."

K_MINIMO = 2
K_MAXIMO = 6
RANDOM_STATE = 42
N_INIT = 10


class ErrorSegmentacion(Exception):
    """Excepcion para errores de segmentacion. Mensajes en español, sin detalles internos."""
    pass


def _validar_entradas(ventas: List[Dict[str, Any]], k: Any) -> None:
    """Valida la lista de ventas y el valor de k antes de procesar."""
    # 1. Ventas vacias
    if not ventas:
        raise ErrorSegmentacion("No hay ventas para segmentar.")

    # 2. Tipo y rango de k (bool se rechaza)
    if isinstance(k, bool) or not isinstance(k, int):
        raise ErrorSegmentacion("El número de segmentos k debe estar entre 2 y 6.")
    if k < K_MINIMO or k > K_MAXIMO:
        raise ErrorSegmentacion("El número de segmentos k debe estar entre 2 y 6.")

    # 3. k no puede superar los clientes unicos
    clientes_unicos = len({v["id_cliente"] for v in ventas})
    if k > clientes_unicos:
        raise ErrorSegmentacion("Hay menos clientes que segmentos. Ingrese más datos o un valor de k menor.")


def _calcular_variables(ventas: List[Dict[str, Any]]) -> tuple[pd.DataFrame, pd.Timestamp]:
    """Calcula recencia, frecuencia y monto total por cliente de forma vectorizada."""
    df = pd.DataFrame(ventas)
    df["fecha_compra"] = pd.to_datetime(df["fecha_compra"], format="%Y-%m-%d")

    fecha_corte = df["fecha_compra"].max()

    agrupado = df.groupby("id_cliente", as_index=False).agg(
        ultima_compra=("fecha_compra", "max"),
        frecuencia=("id_cliente", "size"),
        monto_total=("monto", "sum"),
    )
    agrupado["recencia"] = (fecha_corte - agrupado["ultima_compra"]).dt.days

    # Tipos nativos
    agrupado["recencia"] = agrupado["recencia"].astype(int)
    agrupado["frecuencia"] = agrupado["frecuencia"].astype(int)
    agrupado["monto_total"] = agrupado["monto_total"].astype(float)

    return agrupado, fecha_corte


def _contar_puntos_distintos(df: pd.DataFrame) -> int:
    """Cuenta combinaciones distintas de (recencia, frecuencia, monto_total)."""
    return int(df[["recencia", "frecuencia", "monto_total"]].drop_duplicates().shape[0])


def _ordenar_grupos(resumen: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Ordena grupos por (recencia_media asc, frecuencia_media desc, monto_medio desc)."""
    return sorted(
        resumen,
        key=lambda g: (g["_recencia_media"], -g["_frecuencia_media"], -g["_monto_medio"]),
    )


def _asignar_nombres_k3(grupos: List[Dict[str, Any]]) -> None:
    """Asigna nombres para k=3 segun las reglas del plan."""
    # En riesgo = mayor recencia media (desempate: menor frecuencia media)
    idx_en_riesgo = max(
        range(len(grupos)),
        key=lambda i: (grupos[i]["_recencia_media"], -grupos[i]["_frecuencia_media"]),
    )
    restantes = [i for i in range(len(grupos)) if i != idx_en_riesgo]
    # Frecuentes = mayor frecuencia media entre los dos restantes
    idx_frecuentes = max(restantes, key=lambda i: grupos[i]["_frecuencia_media"])
    idx_ocasionales = [i for i in restantes if i != idx_frecuentes][0]

    grupos[idx_frecuentes]["nombre"] = "Frecuentes"
    grupos[idx_frecuentes]["descripcion"] = TEXTO_FRECUENTES["descripcion"]
    grupos[idx_frecuentes]["accion_sugerida"] = TEXTO_FRECUENTES["accion_sugerida"]

    grupos[idx_ocasionales]["nombre"] = "Ocasionales"
    grupos[idx_ocasionales]["descripcion"] = TEXTO_OCASIONALES["descripcion"]
    grupos[idx_ocasionales]["accion_sugerida"] = TEXTO_OCASIONALES["accion_sugerida"]

    grupos[idx_en_riesgo]["nombre"] = "En riesgo"
    grupos[idx_en_riesgo]["descripcion"] = TEXTO_EN_RIESGO["descripcion"]
    grupos[idx_en_riesgo]["accion_sugerida"] = TEXTO_EN_RIESGO["accion_sugerida"]


def _asignar_nombres_generales(grupos: List[Dict[str, Any]], medias_globales: Dict[str, float]) -> None:
    """Asigna nombres 'Segmento N' para k != 3 segun comparacion con medias globales."""
    freq_global = medias_globales["frecuencia"]
    rec_global = medias_globales["recencia"]

    for i, g in enumerate(grupos, start=1):
        g["nombre"] = f"Segmento {i}"
        reciente = g["_recencia_media"] <= rec_global
        frecuente = g["_frecuencia_media"] >= freq_global

        if reciente and frecuente:
            g["descripcion"] = TEXTO_FRECUENTES["descripcion"]
            g["accion_sugerida"] = TEXTO_FRECUENTES["accion_sugerida"]
        elif reciente and not frecuente:
            g["descripcion"] = "Compraron hace poco, pero no muy seguido."
            g["accion_sugerida"] = TEXTO_OCASIONALES["accion_sugerida"]
        elif (not reciente) and frecuente:
            g["descripcion"] = "Compraban con frecuencia, pero hace tiempo que no vienen."
            g["accion_sugerida"] = TEXTO_EN_RIESGO["accion_sugerida"]
        else:
            g["descripcion"] = "Compran poco y hace tiempo que no vienen."
            g["accion_sugerida"] = ACCION_LEJANO_POCO_FRECUENTE


def segmentar_clientes(ventas: List[Dict[str, Any]], k: int) -> Dict[str, Any]:
    """
    Agrupa a los clientes con K-Means segun recencia, frecuencia y monto total.

    Args:
        ventas: lista de diccionarios con id_cliente, fecha_compra, monto, producto.
        k: numero de segmentos (entre 2 y 6).

    Returns:
        Diccionario con fecha_corte, k, lista de clientes y resumen por segmento.

    Raises:
        ErrorSegmentacion: si las entradas no son validas o no hay suficiente variacion.
    """
    # 1. Validaciones (orden segun ajustes)
    _validar_entradas(ventas, k)

    # 2. Calcular variables por cliente
    agrupado, fecha_corte = _calcular_variables(ventas)

    # 3. Verificar variacion suficiente antes de entrenar
    if _contar_puntos_distintos(agrupado) < k:
        raise ErrorSegmentacion("No hay suficiente variación entre los clientes para crear los segmentos solicitados.")

    # 4. Escalar y entrenar KMeans
    X = agrupado[["recencia", "frecuencia", "monto_total"]].to_numpy(dtype=float)
    X_escalado = StandardScaler().fit_transform(X)

    modelo = KMeans(n_clusters=k, random_state=RANDOM_STATE, n_init=N_INIT)
    etiquetas = modelo.fit_predict(X_escalado)

    agrupado["etiqueta"] = etiquetas

    # 5. Verificar que salieron exactamente k grupos distintos
    if agrupado["etiqueta"].nunique() != k:
        raise ErrorSegmentacion("No hay suficiente variación entre los clientes para crear los segmentos solicitados.")

    # 6. Construir resumen por grupo (con valores sin redondear para las medias)
    grupos_raw: List[Dict[str, Any]] = []
    for etiqueta in sorted(agrupado["etiqueta"].unique()):
        sub = agrupado[agrupado["etiqueta"] == etiqueta]
        grupos_raw.append({
            "_etiqueta": int(etiqueta),
            "_recencia_media": float(sub["recencia"].mean()),
            "_frecuencia_media": float(sub["frecuencia"].mean()),
            "_monto_medio": float(sub["monto_total"].mean()),
            "_monto_total": float(sub["monto_total"].sum()),
            "_cantidad": int(sub.shape[0]),
        })

    # 7. Ordenar grupos por (recencia asc, frecuencia desc, monto desc)
    grupos_ordenados = _ordenar_grupos(grupos_raw)

    # 8. Calcular medias globales para k != 3
    medias_globales = {
        "recencia": float(agrupado["recencia"].mean()),
        "frecuencia": float(agrupado["frecuencia"].mean()),
    }

    # 9. Asignar nombres
    if k == 3:
        _asignar_nombres_k3(grupos_ordenados)
    else:
        _asignar_nombres_generales(grupos_ordenados, medias_globales)

    # 10. Construir resumen final con redondeo
    resumen_final: List[Dict[str, Any]] = []
    for g in grupos_ordenados:
        resumen_final.append({
            "nombre": str(g["nombre"]),
            "descripcion": str(g["descripcion"]),
            "cantidad_clientes": int(g["_cantidad"]),
            "frecuencia_media": round(float(g["_frecuencia_media"]), 2),
            "monto_promedio": round(float(g["_monto_medio"]), 2),
            "monto_total": round(float(g["_monto_total"]), 2),
            "recencia_media": round(float(g["_recencia_media"]), 2),
            "accion_sugerida": str(g["accion_sugerida"]),
        })

    # 11. Mapear etiqueta original -> nombre usando la etiqueta guardada en cada grupo
    etiqueta_a_nombre: Dict[int, str] = {int(g["_etiqueta"]): str(g["nombre"]) for g in grupos_ordenados}

    # 12. Lista de clientes ordenada por id_cliente
    clientes_salida: List[Dict[str, Any]] = []
    for _, fila in agrupado.sort_values("id_cliente").iterrows():
        clientes_salida.append({
            "id_cliente": str(fila["id_cliente"]),
            "recencia": int(fila["recencia"]),
            "frecuencia": int(fila["frecuencia"]),
            "monto_total": round(float(fila["monto_total"]), 2),
            "segmento": str(etiqueta_a_nombre[int(fila["etiqueta"])]),
        })

    resultado = {
        "fecha_corte": str(fecha_corte.date()),
        "k": int(k),
        "clientes": clientes_salida,
        "resumen": resumen_final,
    }

    # Verificacion de serializacion (no debe fallar)
    json.dumps(resultado, ensure_ascii=False)

    return resultado

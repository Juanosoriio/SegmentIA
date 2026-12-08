"""
Servicio de prediccion de recompra para SegmentIA.

Este modulo es responsable de:
- Calcular recencia, frecuencia y monto total por cliente para entrenamiento y prediccion.
- Entrenar una regresion logistica con historial anterior a los ultimos 30 dias.
- Estimar la probabilidad de recompra en los 30 dias siguientes a la fecha de corte.

No accede a archivos ni al repositorio: recibe la lista de ventas ya cargadas
y devuelve el resultado. La API (T09) se encarga de guardarlo.
"""

import json
from typing import Any, Dict, List

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler


# Textos fijos
AVISO_ESTIMACION = (
    "Esta probabilidad es una estimación y puede ser errónea. "
    "No garantiza que el cliente vuelva a comprar."
)

# Minimos para entrenar
MIN_CLIENTES_ENTRENAMIENTO = 10
MIN_CLASE = 2


class ErrorPrediccion(Exception):
    """Excepcion para errores de prediccion. Mensajes en español, sin detalles internos."""
    pass


def _validar_entradas(ventas: List[Dict[str, Any]]) -> None:
    """Valida que la lista de ventas no este vacia."""
    if not ventas:
        raise ErrorPrediccion("No hay ventas para predecir.")


def _calcular_variables_y_etiqueta(
    ventas: List[Dict[str, Any]],
    fecha_corte_entrenamiento: pd.Timestamp,
) -> tuple[pd.DataFrame, pd.Series]:
    """
    Calcula variables de entrenamiento y etiqueta de forma vectorizada.

    Entrenamiento: solo compras con fecha_compra < fecha_corte_entrenamiento.
    Etiqueta: 1 si el cliente tiene al menos una compra con fecha_compra >= fecha_corte_entrenamiento.
    """
    df = pd.DataFrame(ventas)
    df["fecha_compra"] = pd.to_datetime(df["fecha_compra"], format="%Y-%m-%d")

    # Historial anterior al corte de entrenamiento
    df_hist = df[df["fecha_compra"] < fecha_corte_entrenamiento]

    if df_hist.empty:
        # No hay historial anterior: devolver DataFrame vacio y Serie vacia
        return pd.DataFrame(), pd.Series(dtype=int)

    # Variables por cliente (solo historial anterior)
    agg = df_hist.groupby("id_cliente", as_index=False).agg(
        ultima_compra=("fecha_compra", "max"),
        frecuencia=("id_cliente", "size"),
        monto_total=("monto", "sum"),
    )
    agg["recencia"] = (fecha_corte_entrenamiento - agg["ultima_compra"]).dt.days

    # Etiqueta: clientes que compraron en la ventana de 30 dias (>= fecha_corte_entrenamiento)
    clientes_con_recompra = df[df["fecha_compra"] >= fecha_corte_entrenamiento]["id_cliente"].unique()
    agg["etiqueta"] = agg["id_cliente"].isin(clientes_con_recompra).astype(int)

    # Tipos nativos para las variables
    agg["recencia"] = agg["recencia"].astype(int)
    agg["frecuencia"] = agg["frecuencia"].astype(int)
    agg["monto_total"] = agg["monto_total"].astype(float)

    # Indexar por id_cliente para alinear con predicciones
    agg = agg.set_index("id_cliente")

    X = agg[["recencia", "frecuencia", "monto_total"]]
    y = agg["etiqueta"]

    return X, y


def _calcular_variables_prediccion(
    ventas: List[Dict[str, Any]],
    fecha_corte: pd.Timestamp,
) -> pd.DataFrame:
    """
    Calcula variables de prediccion para TODOS los clientes con todas sus compras hasta fecha_corte.

    Recencia = dias entre la ULTIMA compra y la fecha de corte (con todas las compras).
    Devuelve un DataFrame indexado por id_cliente con recencia, frecuencia y monto_total.
    """
    df = pd.DataFrame(ventas)
    df["fecha_compra"] = pd.to_datetime(df["fecha_compra"], format="%Y-%m-%d")

    # Todas las compras hasta la fecha de corte
    df_todas = df[df["fecha_compra"] <= fecha_corte]

    agg = df_todas.groupby("id_cliente", as_index=False).agg(
        ultima_compra=("fecha_compra", "max"),
        frecuencia=("id_cliente", "size"),
        monto_total=("monto", "sum"),
    )
    agg["recencia"] = (fecha_corte - agg["ultima_compra"]).dt.days

    # Tipos nativos
    agg["recencia"] = agg["recencia"].astype(int)
    agg["frecuencia"] = agg["frecuencia"].astype(int)
    agg["monto_total"] = agg["monto_total"].astype(float)

    return agg.set_index("id_cliente")


def predecir_recompra(ventas: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Estima la probabilidad de recompra de cada cliente con regresion logistica.

    Args:
        ventas: lista de diccionarios con id_cliente, fecha_compra, monto, producto.

    Returns:
        Diccionario con fecha_corte, fecha_corte_entrenamiento, clientes_entrenamiento,
        aviso y predicciones (lista ordenada por id_cliente con id_cliente y probabilidad_recompra).

    Raises:
        ErrorPrediccion: si las entradas no son validas o no hay datos suficientes para entrenar.
    """
    # 1. Validar entrada basica
    _validar_entradas(ventas)

    # 2. Calcular fechas UNA sola vez
    df = pd.DataFrame(ventas)
    df["fecha_compra"] = pd.to_datetime(df["fecha_compra"], format="%Y-%m-%d")
    fecha_corte = df["fecha_compra"].max()
    fecha_corte_entrenamiento = fecha_corte - pd.Timedelta(days=30)

    # 3. Variables y etiqueta de entrenamiento
    X_train, y_train = _calcular_variables_y_etiqueta(ventas, fecha_corte_entrenamiento)

    # 4. Validaciones de datos suficientes (orden segun plan)
    if X_train.empty:
        raise ErrorPrediccion(
            "No hay historial anterior a los últimos 30 días para estimar la probabilidad de recompra. "
            "Cargue un archivo cuyo historial cubra más de 30 días."
        )

    n_clientes_entrenamiento = int(X_train.shape[0])
    if n_clientes_entrenamiento < MIN_CLIENTES_ENTRENAMIENTO:
        raise ErrorPrediccion(
            f"Hay muy pocos clientes con historial anterior a los últimos 30 días para estimar la probabilidad de recompra: "
            f"se necesitan al menos {MIN_CLIENTES_ENTRENAMIENTO}. Cargue más datos."
        )

    # Verificar que hay al menos 2 clientes en cada clase (0 y 1)
    conteo_clases = y_train.value_counts()
    if len(conteo_clases) < 2 or conteo_clases.min() < MIN_CLASE:
        raise ErrorPrediccion(
            "Los datos no muestran suficiente diferencia entre los clientes que volvieron a comprar y los que no: "
            f"se necesitan al menos {MIN_CLASE} de cada tipo. Cargue más datos o un periodo con más variación."
        )

    # 5. Escalar y entrenar (StandardScaler solo con entrenamiento)
    escalador = StandardScaler()
    X_train_scaled = escalador.fit_transform(X_train.to_numpy(dtype=float))

    modelo = LogisticRegression(max_iter=1000, solver="lbfgs", C=1.0)
    modelo.fit(X_train_scaled, y_train)

    # 6. Variables de prediccion para TODOS los clientes
    X_pred_df = _calcular_variables_prediccion(ventas, fecha_corte)
    # Asegurar mismo orden de columnas
    X_pred = X_pred_df[["recencia", "frecuencia", "monto_total"]].to_numpy(dtype=float)
    X_pred_scaled = escalador.transform(X_pred)

    # 7. Predecir probabilidades
    probabilidades = modelo.predict_proba(X_pred_scaled)[:, 1]

    # 8. Construir lista de predicciones ordenada por id_cliente
    # Asignar probabilidades como columna, ordenar por id_cliente y construir lista
    X_pred_df = X_pred_df.copy()
    X_pred_df["probabilidad_recompra"] = probabilidades
    X_pred_df = X_pred_df.sort_index()
    predicciones = [
        {"id_cliente": str(id_cli), "probabilidad_recompra": float(round(p, 4))}
        for id_cli, p in zip(X_pred_df.index, X_pred_df["probabilidad_recompra"])
    ]

    # 9. Resultado final con tipos nativos exactos
    resultado = {
        "fecha_corte": str(fecha_corte.date()),
        "fecha_corte_entrenamiento": str(fecha_corte_entrenamiento.date()),
        "clientes_entrenamiento": int(n_clientes_entrenamiento),
        "aviso": AVISO_ESTIMACION,
        "predicciones": predicciones,
    }

    # Verificacion de serializacion (no debe fallar)
    json.dumps(resultado, ensure_ascii=False)

    return resultado
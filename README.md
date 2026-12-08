# SegmentIA

Segmentación inteligente de clientes para pequeños negocios.

## 1. Descripción general

SegmentIA es una aplicación web local que permite a dueños de pequeños negocios cargar un archivo CSV con su historial de ventas, agrupar a sus clientes en segmentos de comportamiento similar y estimar la probabilidad de que vuelvan a comprar.

Está pensada para negocios como panaderías y tiendas de barrio que acumulan datos de ventas pero no cuentan con herramientas ni conocimientos de ciencia de datos. La aplicación trabaja únicamente con datos anonimizados y procesa todo de forma local, sin servicios externos.

## 2. Objetivo

Desarrollar una aplicación web con backend en Python (FastAPI y scikit-learn) y frontend en React que ayude a pequeños negocios a identificar grupos de clientes y clientes con probabilidad de volver a comprar, de forma ética y con datos anonimizados.

Objetivos específicos:

- Permitir cargar y validar un archivo CSV de ventas anonimizado.
- Segmentar a los clientes en grupos de comportamiento similar con K-Means.
- Estimar la probabilidad de recompra de cada cliente con regresión logística.
- Presentar los resultados en un panel con gráficas y acciones sugeridas por segmento.
- Garantizar la privacidad: sin datos personales y con procesamiento local.

## 3. Tecnologías utilizadas

| Tecnología | Función |
|------------|---------|
| Python (3.10 o superior) | Lenguaje del backend |
| FastAPI | API REST |
| Uvicorn | Servidor para ejecutar FastAPI |
| python-multipart | Recibir archivos subidos en FastAPI |
| pandas | Lectura, limpieza y análisis del CSV |
| scikit-learn | K-Means, escalado y regresión logística |
| JSON | Almacenamiento de datos (backend/datos/) |
| Node.js (LTS) | Entorno de ejecución del frontend |
| React | Interfaz web |
| Vite | Creación y servidor de desarrollo del frontend |
| Recharts | Gráficas del panel |
| Git y GitHub | Control de versiones |
| pytest y httpx | Pruebas automáticas del backend y de la API |

## 4. Arquitectura del sistema

Arquitectura cliente-servidor en capas:

```
Interfaz (React) → API (FastAPI) → Servicios → Repositorio → Almacenamiento JSON
```

- El frontend se comunica con la API por HTTP (JSON y subida de archivos).
- La API llama a los servicios de carga, segmentación y predicción.
- Los servicios no acceden a los archivos directamente: lo hacen a través de `repositorio_datos.py`, la única capa que lee y escribe los JSON.
- En desarrollo, la API habilita CORS solo para el origen local del frontend.

Endpoints de la API:

| Método | Ruta | Función |
|--------|------|---------|
| POST | `/api/datos` | Recibe el CSV, lo valida y devuelve el resumen de filas y clientes únicos (RF-01). |
| POST | `/api/analisis` | Recibe k, segmenta, predice y guarda los resultados (RF-02, RF-03). |
| GET | `/api/resultados` | Devuelve segmentos, predicciones y acciones sugeridas (RF-04). |
| GET | `/api/exportar` | Descarga el CSV con los resultados (RF-05). |

## 5. Estructura de carpetas

```text
SegmentIA/
├── CONSTITUTION.md
├── PROJECT_SPEC.md
├── PLAN.md
├── TASKS.md
├── README.md
├── AGENTS.md
├── .gitignore
├── datos_ejemplo/
│   ├── ventas_sinteticas.csv
│   └── ventas_10000.csv
├── backend/
│   ├── requirements.txt
│   ├── main.py
│   ├── api/
│   │   └── rutas.py
│   ├── servicios/
│   │   ├── carga_datos.py
│   │   ├── segmentacion.py
│   │   └── prediccion.py
│   ├── modelos/
│   │   └── esquemas.py
│   ├── repositorio/
│   │   └── repositorio_datos.py
│   ├── datos/            (generado en ejecución; no se sube al repositorio)
│   └── pruebas/
│       ├── test_api.py
│       ├── test_carga_datos.py
│       ├── test_segmentacion.py
│       ├── test_prediccion.py
│       └── test_repositorio.py
└── frontend/
    ├── package.json
    ├── vite.config.js
    ├── eslint.config.js
    ├── index.html
    ├── public/
    │   ├── favicon.svg
    │   └── icons.svg
    └── src/
        ├── main.jsx
        ├── App.jsx
        ├── App.css
        ├── index.css
        ├── componentes/
        │   ├── SelectorArchivo.jsx
        │   ├── GraficaSegmentos.jsx
        │   ├── TablaSegmentos.jsx
        │   ├── GraficaProbabilidades.jsx
        │   ├── TablaPredicciones.jsx
        │   └── AvisoEstimacion.jsx
        ├── paginas/
        │   ├── PaginaCarga.jsx
        │   ├── PaginaSegmentos.jsx
        │   └── PaginaPredicciones.jsx
        ├── servicios/
        │   └── api.js
        └── assets/
```

## 6. Requisitos previos

- Python 3.10 o superior.
- Node.js (versión LTS) y npm.
- Git (para clonar el repositorio).
- Navegador web reciente (Chrome, Firefox o Edge).

## 7. Instalación del backend

Desde la carpeta `backend/`:

```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## 8. Instalación del frontend

Desde la carpeta `frontend/`:

```powershell
cd frontend
npm install
```

## 9. Ejecución del backend

Desde la carpeta `backend/` (con el entorno virtual activado):

```powershell
uvicorn main:app --reload
```

La API queda disponible en `http://127.0.0.1:8000` y la documentación automática en `http://127.0.0.1:8000/docs`.

## 10. Ejecución del frontend

Desde la carpeta `frontend/`:

```powershell
npm run dev
```

La interfaz queda disponible en `http://localhost:5173`.

## 11. Flujo de uso paso a paso

1. Abrir la aplicación en el navegador.
2. En la pantalla **Carga**, seleccionar el archivo CSV de ventas y elegir el número de grupos k (entre 2 y 6, por defecto 3).
3. Pulsar **Analizar**. La aplicación valida el archivo, segmenta a los clientes y predice la recompra.
4. Revisar el resumen de filas y clientes únicos mostrado tras la carga.
5. Navegar a **Segmentos** para ver la tabla resumen por segmento, las gráficas y las acciones sugeridas.
6. Navegar a **Predicciones** para ver la probabilidad de recompra de cada cliente, el aviso de estimación y la gráfica de distribución.
7. Pulsar **Exportar resultados** para descargar el archivo CSV con id_cliente, segmento y probabilidad_recompra.

Resumen: cargar CSV → validar → segmentar y predecir → visualizar → exportar.

## 12. Funcionalidades principales

- **RF-01 Cargar archivo CSV:** selecciona un archivo .csv, lo valida y muestra el total de filas y de clientes únicos, o un mensaje de error claro.
- **RF-02 Segmentar clientes:** calcula recencia, frecuencia y monto total por cliente y los agrupa con K-Means, con un nombre descriptivo y una acción sugerida por segmento.
- **RF-03 Predecir recompra:** estima la probabilidad de que cada cliente vuelva a comprar en los 30 días siguientes a la fecha de corte, con un aviso de que es una estimación.
- **RF-04 Mostrar panel de resultados:** presenta gráficas (clientes por segmento, ventas por segmento y distribución de probabilidades) y tablas con acciones sugeridas.
- **RF-05 Exportar resultados:** descarga un CSV con id_cliente, segmento y probabilidad_recompra por cada cliente.

## 13. Restricciones éticas

- Cada cliente se identifica solo con un `id_cliente` anónimo; el sistema no acepta columnas con nombres, documentos, teléfonos, correos ni direcciones.
- Género, zona e ingresos no se usan como variables para segmentar ni predecir.
- Toda probabilidad se muestra con un aviso de que es una estimación y puede ser errónea; las predicciones no se presentan como certezas.
- Todo se procesa de forma local, sin enviar datos a servicios externos.
- No se envían ofertas ni mensajes automáticos a los clientes ni se incentivan compras impulsivas.
- Solo se guardan datos anonimizados; la carpeta `backend/datos/` se excluye del repositorio mediante `.gitignore`.

## 14. Limitaciones conocidas

- Las predicciones son estimaciones estadísticas y no garantizan que un cliente vuelva a comprar.
- La regresión logística requiere un mínimo de 10 clientes con historial anterior a los últimos 30 días y al menos 2 clientes de cada resultado (recompra / no recompra); si no hay suficiente variación, se informa con un mensaje claro.
- El archivo `requirements.txt` actual no incluye explícitamente FastAPI, Uvicorn, python-multipart, pytest ni httpx; conviene completarlo antes de una instalación limpia.
- El almacenamiento es en archivos JSON locales; no hay autenticación, cuentas de usuario ni base de datos relacional.
- La aplicación está pensada para ejecución local de desarrollo; no incluye servidor de producción ni contenedores.
- El rendimiento depende del equipo; la meta es procesar 10.000 filas en menos de 10 segundos.
- El `id_cliente` debe ser un identificador anónimo; no debe contener datos reales (por ejemplo, una cédula).

## 15. Resultados de pruebas

Suite del backend ejecutada con `pytest`: **147 passed**.

| Archivo de pruebas | Pruebas |
|--------------------|---------|
| test_api.py | 53 |
| test_carga_datos.py | 31 |
| test_segmentacion.py | 24 |
| test_repositorio.py | 20 |
| test_prediccion.py | 19 |
| **Total** | **147** |

Rendimiento medido (RNF-01 / CP-10, CSV de 10.000 filas):

- Segmentación: ~0.045 s.
- Predicción: ~0.036 s.
- Total muy por debajo de los 10 segundos objetivo.

Verificaciones adicionales: `npm run lint` sin errores y `npm run build` correcto en el frontend.

## 16. Capturas esperadas

- Pantalla de Carga con el resumen de filas y clientes únicos tras cargar un CSV válido.
- Pantalla de Carga mostrando el mensaje de error al cargar un archivo .txt.
- Pantalla de Segmentos con la tabla resumen, las dos gráficas y las acciones sugeridas.
- Pantalla de Predicciones con la tabla por cliente, la gráfica de distribución y el aviso de estimación.
- Archivo CSV descargado tras pulsar Exportar (con id_cliente, segmento y probabilidad_recompra).

## 17. Autor

Juan José Osorio Garces.

## 18. Licencia

No se ha definido una licencia en el repositorio (pendiente de definir).
PLAN.md — SegmentIA

Etapa SDD: 4. Planificación
Propósito: explicar cómo se implementarán los requisitos aprobados.

Campo	Valor
Proyecto	SegmentIA
Versión	1.0
Responsable	Juan José Osorio Garces
Fecha	2026-11-28
Estado	Borrador
1. Objetivo del plan

Definir cómo se construirá SegmentIA: un backend en Python con FastAPI que valida el CSV de ventas, segmenta a los clientes con K-Means y predice la recompra con regresión logística, guardando los datos en JSON a través de una capa de repositorio; y un frontend en React que muestra los resultados en un panel.

Resultado: una aplicación web local que cumple los requisitos RF-01 a RF-05 y RNF-01 a RNF-05 de PROJECT_SPEC.md.

2. Documentos de referencia
CONSTITUTION.md — versión 1.0
PROJECT_SPEC.md — versión 1.0
Decisiones aprobadas en la clarificación: proyecto llamado SegmentIA; backend en Python y frontend en React; almacenamiento en JSON salvo que la documentación exija una base de datos; datos sintéticos sin información personal; repositorio SegmentIA con ramas develop y feature/SegmentIA; commits con formato tipo: descripción en español; revisión y aprobación de todos los cambios por el responsable.
3. Tecnologías y dependencias
Tecnología	Uso	Versión acordada
Python	Lenguaje del backend	3.10 o superior
FastAPI	API REST	Estable más reciente (se fija en requirements.txt)
Uvicorn	Servidor para ejecutar FastAPI	Estable más reciente (requirements.txt)
python-multipart	Recibir archivos subidos en FastAPI	Estable más reciente (requirements.txt)
pandas	Lectura, limpieza y análisis del CSV	Estable más reciente (requirements.txt)
scikit-learn	K-Means, escalado y regresión logística	Estable más reciente (requirements.txt)
pytest y httpx	Pruebas del backend y de la API	Estable más reciente (requirements.txt)
Node.js	Entorno de ejecución del frontend	Versión LTS
React	Interfaz web	18 o superior (se fija en package.json)
Vite	Creación y servidor de desarrollo del frontend	Estable más reciente (package.json)
Recharts	Gráficas del panel	Estable más reciente (package.json)
Git y GitHub	Control de versiones	No aplica
Dependencias adicionales: Uvicorn, python-multipart, pytest, httpx, Node.js, Vite y Recharts.
Justificación: Uvicorn ejecuta la API; python-multipart es necesario para recibir archivos en FastAPI; pytest y httpx permiten probar el backend y los endpoints; Vite crea y ejecuta el proyecto React; Recharts es la biblioteca de gráficas elegida entre las dos opciones de la especificación porque se integra de forma nativa con React.
4. Arquitectura técnica
Arquitectura: cliente-servidor en capas: interfaz → API → servicios → repositorio → almacenamiento JSON.
Justificación: separa la interfaz de la lógica de negocio, como exige la constitución, y permite cambiar el JSON por una base de datos modificando solo el repositorio.
Componentes: frontend React, API FastAPI, servicios de carga, segmentación y predicción, repositorio de datos (repositorio_datos.py) y archivos JSON.
Comunicación entre componentes: el frontend se comunica con la API por HTTP (JSON y subida de archivos); la API llama a los servicios; los servicios no acceden a los archivos directamente, sino a través del repositorio. En desarrollo, la API habilita CORS solo para el origen local del frontend.
Método	Ruta	Función
POST	/api/datos	Recibe el CSV, lo valida y devuelve el resumen de filas y clientes (RF-01).
POST	/api/analisis	Recibe el número de segmentos k, segmenta, predice y guarda los resultados (RF-02, RF-03).
GET	/api/resultados	Devuelve segmentos, predicciones y acciones sugeridas (RF-04).
GET	/api/exportar	Descarga el CSV con los resultados (RF-05).
5. Estructura de carpetas
text
SegmentIA/
├── CONSTITUTION.md
├── PROJECT_SPEC.md
├── PLAN.md
├── TASKS.md
├── README.md
├── .gitignore
├── datos_ejemplo/
│   └── ventas_sinteticas.csv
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
│   ├── datos/
│   └── pruebas/
└── frontend/
    ├── package.json
    └── src/
        ├── componentes/
        ├── paginas/
        └── servicios/

Cambios respecto a PROJECT_SPEC.md: se detallan los archivos de cada módulo; se agrega datos_ejemplo/ para el CSV sintético (sí se sube al repositorio) y .gitignore para excluir backend/datos/, .env, node_modules y el entorno virtual; el código del frontend va dentro de frontend/src/ por la convención de Vite; modelos/ contiene los esquemas de datos de la API.

6. Módulos y responsabilidades
Módulo 1 — Carga y validación de datos
Responsabilidad: Leer el CSV y comprobar que cumple el formato permitido (carga_datos.py).
Entradas: Archivo CSV subido por el usuario.
Procesamiento: Verificar extensión .csv, tamaño máximo de 5 MB y que no esté vacío; aceptar únicamente las columnas id_cliente, fecha_compra, monto y producto (cualquier otra se rechaza); validar que la fecha sea interpretable y el monto numérico.
Salidas: Datos de ventas validados y un resumen (filas y clientes únicos), o un error con mensaje claro.
Requisitos relacionados: RF-01, RN-01, RNF-02
Módulo 2 — Segmentación
Responsabilidad: Agrupar a los clientes según su comportamiento de compra (segmentacion.py).
Entradas: Ventas validadas y el número de segmentos k.
Procesamiento: Tomar como fecha de corte la última fecha del archivo; calcular por cliente la recencia, frecuencia y monto total; escalar las variables; aplicar K-Means; nombrar cada segmento según sus promedios y asignarle una acción sugerida.
Salidas: Segmento de cada cliente y resumen por segmento (cantidad de clientes, frecuencia, monto promedio, recencia y acción sugerida).
Requisitos relacionados: RF-02, RN-02, RN-04
Módulo 3 — Predicción
Responsabilidad: Estimar la probabilidad de recompra de cada cliente (prediccion.py).
Entradas: Ventas validadas.
Procesamiento: Calcular las variables de cada cliente con las compras anteriores a los últimos 30 días y marcar si volvió a comprar en esos 30 días; entrenar la regresión logística con esos datos; aplicarla a las variables a la fecha de corte para estimar la probabilidad de recompra en los 30 días siguientes.
Salidas: Probabilidad de recompra entre 0 y 1 por cliente.
Requisitos relacionados: RF-03, RN-03, RN-05
Módulo 4 — Repositorio de datos
Responsabilidad: Ser la única capa que lee y escribe los archivos JSON (repositorio_datos.py).
Entradas: Datos de ventas y resultados del análisis.
Procesamiento: Serializar y leer JSON en backend/datos/ (ventas.json y resultados.json); crear la carpeta si no existe; escribir primero en un archivo temporal y luego renombrarlo para no dejar archivos dañados.
Salidas: Datos recuperados o confirmación de guardado.
Requisitos relacionados: RF-01, RF-02, RF-03, RF-05
Módulo 5 — API
Responsabilidad: Exponer los servicios al frontend mediante endpoints REST (main.py y api/rutas.py).
Entradas: Solicitudes HTTP del frontend (archivo CSV y valor de k).
Procesamiento: Validar las solicitudes con los esquemas de datos, llamar a los servicios en orden, convertir los errores en respuestas HTTP con mensajes en español y generar el CSV de exportación.
Salidas: Respuestas JSON y archivo CSV de resultados.
Requisitos relacionados: RF-01 a RF-05
Módulo 6 — Interfaz web (React)
Responsabilidad: Mostrar las pantallas y los resultados al usuario (frontend/src/).
Entradas: Acciones del usuario y respuestas JSON de la API.
Procesamiento: Mostrar tres pantallas (Carga de datos, Segmentos y Predicciones); navegar entre ellas con el estado de React; llamar a la API desde servicios/; dibujar gráficas con Recharts; mostrar el aviso de estimación y los mensajes de error.
Salidas: Pantallas con tablas, gráficas, acciones sugeridas y botón de exportar.
Requisitos relacionados: RF-04, RF-05, RNF-03
7. Flujo técnico
El usuario selecciona un CSV en la pantalla de carga y la interfaz lo envía a POST /api/datos.
La API pasa el archivo al servicio de carga, que valida extensión, tamaño, columnas y tipos de dato.
Si es válido, el repositorio guarda ventas.json y la API devuelve el resumen de filas y clientes únicos.
El usuario elige k y pulsa Analizar; la interfaz llama a POST /api/analisis.
El servicio de segmentación calcula las variables y aplica K-Means; el servicio de predicción entrena la regresión logística y calcula las probabilidades.
El repositorio guarda resultados.json y la interfaz consulta GET /api/resultados.
La interfaz muestra gráficas, tablas y acciones sugeridas; el usuario puede descargar el CSV desde GET /api/exportar.

Resumen: seleccionar CSV → validar → guardar → segmentar → predecir → guardar resultados → visualizar → exportar.

8. Diseño de datos
Dato	Tipo	Origen	Destino
CSV de ventas	Archivo .csv	Usuario (interfaz)	Servicio de carga
Ventas validadas	Registros: id_cliente, fecha_compra, monto y producto	Servicio de carga	ventas.json
Variables del cliente	Numéricas: recencia, frecuencia y monto_total	Servicios de segmentación y predicción (calculadas)	Memoria durante el análisis
Segmento por cliente	Texto	Servicio de segmentación	resultados.json
Resumen por segmento	Objeto: nombre, cantidad, promedios y acción sugerida	Servicio de segmentación	resultados.json e interfaz
Probabilidad de recompra	Decimal entre 0 y 1	Servicio de predicción	resultados.json, interfaz y exportación
CSV de resultados	Archivo .csv	API (desde resultados.json)	Usuario (descarga)
Persistencia: archivos JSON en backend/datos/ (ventas.json y resultados.json), reemplazados cuando el usuario carga un nuevo archivo.
Validaciones: extensión .csv, tamaño máximo de 5 MB, archivo no vacío, solo las cuatro columnas permitidas, fecha interpretable, monto numérico, y k entre 2 y 6 sin superar el número de clientes únicos.
9. Diseño de interfaz
Tipo: web.
Pantallas: Carga de datos, Segmentos y Predicciones.
Controles principales: selector de archivo, selector del número de segmentos k, botón Analizar, botón Exportar, tablas y gráficas.
Interacciones: el usuario carga el CSV y ve el resumen; elige k y pulsa Analizar; navega a Segmentos para ver los grupos y las acciones sugeridas; navega a Predicciones para ver la probabilidad de cada cliente y exportar. Los errores se muestran en un mensaje visible en la misma pantalla.
10. Fases de implementación
Fase 1 — Preparación
Objetivo: Dejar el repositorio y los entornos listos para programar.
Actividades: crear el repositorio SegmentIA con las ramas main, develop y feature/SegmentIA; crear la estructura de carpetas; crear el entorno virtual de Python e instalar dependencias; crear el proyecto React con Vite; configurar .gitignore; generar el CSV sintético de ventas (uno pequeño de ejemplo y uno de 10.000 filas para medir rendimiento).
Entregable: repositorio con la estructura, entornos funcionando y CSV sintéticos.
Fase 2 — Núcleo funcional
Objetivo: Tener el backend que carga, segmenta y predice.
Actividades: programar repositorio_datos.py, carga_datos.py, segmentacion.py y prediccion.py; escribir las pruebas unitarias de cada uno.
Entregable: servicios funcionando y probados (RF-01, RF-02 y RF-03).
Fase 3 — Interfaz e integración
Objetivo: Conectar el backend con la interfaz.
Actividades: crear los endpoints y la configuración de CORS; construir las tres pantallas; agregar las gráficas con Recharts; implementar la exportación; mostrar los errores en la interfaz.
Entregable: aplicación funcionando de extremo a extremo (RF-04 y RF-05).
Fase 4 — Validación y entrega
Objetivo: Comprobar que todo cumple la especificación y entregar.
Actividades: ejecutar los casos CP-01 a CP-10; medir el rendimiento con 10.000 filas; corregir errores; escribir el README (instalación, uso y aviso de privacidad); registrar errores y limitaciones conocidos; integrar a main.
Entregable: versión 1.0 en main, evidencias de pruebas y README.
11. Estrategia de pruebas
Unitarias: validaciones de carga, cálculo de recencia, frecuencia y monto total, asignación de segmentos (la suma de clientes debe igualar el total), probabilidades dentro del rango de 0 a 1, y guardado y lectura del repositorio.
Integración: flujo completo de los endpoints (cargar, analizar, consultar resultados y exportar) con el cliente de pruebas de FastAPI, y conexión entre frontend y backend.
Funcionales: escenarios de usuario con el CSV sintético: carga, análisis, revisión de pantallas y exportación.
Errores: archivo .txt, archivo vacío, columnas faltantes, columna de datos personales, fechas o montos inválidos, k mayor que el número de clientes y archivo de más de 5 MB.
Requisito	Prueba	Evidencia
RF-01	CP-01 a CP-03: CSV válido, archivo .txt y CSV sin columna monto	Resultado de pytest
RN-01	CP-04: CSV con columna correo	Resultado de pytest
RF-02	CP-05 y CP-06: segmentar con k = 3 y con k mayor que los clientes	Resultado de pytest
RF-03	CP-07: probabilidades entre 0 y 1 con aviso de estimación	Resultado de pytest y captura de pantalla
RF-04	CP-08: panel con gráficas y tabla de acciones	Captura de pantalla
RF-05	CP-09: exportar resultados	Archivo CSV descargado
RNF-01	CP-10: procesar 10.000 filas	Tiempo medido en consola
12. Seguridad y errores
Riesgos: que se suban datos personales; archivos muy grandes o con formato inesperado; que los errores revelen detalles internos; que los datos queden en el repositorio de código.
Validaciones: lista blanca de columnas, límite de 5 MB, validación de tipos y de k, procesamiento local sin servicios externos, y exclusión de backend/datos/ y .env del repositorio.
Respuesta ante fallos: los errores de validación devuelven un mensaje claro en español (HTTP 400 o 422); una falla interna devuelve un mensaje general (HTTP 500) y se registra sin incluir datos de clientes; si un análisis falla, no se sobrescriben los archivos anteriores; la interfaz muestra el mensaje y permite intentarlo de nuevo.
13. Riesgos técnicos
Riesgo	Impacto	Mitigación
Pocos datos, o que ningún cliente (o todos) vuelva a comprar en la ventana de 30 días: la regresión logística no se puede entrenar bien	Alto	Validar un mínimo de datos y de variación, mostrar un mensaje claro, usar CSV sintéticos con variación suficiente y mantener el aviso de estimación.
El procesamiento supera los 10 segundos con 10.000 filas	Medio	Usar operaciones vectorizadas de pandas, evitar bucles sobre filas y medir el tiempo en la Fase 4.
El id_cliente contiene datos reales (por ejemplo, una cédula)	Medio	Advertir en la interfaz y en el README que debe ser un identificador anónimo.
Segmentos poco útiles por la escala de las variables o valores atípicos	Medio	Escalar las variables, revisar los resultados con datos sintéticos y nombrar los segmentos según sus promedios.
Retrasos por trabajar solo	Medio	Dividir el trabajo en fases pequeñas y tareas en TASKS.md, y avanzar una a la vez.
Archivo JSON dañado al guardar	Bajo	Escribir en un archivo temporal y renombrarlo al terminar.
Bloqueo de CORS entre React y FastAPI	Bajo	Configurar CORS para el origen local del frontend.
Datos subidos al repositorio por error	Bajo	Incluir backend/datos/ y .env en .gitignore y revisar antes de cada commit.
14. Control de versiones
Repositorio: SegmentIA (GitHub); la URL se define al crear el repositorio.
Rama principal: main.
Estrategia de integración: el trabajo se desarrolla en feature/SegmentIA, se integra en develop tras la revisión, y develop se une a main al cerrar cada fase.
Reglas para commits y revisiones: commits con formato tipo: descripción en español (por ejemplo, feat: agrega carga de archivo CSV); Juan José Osorio Garces revisa y aprueba todos los cambios, incluido lo generado por la IA, antes de unirlos a develop.
15. Criterios para iniciar la implementación
[ ] Constitución aprobada.
[ ] Especificación revisada.
[x] Preguntas críticas de clarificación resueltas.
[ ] Arquitectura y dependencias aprobadas.
[x] Responsabilidades de módulos definidas.
[x] Estrategia de pruebas definida.
16. Decisiones técnicas
Fecha	Decisión	Justificación	Responsable
2026-11-28	Guardar los datos en archivos JSON mediante una capa de repositorio	Es suficiente para el alcance y permite cambiar a base de datos después	Juan José Osorio Garces
2026-11-28	Usar React con Vite y Recharts	El desarrollador domina React y Recharts se integra de forma nativa	Juan José Osorio Garces
2026-11-28	Aceptar solo las columnas id_cliente, fecha_compra, monto y producto	Evita recibir datos personales	Juan José Osorio Garces
2026-11-28	Definir recompra como una compra en los 30 días siguientes a la fecha de corte	Da una etiqueta clara y verificable para entrenar el modelo	Juan José Osorio Garces
2026-11-28	Nombrar los segmentos con reglas sobre sus promedios	El usuario no tiene conocimientos técnicos y necesita nombres comprensibles	Juan José Osorio Garces
2026-11-28	Navegar entre pantallas con el estado de React, sin librería de rutas	Reduce dependencias en un flujo de solo tres pantallas	Juan José Osorio Garces
17. Resultado esperado

Al finalizar, el repositorio SegmentIA contiene un backend en FastAPI con cuatro endpoints, organizado en servicios independientes que acceden a los datos solo a través de repositorio_datos.py, y un frontend en React con tres pantallas. Un CSV de 10.000 filas se procesa en menos de 10 segundos, la aplicación entrega segmentos con acciones sugeridas y probabilidades con aviso de estimación, permite exportar los resultados, rechaza archivos con datos personales y cuenta con pruebas automáticas y un README de instalación y uso.
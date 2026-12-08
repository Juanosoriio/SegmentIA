PROJECT_SPEC.md — SegmentIA

Etapa SDD: 2. Especificación
Propósito: definir qué construir, para quién, con qué requisitos y cómo comprobarlo.

Campo	Valor
Proyecto	SegmentIA
Versión	1.0
Responsable	Juan José Osorio Garces
Fecha	2026-11-28
Estado	Borrador
1. Descripción general

SegmentIA es una aplicación web que permite a dueños de pequeños negocios cargar un archivo CSV con su historial de ventas, agrupar a sus clientes en segmentos de comportamiento similar y estimar la probabilidad de que vuelvan a comprar.

Resuelve un problema frecuente: los pequeños negocios acumulan datos de ventas, pero no tienen herramientas ni conocimientos de ciencia de datos para saber qué clientes son frecuentes, cuáles están por dejar de comprar y a quién conviene ofrecerle algo. La aplicación está pensada para negocios como panaderías y tiendas de barrio, y trabaja únicamente con datos anonimizados.

2. Objetivos
Objetivo general

Desarrollar una aplicación web con backend en Python (FastAPI y scikit-learn) y frontend en React que ayude a pequeños negocios a identificar grupos de clientes y clientes con probabilidad de volver a comprar, de forma ética y con datos anonimizados.

Objetivos específicos
Permitir cargar y validar un archivo CSV de ventas anonimizado.
Segmentar a los clientes en grupos de comportamiento similar con K-Means.
Estimar la probabilidad de recompra de cada cliente con regresión logística.
Presentar los resultados en un panel con gráficas y acciones sugeridas por segmento.
Garantizar la privacidad: sin datos personales y con procesamiento local.
3. Usuarios y necesidades
Usuarios: dueños y administradores de pequeños negocios (panaderías, tiendas de barrio) sin conocimientos de ciencia de datos.
Problema: tienen registros de ventas, pero no saben qué clientes compran con frecuencia, cuáles están en riesgo de irse ni qué acción tomar con cada grupo.
Beneficio esperado: tomar decisiones más informadas, dirigir mejor las ofertas y retener a los clientes en riesgo, sin necesidad de analizar los datos manualmente.
4. Alcance
Incluye
Carga y validación de un archivo CSV de ventas.
Segmentación de clientes con K-Means.
Predicción de la probabilidad de recompra por cliente.
Panel con gráficas y acciones sugeridas por segmento.
Exportación de los resultados en CSV.
No incluye
Autenticación ni cuentas de usuario.
Conexión con redes sociales, CRM o cualquier servicio externo.
Datos reales que identifiquen a personas.
Envío automático de mensajes u ofertas a los clientes.
Aplicación móvil.
Base de datos relacional (se usa JSON, salvo que la documentación del proyecto exija lo contrario).
5. Requisitos funcionales
RF-01 — Cargar archivo CSV
Descripción: El sistema permite seleccionar un archivo CSV de ventas, lo valida y muestra un resumen de su contenido.
Entrada: Archivo .csv con las columnas id_cliente, fecha_compra, monto y producto.
Salida: Confirmación con el total de filas y de clientes únicos, o un mensaje de error claro.
RF-02 — Segmentar clientes
Descripción: El sistema calcula la recencia, frecuencia y monto total de cada cliente y los agrupa con K-Means, asignando a cada segmento un nombre descriptivo.
Entrada: Datos cargados y número de segmentos k (por defecto 3).
Salida: Cada cliente asignado a un segmento, y un resumen por segmento con cantidad de clientes, frecuencia, monto promedio y días desde la última compra.
RF-03 — Predecir recompra
Descripción: El sistema estima la probabilidad de que cada cliente vuelva a comprar en los 30 días siguientes a la fecha de corte, usando regresión logística.
Entrada: Datos cargados y segmentados.
Salida: Probabilidad de recompra entre 0 % y 100 % por cliente, junto con un aviso de que es una estimación y puede ser errónea.
RF-04 — Mostrar panel de resultados
Descripción: El sistema presenta los resultados con gráficas (distribución de clientes por segmento, ventas por segmento y distribución de probabilidades) y una tabla de acciones sugeridas por segmento.
Entrada: Resultados de segmentación y predicción.
Salida: Panel visual con gráficas, tablas y acciones sugeridas.
RF-05 — Exportar resultados
Descripción: El sistema permite descargar los resultados en un archivo CSV.
Entrada: Acción del usuario sobre el botón de exportar.
Salida: Archivo CSV con id_cliente, segmento y probabilidad_recompra por cada cliente.
6. Requisitos no funcionales
RNF-01 (Rendimiento): procesar un CSV de hasta 10.000 filas (segmentación y predicción) en menos de 10 segundos en un computador personal.
RNF-02 (Seguridad): procesar todo de forma local, sin servicios externos; rechazar archivos con columnas de datos personales y archivos de más de 5 MB.
RNF-03 (Usabilidad): usar lenguaje claro en español y sin términos técnicos, con mensajes de error comprensibles; completar el flujo en un máximo de 3 pantallas.
RNF-04 (Mantenibilidad): código modular con comentarios en español, acceso a datos solo a través de repositorio_datos.py y al menos una prueba por función principal.
RNF-05 (Compatibilidad): funcionar en versiones recientes de Chrome, Firefox y Edge; backend compatible con Python 3.10 o superior.
7. Tecnologías
Tecnología	Función	Obligatoria
Python	Lenguaje del backend	Sí
FastAPI	API REST	Sí
pandas	Limpieza y análisis de datos	Sí
scikit-learn	K-Means y regresión logística	Sí
JSON	Almacenamiento de datos	Sí
React	Interfaz web	Sí
Recharts o Chart.js	Gráficas del panel (se elige una)	Sí
Git y GitHub	Control de versiones	Sí
pytest	Pruebas automáticas del backend	No (sugerida)
8. Arquitectura propuesta
Estilo arquitectónico: cliente-servidor en capas.
Motivo: separa la interfaz de la lógica de negocio, como exige la constitución, y permite cambiar el almacenamiento JSON por una base de datos sin afectar el resto del sistema.
Componentes principales: frontend React, API FastAPI, servicios de carga, segmentación y predicción, repositorio de datos (repositorio_datos.py) y almacenamiento JSON.

Nota: la arquitectura técnica detallada se desarrolla en PLAN.md.

9. Estructura inicial de carpetas
text
SegmentIA/
├── CONSTITUTION.md
├── PROJECT_SPEC.md
├── PLAN.md
├── TASKS.md
├── README.md
├── backend/
│   ├── api/
│   ├── servicios/
│   ├── modelos/
│   ├── repositorio/
│   ├── datos/
│   └── pruebas/
└── frontend/
    ├── componentes/
    ├── paginas/
    └── servicios/
10. Módulos
Módulo 1 — Carga y validación de datos
Responsabilidad: Leer el CSV y comprobar que cumple el formato permitido.
Funciones: leer archivo, validar columnas y tipos de dato, rechazar columnas de datos personales y limitar el tamaño.
Requisitos relacionados: RF-01
Módulo 2 — Segmentación
Responsabilidad: Agrupar a los clientes según su comportamiento de compra.
Funciones: calcular recencia, frecuencia y monto total, aplicar K-Means y asignar nombres descriptivos a los segmentos.
Requisitos relacionados: RF-02
Módulo 3 — Predicción
Responsabilidad: Estimar la probabilidad de recompra de cada cliente.
Funciones: construir las variables, entrenar la regresión logística y calcular la probabilidad por cliente.
Requisitos relacionados: RF-03
Módulo 4 — Repositorio de datos
Responsabilidad: Ser la única capa que lee y escribe los archivos JSON.
Funciones: guardar y recuperar datos cargados, segmentos y predicciones.
Requisitos relacionados: RF-01, RF-02, RF-03, RF-05
Módulo 5 — API
Responsabilidad: Exponer los servicios del backend al frontend mediante endpoints REST.
Funciones: recibir el archivo, ejecutar segmentación y predicción, entregar resultados y generar la exportación.
Requisitos relacionados: RF-01 a RF-05
Módulo 6 — Interfaz web (React)
Responsabilidad: Mostrar las pantallas y los resultados al usuario.
Funciones: selector de archivo, tablas, gráficas, acciones sugeridas y botón de exportar.
Requisitos relacionados: RF-04, RF-05
11. Entidades y datos principales
Entidad o dato	Atributo	Tipo	Propósito
Venta	id_cliente	Texto	Identificador anónimo del cliente
Venta	fecha_compra	Fecha (AAAA-MM-DD)	Momento en que se realizó la compra
Venta	monto	Decimal	Valor de la compra
Venta	producto	Texto	Producto comprado
Cliente	recencia	Entero (días)	Días desde su última compra
Cliente	frecuencia	Entero	Número de compras realizadas
Cliente	monto_total	Decimal	Gasto acumulado del cliente
Cliente	segmento	Texto	Grupo asignado por K-Means
Cliente	probabilidad_recompra	Decimal (0 a 1)	Probabilidad estimada de volver a comprar
Segmento	nombre	Texto	Etiqueta descriptiva (por ejemplo, Frecuentes o En riesgo)
Segmento	cantidad_clientes	Entero	Tamaño del grupo
Segmento	accion_sugerida	Texto	Recomendación para ese grupo
12. Gestión de estado
Estados que cambian: archivo cargado, resultados de segmentación, resultados de predicción, y estado de la interfaz (cargando, error o completado).
Cómo se administrarán: en el frontend con el estado de React (useState); en el backend, los resultados se guardan en JSON mediante el repositorio de datos.
Si no aplica: no se usa una librería de estado global porque el flujo es simple y de un solo usuario.
13. Interfaz de usuario
Tipo: web.
Pantalla 1 — Carga de datos: selector de archivo, botón Analizar, resumen de filas y clientes únicos, y mensajes de error.
Pantalla 2 — Segmentos: tabla resumen por segmento, gráfica de distribución de clientes y acción sugerida para cada grupo.
Pantalla 3 — Predicciones: tabla de clientes con su probabilidad de recompra, gráfica de distribución, aviso de estimación y botón de exportar.
Accesibilidad básica: contraste suficiente, textos legibles, etiquetas en los campos, navegación con teclado y no depender solo del color para transmitir información.
14. Navegación y flujo
El usuario selecciona un archivo CSV.
El sistema valida el formato, las columnas y el tamaño.
El sistema calcula las variables, segmenta a los clientes y predice la recompra.
La interfaz muestra los segmentos, las predicciones y las acciones sugeridas.
El usuario exporta los resultados (opcional).

Resumen: cargar CSV → validar → segmentar y predecir → visualizar → exportar.

15. Persistencia de datos
Datos que deben guardarse: datos de ventas cargados, segmentos y predicciones.
Ubicación: archivos JSON en backend/datos/.
Duración: hasta que el usuario cargue un nuevo archivo, que reemplaza a los anteriores.
Protección: solo se guardan datos anonimizados; la carpeta de datos se excluye del repositorio con .gitignore; no se almacenan datos personales.
16. Reglas de negocio
RN-01: cada cliente se identifica solo con un id_cliente anónimo; el sistema no acepta columnas con nombres, documentos, teléfonos, correos ni direcciones.
RN-02: el número de segmentos k debe estar entre 2 y 6 (por defecto 3) y no puede superar el número de clientes únicos.
RN-03: toda probabilidad se muestra con un aviso de que es una estimación y puede ser errónea.
RN-04: género, zona e ingresos no se usan como variables para segmentar ni predecir.
RN-05: se considera recompra cuando el cliente realiza una nueva compra en los 30 días siguientes a la fecha de corte.
17. Restricciones negativas

El sistema NO debe:

Solicitar, almacenar ni mostrar datos personales.
Enviar datos a servicios externos.
Usar género, zona o ingresos como criterio de decisión.
Presentar predicciones como certezas.
Enviar ofertas o mensajes automáticos a los clientes.
Incentivar compras impulsivas.
Agregar autenticación ni base de datos relacional, salvo que la documentación del proyecto lo exija explícitamente.
18. Manejo de errores
Situación	Comportamiento esperado
El archivo no es CSV	Mostrar: «El archivo debe tener formato .csv».
El archivo está vacío	Mostrar: «El archivo no contiene datos».
Faltan columnas requeridas	Indicar cuáles columnas faltan.
El archivo trae columnas de datos personales	Rechazar el archivo y explicar que solo se admiten datos anonimizados.
Fechas o montos con formato inválido	Indicar la columna y la fila con el problema.
El archivo supera los 5 MB	Rechazar el archivo e indicar el tamaño máximo permitido.
Hay menos clientes que segmentos	Pedir más datos o un valor de k menor.
Falla interna del servidor	Mostrar un mensaje general sin detalles internos y registrar el error.
19. Criterios de aceptación
CA-01: al cargar un CSV válido con 100 clientes, el sistema muestra el total de filas y 100 clientes únicos.
CA-02: con k = 3, cada cliente queda asignado a exactamente un segmento y la suma de clientes de los tres segmentos es igual al total.
CA-03: cada cliente muestra una probabilidad entre 0 % y 100 % junto con el aviso de estimación.
CA-04: un CSV con una columna como nombre o correo es rechazado con un mensaje claro y no se guarda nada.
CA-05: el archivo exportado contiene una fila por cliente con id_cliente, segmento y probabilidad_recompra.
CA-06: un CSV de 10.000 filas se procesa en menos de 10 segundos.

Aclaración: estos criterios comprueban que el sistema funciona como se describe; no garantizan que las predicciones sean acertadas.

20. Casos de prueba
ID	Requisito	Escenario	Resultado esperado
CP-01	RF-01	Cargar un CSV válido	Se muestra el total de filas y de clientes únicos
CP-02	RF-01	Cargar un archivo .txt	Error de formato
CP-03	RF-01	CSV sin la columna monto	Error que indica la columna faltante
CP-04	RN-01	CSV con una columna correo	Archivo rechazado y nada guardado
CP-05	RF-02	Segmentar con k = 3	Tres segmentos y suma igual al total de clientes
CP-06	RN-02	k mayor que el número de clientes	Error que pide un k menor
CP-07	RF-03	Predecir la recompra	Probabilidades entre 0 y 1 con aviso de estimación
CP-08	RF-04	Abrir el panel	Aparecen las gráficas y la tabla de acciones
CP-09	RF-05	Exportar los resultados	CSV con id_cliente, segmento y probabilidad
CP-10	RNF-01	Procesar 10.000 filas	Tiempo menor a 10 segundos
21. Instrucciones para la IA
Leer CONSTITUTION.md y este documento.
Respetar el alcance y las tecnologías autorizadas.
No inventar funcionalidades ni dependencias.
Preguntar ante contradicciones.
Desarrollar las tareas de TASKS.md una por una.
Explicar los cambios y relacionarlos con los requisitos.
Reportar por separado las pruebas ejecutadas y las pendientes.
Acceder a los datos solo a través de repositorio_datos.py.
22. Orden recomendado de implementación
Preparación: repositorio SegmentIA, ramas, estructura de carpetas, entornos de Python y React, y CSV sintético de prueba.
Backend: repositorio de datos, carga y validación (RF-01), segmentación (RF-02) y predicción (RF-03).
API e interfaz: endpoints, pantallas, panel y exportación (RF-04 y RF-05).
Pruebas: casos CP-01 a CP-10 y verificación de rendimiento.
Documentación: README, PLAN.md, TASKS.md y registro de errores y limitaciones conocidos.
23. Resultado esperado

Una aplicación web que se ejecuta de forma local. El dueño de un negocio la abre en el navegador, carga un CSV de ventas sintético y, en pocos segundos, ve a sus clientes agrupados en tres segmentos con nombres como Frecuentes, Ocasionales y En riesgo, cada uno con una acción sugerida. También ve la probabilidad de recompra de cada cliente con un aviso de que es una estimación, y puede exportar todo en un archivo CSV.

24. Definición de terminado
[ ] Requisitos obligatorios implementados.
[ ] Restricciones respetadas.
[ ] Criterios de aceptación verificados.
[ ] Casos de prueba documentados.
[ ] Errores y limitaciones conocidos registrados.
[ ] Código y documentación disponibles.
25. Registro de cambios
Versión	Fecha	Modificación	Responsable
1.0	2026-11-28	Especificación inicial	Juan José Osorio Garces
CONSTITUTION.md — SegmentIA

Etapa SDD: 1. Constitución
Propósito: definir reglas y restricciones para el equipo y los agentes de IA.

Campo	Valor
Proyecto	SegmentIA
Versión	1.0
Responsable	Juan José Osorio Garces
Fecha	2026-11-28
Estado	Borrador
1. Propósito

Esta constitución define las reglas, tecnologías y restricciones que deben seguirse al desarrollar SegmentIA, una aplicación que segmenta clientes de pequeños negocios y predice su probabilidad de compra. Aplica al desarrollador responsable y a cualquier agente de IA que colabore en el proyecto.

2. Tecnologías obligatorias
Tecnología	Uso	Justificación
Python	Lenguaje del backend	Estándar en ciencia de datos y requisito del proyecto
FastAPI	API REST	Ligero, rápido de aprender y con documentación automática
pandas	Limpieza y análisis de datos	Manejo eficiente de datos tabulares y archivos CSV
scikit-learn	Segmentación (K-Means) y predicción (regresión logística)	Modelos sencillos y fáciles de explicar
JSON	Almacenamiento de datos	Suficiente para el alcance actual; se usará una base de datos real solo si la documentación lo exige explícitamente
React	Frontend	Tecnología que el desarrollador ya domina
Recharts o Chart.js	Gráficas del panel	Integración sencilla con React
Git y GitHub	Control de versiones	Seguimiento de cambios y respaldo del código
3. Principios de desarrollo
Organización modular: el código se divide en módulos independientes (API, servicios, modelos de ML, acceso a datos).
Separación de responsabilidades: el frontend no contiene lógica de segmentación ni de predicción; esa lógica vive solo en el backend. Los endpoints no acceden directamente a los archivos JSON.
Acceso a datos centralizado: todo acceso a JSON pasa por una única capa (repositorio_datos.py), para poder cambiarla por una base de datos sin afectar el resto del código.
Manejo de errores: los errores se capturan y se devuelven con mensajes claros al usuario, sin exponer detalles internos.
Pruebas y documentación: cada función principal debe tener al menos una prueba, y el código se documenta con comentarios en español.
4. Convenciones de programación
Elemento	Convención
Archivos	snake_case en el backend (servicio_segmentacion.py) y PascalCase para componentes React (PanelSegmentos.jsx).
Variables y funciones	snake_case en Python y camelCase en JavaScript, con nombres descriptivos en español.
Clases y módulos	PascalCase para clases; módulos con nombre corto y en minúsculas.
Comentarios	En español, explicando el propósito de cada función y las decisiones no evidentes.
Estructura	backend/ (api/, servicios/, modelos/, repositorio/, datos/, pruebas/) y frontend/ (componentes/, paginas/, servicios/).
5. Restricciones no negociables

El proyecto NO debe:

Usar ni almacenar datos reales de personas; solo datos sintéticos o anonimizados.
Enviar datos a servicios externos ni a APIs de terceros.
Usar género, zona o ingresos como criterio de decisión para segmentar o predecir, para evitar sesgos.
Presentar predicciones como certezas: siempre debe indicar que pueden ser erróneas.
Incentivar compras impulsivas ni manipular al cliente final.
Agregar funcionalidades fuera de lo definido en PROJECT_SPEC.md.
6. Seguridad y privacidad
Aspecto	Regla
Datos tratados	Historial de compras sintético (fecha, monto, producto y frecuencia) asociado a un identificador anónimo.
Datos que no se deben guardar	Nombres, cédulas, teléfonos, correos, direcciones ni cualquier dato que identifique a una persona.
Validaciones obligatorias	Validar el formato y las columnas del CSV cargado, rechazar archivos vacíos o con tipos de dato incorrectos, y limitar el tamaño del archivo.
Servicios externos permitidos	No. Todo el procesamiento se hace localmente.
Secretos y credenciales	Si llegara a haber configuración sensible, va en variables de entorno o en un archivo .env incluido en .gitignore; nunca se sube al repositorio.
7. Reglas para el uso de IA
Leer CONSTITUTION.md y PROJECT_SPEC.md antes de implementar.
Respetar las tecnologías y restricciones aprobadas.
No agregar funcionalidades por iniciativa propia.
Solicitar aclaraciones ante contradicciones o decisiones importantes sin resolver.
Trabajar en una tarea verificable a la vez.
Explicar los archivos creados o modificados.
No declarar pruebas exitosas sin evidencia de ejecución.
Informar riesgos, limitaciones y decisiones técnicas.
Escribir los comentarios del código en español.
No usar datos reales de personas, ni siquiera como ejemplo.
8. Control de versiones
Elemento	Definición
Repositorio	SegmentIA (GitHub)
Ramas	main (versión estable), develop (integración) y feature/SegmentIA (desarrollo de funcionalidades).
Commits	Formato tipo: descripción en español. Ejemplos: feat: agrega carga de archivo CSV · fix: corrige validación de columnas.
Revisiones	Juan José Osorio Garces revisa y aprueba todos los cambios, incluido lo generado por la IA, antes de unirlos a develop.
9. Gestión de cambios
Registrar la modificación propuesta.
Justificarla.
Evaluar su impacto en especificación, plan y pruebas.
Obtener aprobación.
Actualizar los archivos afectados.
Fecha	Regla modificada	Justificación	Aprobó
—	—	—	—
10. Checklist de aprobación
[x] Tecnologías definidas.
[x] Principios y convenciones documentados.
[x] Restricciones explícitas.
[x] Seguridad y privacidad consideradas.
[ ] Reglas para la IA aprobadas.
[ ] Constitución revisada por el equipo.

Estado final: Borrador
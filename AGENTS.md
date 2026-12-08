AGENTS.md — SegmentIA

Instrucciones para los agentes de IA (Kilo Code) que trabajen en este repositorio.

Antes de empezar

Leer siempre, en este orden:

CONSTITUTION.md — reglas y restricciones.
PROJECT_SPEC.md — qué se construye y cómo se comprueba.
PLAN.md — cómo se implementa.
TASKS.md — lista de tareas T01 a T16.
Reglas de trabajo
Trabajar una sola tarea de TASKS.md a la vez: solo la que pida el responsable.
Respetar el orden y las dependencias entre tareas.
No agregar funcionalidades, dependencias, carpetas ni archivos que no estén en PROJECT_SPEC.md o PLAN.md.
Si hay una contradicción o una decisión sin resolver, preguntar antes de implementar.
Explicar qué archivos se crearon o modificaron y relacionarlos con los requisitos (RF, RNF, RN).
No declarar que una prueba pasó sin ejecutarla y mostrar la salida real.
Informar riesgos, limitaciones y decisiones técnicas.
No hacer commit ni push: el responsable revisa y los hace él.
Convenciones de código
Comentarios en español, explicando el propósito de cada función y las decisiones no evidentes.
Nombres descriptivos en español.
Python: snake_case en archivos, variables y funciones; PascalCase en clases.
JavaScript/React: camelCase en variables y funciones; PascalCase en componentes (PanelSegmentos.jsx).
Mensajes de error claros, en español y sin detalles internos.
Restricciones que nunca se rompen
Todo acceso a los archivos JSON pasa por backend/repositorio/repositorio_datos.py.
El frontend no contiene lógica de segmentación ni de predicción.
Solo datos sintéticos o anonimizados; nunca datos personales.
Sin servicios externos: todo se procesa de forma local.
Género, zona e ingresos no se usan para segmentar ni predecir.
Las predicciones siempre se muestran con el aviso de que son estimaciones.
Entorno
Sistema: Windows con PowerShell.
Backend: Python 3.10 o superior, entorno virtual en backend/venv. Ejecutar desde backend/:
Servidor: uvicorn main:app --reload
Pruebas: pytest
Frontend: React con Vite en frontend/. Ejecutar desde frontend/: npm run dev.
- En Windows PowerShell 5.1 no existe `&&`: encadena comandos con `;` o ejecútalos por separado. No uses `touch` ni expansión con llaves `{a,b}`.
Al terminar una tarea

Indicar el criterio de finalización de la tarea y la evidencia (salida de pruebas, captura o archivo) para que el responsable la valide y actualice TASKS.md.
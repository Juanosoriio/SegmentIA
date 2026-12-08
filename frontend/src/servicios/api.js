// Servicio centralizado de llamadas a la API del backend de SegmentIA.
// Toda la comunicación HTTP del frontend pasa por aquí, para que la
// lógica de red no se mezcle con la interfaz (separación de responsabilidades).

// Dirección base del backend local. Se usa 127.0.0.1:8000, que es el
// origen por defecto de uvicorn en el entorno de desarrollo.
const URL_BASE = 'http://127.0.0.1:8000'

// Función auxiliar que convierte una respuesta HTTP no exitosa en un Error
// legible. El backend documenta el campo de error como "detalle"; por eso
// se intenta leer ese campo del JSON. Si no existe, se usa un mensaje
// general para no mostrar detalles internos al usuario.
async function convertirError(respuesta) {
  let mensaje = 'Ocurrió un error inesperado. Intenta de nuevo.'
  try {
    const datos = await respuesta.json()
    // Prioridad de lectura del mensaje de error: primero "detalle" (campo
    // documentado por el backend) y luego "detail" (clave por defecto de
    // FastAPI). Si no existe ninguno, se conserva el mensaje general.
    if (datos && typeof datos.detalle === 'string') {
      mensaje = datos.detalle
    } else if (datos && typeof datos.detail === 'string') {
      mensaje = datos.detail
    }
  } catch {
    // Si la respuesta no es JSON, se conserva el mensaje general.
  }
  return new Error(mensaje)
}

// Carga un archivo CSV en el backend.
// - Recibe: el archivo seleccionado por el usuario (objeto File).
// - Envía: POST /api/datos con el archivo en el campo multipart "file".
// - Devuelve: el resumen { filas, clientes_unicos } cuando la carga es válida.
// - Lanza: un Error con el mensaje del backend si la respuesta no es OK.
export async function cargarDatos(archivo) {
  // Se construye el formulario multipart con el campo exacto "file".
  const formulario = new FormData()
  formulario.append('file', archivo)

  const respuesta = await fetch(`${URL_BASE}/api/datos`, {
    method: 'POST',
    body: formulario,
  })

  if (!respuesta.ok) {
    throw await convertirError(respuesta)
  }

  return await respuesta.json()
}

// Ejecuta el análisis (segmentación y predicción) con el número de grupos k.
// - Recibe: el valor de k elegido por el usuario.
// - Envía: POST /api/analisis con un cuerpo JSON { "k": valor }.
// - Devuelve: el resultado completo del análisis (RespuestaAnalisis).
// - Lanza: un Error con el mensaje del backend si la respuesta no es OK.
export async function ejecutarAnalisis(k) {
  const respuesta = await fetch(`${URL_BASE}/api/analisis`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ k }),
  })

  if (!respuesta.ok) {
    throw await convertirError(respuesta)
  }

  return await respuesta.json()
}
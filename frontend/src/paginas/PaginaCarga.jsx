// Página de Carga de datos (Pantalla 1 de la interfaz).
// Mantiene los estados de la pantalla, integra el componente SelectorArchivo
// y coordina las llamadas a la API. El flujo de Analizar se conserva:
// cargarDatos -> guardar resumen -> ejecutarAnalisis. Al terminar, guarda la
// RespuestaAnalisis completa en el estado global (App) y habilita navegar a
// la pantalla de Segmentos.

import { useState } from 'react'

import SelectorArchivo from '../componentes/SelectorArchivo'
import { cargarDatos, ejecutarAnalisis } from '../servicios/api'
// Estilos de la tarjeta principal y la marca.
import '../App.css'

// Recibe por props:
// - onAnalisisCompleto: guarda la RespuestaAnalisis en el estado global.
// - onIrSegmentos: navega a la pantalla de Segmentos.
function PaginaCarga({ onAnalisisCompleto, onIrSegmentos }) {
  // Estado del archivo CSV seleccionado por el usuario.
  const [archivo, setArchivo] = useState(null)
  // Estado del número de grupos k (por defecto 3, según la especificación).
  const [k, setK] = useState(3)
  // Indica si hay una operación en curso (carga o análisis).
  const [cargando, setCargando] = useState(false)
  // Mensaje de error visible para el usuario (o null si no hay error).
  const [error, setError] = useState(null)
  // Resumen devuelto por la carga: { filas, clientes_unicos } (o null).
  const [resumen, setResumen] = useState(null)
  // Indica que el análisis terminó y ya se puede navegar a Segmentos.
  const [listoParaSegmentos, setListoParaSegmentos] = useState(false)

  // Maneja el cambio de archivo: guarda el archivo y limpia el resumen previo.
  function manejarCambioArchivo(nuevoArchivo) {
    setArchivo(nuevoArchivo)
    setResumen(null)
    setError(null)
    setListoParaSegmentos(false)
  }

  // Maneja el cambio de k: guarda el nuevo valor.
  function manejarCambioK(nuevoK) {
    setK(nuevoK)
  }

  // Acción del botón Analizar:
  // 1. Llama a cargarDatos y guarda el resumen.
  // 2. Llama a ejecutarAnalisis y guarda la RespuestaAnalisis completa.
  // 3. Muestra éxito o error según el resultado.
  async function manejarAnalizar() {
    // Si no hay archivo, se muestra un mensaje claro sin llamar a la API.
    if (!archivo) {
      setError('Selecciona un archivo CSV antes de continuar.')
      return
    }

    setCargando(true)
    setError(null)
    setResumen(null)
    setListoParaSegmentos(false)

    try {
      // Paso 1: cargar el archivo y obtener el resumen.
      const resultadoCarga = await cargarDatos(archivo)
      setResumen(resultadoCarga)

      // Paso 2: ejecutar el análisis con el k elegido y guardar el resultado.
      const resultadoAnalisis = await ejecutarAnalisis(k)
      if (onAnalisisCompleto) {
        onAnalisisCompleto(resultadoAnalisis)
      }
      setListoParaSegmentos(true)

      // Éxito: el resumen ya se muestra; no hay error.
    } catch (errorDetectado) {
      // Se muestra el mensaje de error devuelto por la API o uno general.
      setError(errorDetectado.message)
    } finally {
      setCargando(false)
    }
  }

  return (
    <div className="pagina-carga">
      <div className="tarjeta">
        {/* Identidad principal de la aplicación. */}
        <header className="encabezado">
          <span className="marca">SegmentIA</span>
          <span className="lema">Segmentación inteligente de clientes</span>
        </header>

        {/* Título y subtítulo de la pantalla. */}
        <h1 className="titulo">Carga tus ventas</h1>
        <p className="subtitulo">
          Sube el archivo de ventas para analizar a tus clientes.
        </p>

        {/* Controles y estados (selección, k, botón, éxito y error). */}
        <SelectorArchivo
          archivo={archivo}
          k={k}
          cargando={cargando}
          error={error}
          resumen={resumen}
          onArchivoChange={manejarCambioArchivo}
          onKChange={manejarCambioK}
          onAnalizar={manejarAnalizar}
          listoParaSegmentos={listoParaSegmentos}
          onIrSegmentos={onIrSegmentos}
        />
      </div>
    </div>
  )
}

export default PaginaCarga
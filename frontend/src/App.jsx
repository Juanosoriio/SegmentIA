// Componente raíz de la aplicación.
// Mantiene el estado global de navegación (pantalla), los resultados del
// análisis (RespuestaAnalisis) y una clave de reinicio para forzar una
// pantalla de Carga limpia cuando se pide un "Nuevo análisis".
// Las pantallas se mantienen montadas (se ocultan con display) para conservar
// el estado de Carga (archivo, resumen y "listo") al navegar entre pantallas.

import { useState } from 'react'

import PaginaCarga from './paginas/PaginaCarga'
import PaginaPredicciones from './paginas/PaginaPredicciones'
import PaginaSegmentos from './paginas/PaginaSegmentos'

function App() {
  // Pantalla actual: "carga", "segmentos" o "predicciones".
  const [pantalla, setPantalla] = useState('carga')
  // Resultado completo del análisis (RespuestaAnalisis) o null.
  const [resultados, setResultados] = useState(null)
  // Clave que cambia para reiniciar (remontar) la pantalla de Carga.
  const [claveReinicio, setClaveReinicio] = useState(0)

  // Nuevo análisis: limpia resultados y reinicia la pantalla de Carga.
  function nuevoAnalisis() {
    setResultados(null)
    setClaveReinicio((valor) => valor + 1)
    setPantalla('carga')
  }

  return (
    <>
      {/* Pantalla de Carga: se mantiene montada para conservar su estado. */}
      <div style={{ display: pantalla === 'carga' ? 'block' : 'none' }}>
        <PaginaCarga
          key={claveReinicio}
          onAnalisisCompleto={(resultado) => setResultados(resultado)}
          onIrSegmentos={() => setPantalla('segmentos')}
        />
      </div>

      {/* Pantalla de Segmentos. */}
      <div style={{ display: pantalla === 'segmentos' ? 'block' : 'none' }}>
        <PaginaSegmentos
          resultados={resultados}
          onVolver={() => setPantalla('carga')}
          onNuevoAnalisis={nuevoAnalisis}
          onIrPredicciones={() => setPantalla('predicciones')}
        />
      </div>

      {/* Pantalla de Predicciones. */}
      <div style={{ display: pantalla === 'predicciones' ? 'block' : 'none' }}>
        <PaginaPredicciones
          resultados={resultados}
          onVolverSegmentos={() => setPantalla('segmentos')}
          onNuevoAnalisis={nuevoAnalisis}
        />
      </div>
    </>
  )
}

export default App
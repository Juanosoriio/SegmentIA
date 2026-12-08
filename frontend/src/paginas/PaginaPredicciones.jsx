// Página de Predicciones (Pantalla 3) — T12 Fase 2.
// Muestra barra de acciones, KPIs, aviso de estimación, gráfica de
// distribución de probabilidades y tabla por cliente. Incluye la exportación
// de resultados mediante GET /api/exportar (descarga resultados.csv).

import { useState } from 'react'

import AvisoEstimacion from '../componentes/AvisoEstimacion'
import GraficaProbabilidades from '../componentes/GraficaProbabilidades'
import TablaPredicciones from '../componentes/TablaPredicciones'

// URL del endpoint de exportación (mismo backend local que el resto de la API).
const URL_EXPORTAR = 'http://127.0.0.1:8000/api/exportar'

// Recibe por props:
// - resultados: RespuestaAnalisis completa (o null si no hay análisis).
// - onVolverSegmentos: regresa a la pantalla de Segmentos.
// - onNuevoAnalisis: limpia todo y vuelve a una Carga inicial.
function PaginaPredicciones({
  resultados,
  onVolverSegmentos,
  onNuevoAnalisis,
}) {
  // Indica si la exportación está en curso.
  const [exportando, setExportando] = useState(false)
  // Mensaje de éxito de exportación (o null).
  const [exportacionOk, setExportacionOk] = useState(false)
  // Mensaje de error de exportación (o null).
  const [errorExport, setErrorExport] = useState(null)

  const clientes = resultados?.clientes ?? []
  const totalClientes = clientes.length

  // Probabilidad media (0 si no hay clientes).
  const probabilidadMedia =
    totalClientes > 0
      ? clientes.reduce(
          (suma, cliente) => suma + cliente.probabilidad_recompra,
          0,
        ) / totalClientes
      : 0

  // Conteo por nivel de probabilidad.
  const alta = clientes.filter((c) => c.probabilidad_recompra > 0.7).length
  const baja = clientes.filter((c) => c.probabilidad_recompra < 0.4).length

  // Descarga el CSV de resultados desde el backend.
  async function exportarResultados() {
    setExportando(true)
    setExportacionOk(false)
    setErrorExport(null)
    try {
      const respuesta = await fetch(URL_EXPORTAR)
      if (!respuesta.ok) {
        throw new Error('No se pudieron exportar los resultados.')
      }
      const archivo = await respuesta.blob()
      const url = URL.createObjectURL(archivo)
      const enlace = document.createElement('a')
      enlace.href = url
      enlace.download = 'resultados.csv'
      enlace.click()
      URL.revokeObjectURL(url)
      setExportacionOk(true)
    } catch (errorDetectado) {
      setErrorExport(errorDetectado.message)
    } finally {
      setExportando(false)
    }
  }

  return (
    <div className="pagina-carga" style={{ maxWidth: '960px' }}>
      <div className="tarjeta">
        {/* Barra de acciones en la parte superior. */}
        <div className="barra-acciones" aria-label="Acciones">
          <button
            type="button"
            className="boton-analizar"
            onClick={onVolverSegmentos}
          >
            ← Volver a Segmentos
          </button>
          <button
            type="button"
            className="boton-analizar"
            onClick={onNuevoAnalisis}
          >
            ↻ Nuevo análisis
          </button>
          <button
            type="button"
            className="boton-analizar"
            onClick={exportarResultados}
            disabled={exportando}
          >
            {exportando ? 'Exportando...' : '⬇ Exportar resultados'}
          </button>
        </div>

        {/* Identidad principal de la aplicación. */}
        <header className="encabezado">
          <span className="marca">SegmentIA</span>
          <span className="lema">Segmentación inteligente de clientes</span>
        </header>

        {/* Título y subtítulo de la pantalla. */}
        <h1 className="titulo">Predicciones de recompra</h1>
        <p className="subtitulo">
          Probabilidad de que cada cliente vuelva a comprar.
        </p>

        {/* KPIs principales. */}
        <div className="metricas">
          <div className="metrica">
            <span className="valor-metrica">{totalClientes}</span>
            <span className="etiqueta-metrica">Clientes analizados</span>
          </div>
          <div className="metrica">
            <span className="valor-metrica">
              {(probabilidadMedia * 100).toFixed(1)}%
            </span>
            <span className="etiqueta-metrica">Probabilidad media</span>
          </div>
          <div className="metrica">
            <span className="valor-metrica">{alta}</span>
            <span className="etiqueta-metrica">Clientes alta probabilidad</span>
          </div>
          <div className="metrica">
            <span className="valor-metrica">{baja}</span>
            <span className="etiqueta-metrica">Clientes baja probabilidad</span>
          </div>
        </div>

        {/* Aviso de estimación recibido desde la API. */}
        <div style={{ marginTop: '20px' }}>
          <AvisoEstimacion aviso={resultados?.aviso} />
        </div>

        {/* Gráfica y tabla. */}
        <div style={{ display: 'grid', gap: '20px', marginTop: '20px' }}>
          <GraficaProbabilidades clientes={clientes} />
          <TablaPredicciones clientes={clientes} />
        </div>

        {/* Mensaje de éxito de exportación. */}
        {exportacionOk ? (
          <div className="tarjeta-exito" role="status" style={{ marginTop: '20px' }}>
            <p className="titulo-exito">
              <span className="icono" aria-hidden="true">
                ✅
              </span>
              Exportación completada
            </p>
          </div>
        ) : null}

        {/* Mensaje de error de exportación. */}
        {errorExport ? (
          <div
            className="tarjeta-error"
            role="alert"
            style={{ marginTop: '20px' }}
          >
            <p className="titulo-error">
              <span className="icono" aria-hidden="true">
                ⚠
              </span>
              Error exportando resultados
            </p>
            <p className="mensaje-error">{errorExport}</p>
          </div>
        ) : null}
      </div>
    </div>
  )
}

export default PaginaPredicciones
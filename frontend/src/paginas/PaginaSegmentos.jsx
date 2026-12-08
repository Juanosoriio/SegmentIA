// Página de Segmentos (Pantalla 2 de la interfaz) — dashboard.
// Muestra el título, las métricas básicas, las gráficas y la tabla resumen
// por segmento a partir de la RespuestaAnalisis. Incluye las acciones de
// navegación en la parte superior: "← Volver" y "↻ Nuevo análisis".

import GraficaSegmentos from '../componentes/GraficaSegmentos'
import TablaSegmentos from '../componentes/TablaSegmentos'

// Recibe por props:
// - resultados: RespuestaAnalisis completa (o null si aún no hay análisis).
// - onVolver: regresa a Carga conservando archivo, resumen y resultados.
// - onNuevoAnalisis: limpia todo y vuelve a una Carga inicial.
// - onIrPredicciones: navega a la pantalla de Predicciones.
function PaginaSegmentos({
  resultados,
  onVolver,
  onNuevoAnalisis,
  onIrPredicciones,
}) {
  // Resumen por segmento (lista segura si no hay resultados).
  const resumen = resultados?.resumen ?? []

  return (
    <div className="pagina-carga" style={{ maxWidth: '960px' }}>
      <div className="tarjeta">
        {/* Acciones de navegación en la parte superior. */}
        <div className="barra-acciones" aria-label="Acciones">
          <button type="button" className="boton-analizar" onClick={onVolver}>
            ← Volver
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
            onClick={onIrPredicciones}
          >
            Ver predicciones →
          </button>
        </div>

        {/* Identidad principal de la aplicación. */}
        <header className="encabezado">
          <span className="marca">SegmentIA</span>
          <span className="lema">Segmentación inteligente de clientes</span>
        </header>

        {/* Título y subtítulo de la pantalla. */}
        <h1 className="titulo">Segmentos de clientes</h1>
        <p className="subtitulo">
          Así se agrupan tus clientes según sus compras.
        </p>

        {/* Métricas básicas cuando existen resultados. */}
        {resultados ? (
          <div className="metricas">
            <div className="metrica">
              <span className="valor-metrica">{resultados.fecha_corte}</span>
              <span className="etiqueta-metrica">Fecha de corte</span>
            </div>
            <div className="metrica">
              <span className="valor-metrica">{resultados.k}</span>
              <span className="etiqueta-metrica">Grupos (k)</span>
            </div>
            <div className="metrica">
              <span className="valor-metrica">
                {resultados.clientes_entrenamiento}
              </span>
              <span className="etiqueta-metrica">Clientes analizados</span>
            </div>
          </div>
        ) : (
          <p className="subtitulo">
            Aún no hay resultados. Carga y analiza un archivo primero.
          </p>
        )}

        {/* Gráficas y tabla solo cuando hay resultados. */}
        {resultados ? (
          <div style={{ display: 'grid', gap: '20px', marginTop: '20px' }}>
            <GraficaSegmentos resumen={resumen} />
            <TablaSegmentos resumen={resumen} />
          </div>
        ) : null}
      </div>
    </div>
  )
}

export default PaginaSegmentos
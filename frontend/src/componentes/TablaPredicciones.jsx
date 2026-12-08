// Tabla de predicciones por cliente (T12).
// Muestra id_cliente, segmento, recencia, frecuencia, monto_total y
// probabilidad_recompra, con un indicador visual de nivel (Alta/Media/Baja).
// Solo presenta datos; no contiene lógica de negocio.

// Recibe por props:
// - clientes: lista de ClienteResultado (o lista vacía si no hay datos).
function TablaPredicciones({ clientes }) {
  const lista = clientes ?? []

  // Determina el nivel y la clase de estilo según la probabilidad.
  function obtenerNivel(probabilidad) {
    if (probabilidad > 0.7) {
      return { texto: 'Alta', clase: 'nivel-alta' }
    }
    if (probabilidad >= 0.4) {
      return { texto: 'Media', clase: 'nivel-media' }
    }
    return { texto: 'Baja', clase: 'nivel-baja' }
  }

  return (
    <div className="tarjeta">
      <h2 className="titulo" style={{ fontSize: '20px', marginBottom: '16px' }}>
        Predicciones por cliente
      </h2>
      {/* Contenedor con desplazamiento horizontal para pantallas pequeñas. */}
      <div style={{ overflowX: 'auto' }}>
        <table className="tabla-datos">
          <thead>
            <tr>
              <th>Cliente</th>
              <th>Segmento</th>
              <th>Recencia</th>
              <th>Frecuencia</th>
              <th>Monto total</th>
              <th>Probabilidad</th>
              <th>Nivel</th>
            </tr>
          </thead>
          <tbody>
            {lista.map((cliente, indice) => {
              const nivel = obtenerNivel(cliente.probabilidad_recompra)
              return (
                <tr key={indice}>
                  <td>{cliente.id_cliente}</td>
                  <td>{cliente.segmento}</td>
                  <td>{cliente.recencia}</td>
                  <td>{cliente.frecuencia}</td>
                  <td>{cliente.monto_total}</td>
                  <td>{(cliente.probabilidad_recompra * 100).toFixed(1)}%</td>
                  <td>
                    <span className={`nivel ${nivel.clase}`}>
                      {nivel.texto}
                    </span>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default TablaPredicciones
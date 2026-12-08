// Tabla resumen por segmento (T11, Fase 2).
// Muestra, por cada segmento: nombre, descripción, cantidad de clientes,
// frecuencia media, monto promedio y acción sugerida.
// Solo presenta datos; no contiene lógica de negocio.

// Recibe por props:
// - resumen: lista de ResumenSegmento (o lista vacía si no hay datos).
function TablaSegmentos({ resumen }) {
  // Lista de segmentos a mostrar (segura si resumen viene vacío).
  const segmentos = resumen ?? []

  // Estilos en línea para mantener la consistencia sin archivos extra.
  const estiloTabla = {
    width: '100%',
    borderCollapse: 'collapse',
    fontSize: '14px',
  }
  const estiloEncabezado = {
    textAlign: 'left',
    padding: '10px 12px',
    borderBottom: '1px solid var(--borde)',
    color: 'var(--text-suave)',
    fontWeight: 700,
    whiteSpace: 'nowrap',
  }
  const estiloCelda = {
    padding: '10px 12px',
    borderBottom: '1px solid var(--borde)',
    verticalAlign: 'top',
  }

  return (
    <div className="tarjeta">
      <h2 className="titulo" style={{ fontSize: '20px', marginBottom: '16px' }}>
        Resumen por segmento
      </h2>
      {/* Contenedor con desplazamiento horizontal para pantallas pequeñas. */}
      <div style={{ overflowX: 'auto' }}>
        <table style={estiloTabla}>
          <thead>
            <tr>
              <th style={estiloEncabezado}>Segmento</th>
              <th style={estiloEncabezado}>Descripción</th>
              <th style={estiloEncabezado}>Clientes</th>
              <th style={estiloEncabezado}>Frecuencia media</th>
              <th style={estiloEncabezado}>Monto promedio</th>
              <th style={estiloEncabezado}>Acción sugerida</th>
            </tr>
          </thead>
          <tbody>
            {segmentos.map((segmento, indice) => (
              <tr key={indice}>
                <td style={estiloCelda}>{segmento.nombre}</td>
                <td style={estiloCelda}>{segmento.descripcion}</td>
                <td style={estiloCelda}>{segmento.cantidad_clientes}</td>
                <td style={estiloCelda}>{segmento.frecuencia_media}</td>
                <td style={estiloCelda}>{segmento.monto_promedio}</td>
                <td style={estiloCelda}>{segmento.accion_sugerida}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default TablaSegmentos
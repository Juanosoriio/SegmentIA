// Tarjeta de aviso de estimación (T12).
// Muestra el texto recibido desde RespuestaAnalisis.aviso en una tarjeta
// visual, sin modificar ni interpretar el mensaje.

// Recibe por props:
// - aviso: texto del aviso (o null/vacío si no existe).
function AvisoEstimacion({ aviso }) {
  // Si no hay aviso, no se renderiza nada.
  if (!aviso) {
    return null
  }

  return (
    <div
      className="tarjeta"
      style={{
        background: 'var(--zona-bg)',
        border: '1px solid var(--borde)',
      }}
    >
      <p style={{ margin: 0 }}>
        <strong>Aviso:</strong> {aviso}
      </p>
    </div>
  )
}

export default AvisoEstimacion
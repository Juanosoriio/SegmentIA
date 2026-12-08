// Componente de interfaz de la pantalla de carga.
// Solo pinta los controles y los reenvía al componente padre mediante props.
// No contiene lógica de negocio ni llamadas a la API: todo se decide arriba.

// Recibe por props:
// - archivo: archivo CSV seleccionado (o null).
// - k: número de grupos elegido (número entre 2 y 6).
// - cargando: indica si hay una operación en curso (deshabilita controles).
// - error: mensaje de error visible (o null).
// - resumen: objeto { filas, clientes_unicos } tras una carga correcta (o null).
// - onArchivoChange: función que se llama al elegir un archivo.
// - onKChange: función que se llama al cambiar el valor de k.
// - onAnalizar: función que se llama al pulsar el botón Analizar.
function SelectorArchivo({
  archivo,
  k,
  cargando,
  error,
  resumen,
  onArchivoChange,
  onKChange,
  onAnalizar,
  listoParaSegmentos,
  onIrSegmentos,
}) {
  return (
    <div className="formulario-carga">
      {/* Zona de selección de archivo con apariencia de "drop zone". */}
      <div className="campo">
        <label htmlFor="archivo-ventas" className="zona-archivo">
          <input
            id="archivo-ventas"
            className="input-oculto"
            type="file"
            accept=".csv"
            disabled={cargando}
            onChange={(evento) =>
              onArchivoChange(evento.target.files[0] || null)
            }
          />
          <span className="icono-carpeta" aria-hidden="true">
            📁
          </span>
          <span className="texto-zona">
            {archivo ? archivo.name : 'Selecciona tu CSV'}
          </span>
          <span className="texto-zona-secundario">
            {archivo ? 'Haz clic para cambiar el archivo' : 'o arrastra aquí'}
          </span>
        </label>
      </div>

      {/* Selector del número de grupos k: valores permitidos de 2 a 6. */}
      <div className="campo">
        <label htmlFor="numero-grupos">Número de grupos (k)</label>
        <select
          id="numero-grupos"
          value={k}
          disabled={cargando}
          onChange={(evento) => onKChange(Number(evento.target.value))}
        >
          <option value={2}>2</option>
          <option value={3}>3</option>
          <option value={4}>4</option>
          <option value={5}>5</option>
          <option value={6}>6</option>
        </select>
        {/* Ayuda breve y elegante sobre el significado de k. */}
        <p className="ayuda-k">
          <span>2 = grupos más generales</span>
          <span>6 = grupos más específicos</span>
        </p>
      </div>

      {/* Botón principal: destacado, con hover y deshabilitado al cargar. */}
      <button
        type="button"
        className="boton-analizar"
        onClick={onAnalizar}
        disabled={cargando}
      >
        {cargando ? (
          <span className="contenedor-cargando">
            <span className="spinner" aria-hidden="true" />
            Analizando clientes...
          </span>
        ) : (
          'Analizar'
        )}
      </button>

      {/* Texto de espera mientras se procesan las llamadas a la API. */}
      {cargando ? (
        <p className="texto-espera">Esto puede tardar unos segundos.</p>
      ) : null}

      {/* Estado de error: tarjeta visual con el mensaje devuelto por la API. */}
      {error ? (
        <div className="tarjeta-error" role="alert">
          <p className="titulo-error">
            <span className="icono" aria-hidden="true">
              ⚠
            </span>
            No se pudo completar el análisis
          </p>
          <p className="mensaje-error">{error}</p>
        </div>
      ) : null}

      {/* Estado de éxito: tarjeta visual tipo dashboard con el resumen. */}
      {resumen ? (
        <div className="tarjeta-exito" role="status">
          <p className="titulo-exito">
            <span className="icono" aria-hidden="true">
              ✅
            </span>
            Archivo procesado correctamente
          </p>
          <div className="metricas">
            <div className="metrica">
              <span className="valor-metrica">{resumen.filas}</span>
              <span className="etiqueta-metrica">Ventas analizadas</span>
            </div>
            <div className="metrica">
              <span className="valor-metrica">{resumen.clientes_unicos}</span>
              <span className="etiqueta-metrica">Clientes únicos</span>
            </div>
          </div>
          {/* Botón para ir a Segmentos, integrado y centrado en la tarjeta. */}
          {listoParaSegmentos ? (
            <div
              style={{
                display: 'flex',
                justifyContent: 'center',
                marginTop: '16px',
              }}
            >
              <button
                type="button"
                className="boton-analizar"
                onClick={onIrSegmentos}
              >
                Ver segmentos
              </button>
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  )
}

export default SelectorArchivo
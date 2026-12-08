// Gráficas de la pantalla de Segmentos (T11, Fase 2).
// Dibuja dos gráficas con Recharts (ya instalado):
// 1. Clientes por segmento (resumen[].cantidad_clientes).
// 2. Ventas por segmento (resumen[].monto_total).
// Solo presenta datos; no contiene lógica de negocio.

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

// Recibe por props:
// - resumen: lista de ResumenSegmento (o lista vacía si no hay datos).
function GraficaSegmentos({ resumen }) {
  // Lista de segmentos a graficar (segura si resumen viene vacío).
  const segmentos = resumen ?? []

  return (
    <div className="contenedor-graficas">
      {/* Gráfica 1: clientes por segmento. */}
      <div className="tarjeta">
        <h2 className="titulo" style={{ fontSize: '20px', marginBottom: '16px' }}>
          Clientes por segmento
        </h2>
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={segmentos}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="nombre" />
            <YAxis />
            <Tooltip />
            <Bar dataKey="cantidad_clientes" name="Clientes" fill="#1f4e79" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Gráfica 2: ventas por segmento. */}
      <div className="tarjeta">
        <h2 className="titulo" style={{ fontSize: '20px', marginBottom: '16px' }}>
          Ventas por segmento
        </h2>
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={segmentos}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="nombre" />
            <YAxis />
            <Tooltip />
            <Bar dataKey="monto_total" name="Ventas" fill="#2f6f4f" />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

export default GraficaSegmentos
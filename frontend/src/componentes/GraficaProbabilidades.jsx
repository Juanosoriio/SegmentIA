// Gráfica de distribución de probabilidades (T12).
// Agrupa clientes[].probabilidad_recompra en rangos de 10% y los dibuja
// con Recharts (ya instalado). Solo presenta datos.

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
// - clientes: lista de ClienteResultado (o lista vacía si no hay datos).
function GraficaProbabilidades({ clientes }) {
  const lista = clientes ?? []

  // Construye 10 rangos de 0% a 100% y cuenta clientes por rango.
  const rangos = Array.from({ length: 10 }, (_, indice) => ({
    rango: `${indice * 10}-${indice * 10 + 10}%`,
    cantidad: 0,
  }))

  lista.forEach((cliente) => {
    const probabilidad = Math.min(
      Math.max(Number(cliente.probabilidad_recompra) || 0, 0),
      1,
    )
    const indice = Math.min(Math.floor(probabilidad * 10), 9)
    rangos[indice].cantidad += 1
  })

  return (
    <div className="tarjeta">
      <h2 className="titulo" style={{ fontSize: '20px', marginBottom: '16px' }}>
        Distribución de probabilidades
      </h2>
      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={rangos}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="rango" />
          <YAxis />
          <Tooltip />
          <Bar dataKey="cantidad" name="Clientes" fill="#1f4e79" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

export default GraficaProbabilidades
<script setup>
/**
 * GraficoReporte.vue — Gráfico reutilizable del módulo de Reportes (Chart.js).
 *
 * Props:
 *  - tipo: 'barras' | 'dona' | 'linea'
 *  - titulo: título visible sobre el gráfico
 *  - descripcion: texto para lectores de pantalla (el detalle está en las tablas de abajo)
 *  - etiquetas: etiquetas del eje X (o de cada porción en la dona)
 *  - series: [{ nombre, valores: number[], color?: string }]
 */
import { computed } from 'vue'
import { Bar, Doughnut, Line } from 'vue-chartjs'
import {
  Chart as ChartJS,
  ArcElement,
  BarElement,
  CategoryScale,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Tooltip,
} from 'chart.js'

ChartJS.register(ArcElement, BarElement, CategoryScale, Legend, LinearScale, LineElement, PointElement, Tooltip)

// Paleta apta para daltonismo (Okabe-Ito)
const PALETA = ['#0072B2', '#E69F00', '#009E73', '#D55E00', '#CC79A7', '#56B4E9', '#F0E442', '#7f7f7f']

const props = defineProps({
  tipo: { type: String, required: true },
  titulo: { type: String, required: true },
  descripcion: { type: String, default: '' },
  etiquetas: { type: Array, default: () => [] },
  series: { type: Array, default: () => [] },
})

const hayDatos = computed(() => props.series.some((s) => s.valores.some((v) => v > 0)))

const datos = computed(() => ({
  labels: props.etiquetas,
  datasets: props.series.map((s, i) => {
    const color = s.color ?? PALETA[i % PALETA.length]
    if (props.tipo === 'dona') {
      return { label: s.nombre, data: s.valores, backgroundColor: props.etiquetas.map((_, j) => PALETA[j % PALETA.length]) }
    }
    if (props.tipo === 'linea') {
      return { label: s.nombre, data: s.valores, borderColor: color, backgroundColor: color, tension: 0.2, pointRadius: 4 }
    }
    // Barras: cada barra con su color (una sola serie)
    return {
      label: s.nombre,
      data: s.valores,
      backgroundColor: props.series.length === 1 ? props.etiquetas.map((_, j) => s.colores?.[j] ?? PALETA[j % PALETA.length]) : color,
    }
  }),
}))

const opciones = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { position: 'bottom', display: props.tipo !== 'barras' || props.series.length > 1 },
  },
  ...(props.tipo === 'dona'
    ? {}
    : { scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } }),
}))
</script>

<template>
  <figure class="rep-grafico">
    <figcaption>{{ titulo }}</figcaption>
    <div v-if="hayDatos" class="rep-grafico__lienzo" role="img" :aria-label="`${titulo}. ${descripcion}`">
      <Bar v-if="tipo === 'barras'" :data="datos" :options="opciones" />
      <Doughnut v-else-if="tipo === 'dona'" :data="datos" :options="opciones" />
      <Line v-else :data="datos" :options="opciones" />
    </div>
    <p v-else class="is-muted rep-grafico__vacio">Sin datos para los filtros elegidos.</p>
  </figure>
</template>

<style scoped>
.rep-grafico { margin: 0; padding: 16px; border: 1px solid #e2e8f0; border-radius: 12px; background: #fff; }
.rep-grafico figcaption { font-weight: 700; margin-bottom: 12px; }
.rep-grafico__lienzo { position: relative; height: 280px; }
.rep-grafico__vacio { height: 280px; display: flex; align-items: center; justify-content: center; margin: 0; }
@media (max-width: 767px) {
  .rep-grafico { padding: 12px; }
  .rep-grafico__lienzo, .rep-grafico__vacio { height: 240px; }
}
</style>
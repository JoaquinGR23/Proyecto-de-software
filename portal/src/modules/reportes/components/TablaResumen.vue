<script setup>
/**
 * TablaResumen.vue — Tabla de detalle de un reporte, con su fila de total general y el botón
 * que descarga el mismo reporte en CSV.
 *
 * Props:
 *  - titulo: título de la tabla
 *  - ayuda: aclaración debajo del título (qué mide la columna Diferencia)
 *  - etiquetaColumna: encabezado de la primera columna (Día, Sector, Tipo de comida...)
 *  - columnas: [{ clave, titulo }] medidas, en el orden en que se muestran
 *  - filas: [{ etiqueta, ...medidas }]
 *  - total: objeto con el total general de cada medida
 *  - descargando: true mientras se baja el CSV
 * El botón de CSV queda bloqueado si no hay filas: no se descarga un archivo vacío.
 * Evento: 'descargar' (el padre hace la descarga con los filtros aplicados).
 */
defineProps({
  titulo: { type: String, required: true },
  ayuda: { type: String, default: '' },
  etiquetaColumna: { type: String, required: true },
  columnas: { type: Array, required: true },
  filas: { type: Array, default: () => [] },
  total: { type: Object, default: null },
  descargando: { type: Boolean, default: false },
})

defineEmits(['descargar'])
</script>

<template>
  <section class="rep-tabla-caja">
    <header class="rep-tabla-caja__cabecera">
      <div>
        <h3>{{ titulo }}</h3>
        <p v-if="ayuda" class="is-muted">{{ ayuda }}</p>
      </div>
      <button
        type="button"
        class="btn btn-secondary"
        :disabled="descargando || !filas.length"
        :title="!filas.length ? 'No hay datos para descargar con los filtros elegidos' : undefined"
        @click="$emit('descargar')"
      >
        {{ descargando ? 'Descargando…' : 'Descargar CSV' }}
      </button>
    </header>

    <p v-if="!filas.length" class="is-muted">No hay datos para los filtros elegidos.</p>
    <div v-else class="rep-tabla-scroll">
      <table class="rep-tabla">
        <thead>
          <tr>
            <th scope="col">{{ etiquetaColumna }}</th>
            <th v-for="c in columnas" :key="c.clave" scope="col" class="rep-num">{{ c.titulo }}</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="f in filas" :key="f.etiqueta">
            <th scope="row">{{ f.etiqueta }}</th>
            <td v-for="c in columnas" :key="c.clave" class="rep-num">{{ f[c.clave] }}</td>
          </tr>
        </tbody>
        <tfoot v-if="total">
          <tr>
            <th scope="row">Total general</th>
            <td v-for="c in columnas" :key="c.clave" class="rep-num">{{ total[c.clave] }}</td>
          </tr>
        </tfoot>
      </table>
    </div>
  </section>
</template>

<style scoped>
.rep-tabla-caja { margin-top: 20px; }
.rep-tabla-caja__cabecera { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap; margin-bottom: 8px; }
.rep-tabla-caja__cabecera h3 { margin: 0 0 4px; }
.rep-tabla-caja__cabecera p { margin: 0; font-size: 0.9rem; }
.rep-tabla-caja__cabecera .btn { min-height: 44px; }
.rep-tabla-scroll { width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }
/* Tabla propia: se anulan las reglas globales de tablas (ancho mínimo y columnas ocultas en pantallas chicas) */
.rep-tabla { width: 100%; min-width: 0 !important; border-collapse: collapse; font-size: 0.95rem; }
.rep-tabla th, .rep-tabla td { display: table-cell !important; padding: 8px 10px; text-align: left; border-bottom: 1px solid #e2e8f0; white-space: nowrap; }
.rep-tabla thead th { background: #f1f5f9; font-weight: 700; }
.rep-tabla tbody th { font-weight: 600; }
.rep-tabla .rep-num { text-align: right; font-variant-numeric: tabular-nums; }
.rep-tabla tfoot th, .rep-tabla tfoot td { font-weight: 700; background: #f8fafc; border-top: 2px solid #cbd5e1; }
</style>
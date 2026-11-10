<script setup>
const props = defineProps({
  filas: { type: Array, required: true },
  sectores: { type: Array, default: () => [] },
  hoy: { type: String, required: true },
})

defineEmits(['abrir-detalle'])

const ESTADO_LABEL = { confirmado: 'Pendiente', autorizado: 'Autorizado', rechazado: 'Rechazado' }
const ESTADO_BADGE = { confirmado: 'badge--accent', autorizado: 'badge--success', rechazado: 'badge--danger' }

const fmt = (s) => {
  if (!s) return ''
  const [y, m, d] = s.split('-')
  return `${d}/${m}/${y}`
}
const nombreSector = (id) => props.sectores.find((x) => String(x.id) === String(id))?.nombre ?? `Sector ${id}`
</script>

<template>
  <section class="card" style="margin-bottom: 18px;">
    <header class="encabezado">
      <h2>Pedidos del período</h2>
    </header>

    <div v-if="!filas.length" style="padding: 24px; text-align: center;">
      <p style="margin: 0; color: var(--text-muted);">No hay pedidos para este período y estos filtros.</p>
    </div>

    <div v-else class="table-scroll">
      <table class="tabla-pedidos tabla-compacta">
        <thead>
          <tr>
            <th scope="col" class="col-fecha">Fecha</th>
            <th scope="col">Sector</th>
            <th scope="col" class="col-estado">Estado</th>
            <th scope="col" class="num">Pedidas</th>
            <th scope="col" class="num">Autorizadas</th>
            <!-- SE ELIMINÓ LA COLUMNA RECHAZADAS -->
            <th scope="col" class="col-acciones">Acción</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="f in filas" :key="f.p.id">
            <td class="col-fecha">{{ fmt(f.p.fecha) }}</td>
            <td><strong>{{ nombreSector(f.p.sectorId) }}</strong></td>
            <td class="col-estado">
              <span class="badge" :class="ESTADO_BADGE[f.p.estado]">{{ ESTADO_LABEL[f.p.estado] ?? f.p.estado }}</span>
            </td>
            <td class="num"><span class="cantidad">{{ f.pedidas }}</span></td>
            <td class="num"><span class="cantidad">{{ f.autorizadas }}</span></td>
            <!-- SE ELIMINÓ LA CELDA DE RECHAZADAS -->
            <td class="col-acciones">
              <button type="button" class="btn btn-primary" style="height: 32px; font-size: 12.5px;" @click="$emit('abrir-detalle', f.p.id)">
                {{ f.p.estado === 'confirmado' && f.p.fecha >= hoy ? 'Revisar' : 'Ver detalle' }}
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
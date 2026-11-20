<script setup>
import { computed, ref, watch } from 'vue'
import { formatDate } from '@/shared/formatDate'
import EstadoVacio from '@/components/EstadoVacio.vue'
import PaginacionTabla from '@/components/PaginacionTabla.vue'
import '@/assets/autorizacion.css'

const props = defineProps({
  filas: { type: Array, required: true },
  sectores: { type: Array, default: () => [] },
  hoy: { type: String, required: true },
  porPagina: { type: Number, default: 10 },
  exportando: { type: Boolean, default: false },
})

defineEmits(['abrir-detalle', 'exportar'])

const ESTADO_LABEL = { confirmado: 'Pendiente', autorizado: 'Autorizado', rechazado: 'Rechazado' }
const ESTADO_BADGE = { confirmado: 'badge--accent', autorizado: 'badge--success', rechazado: 'badge--danger' }

const nombreSector = (id) => props.sectores.find((x) => String(x.id) === String(id))?.nombre ?? `Sector ${id}`

const hayAutorizados = computed(() => props.filas.some((f) => f.p.estado === 'autorizado'))

const pagina = ref(1)

const totalPaginas = computed(() => Math.max(1, Math.ceil(props.filas.length / props.porPagina)))
const visibles = computed(() =>
  props.filas.slice((pagina.value - 1) * props.porPagina, pagina.value * props.porPagina),
)

watch(
  () => props.filas,
  () => {
    pagina.value = 1
  },
)
</script>

<template>
  <section class="card" style="margin-bottom: 18px;">
    <header class="encabezado tabla-header-acciones">
      <h2>Pedidos del período</h2>
      <button
        type="button"
        class="btn btn-secondary btn--sm"
        :disabled="exportando || !hayAutorizados"
        :title="!hayAutorizados ? 'No hay pedidos autorizados para exportar en este período' : ''"
        @click="$emit('exportar')"
      >
        {{ exportando ? 'Exportando…' : 'Exportar personas autorizadas (CSV)' }}
      </button>
    </header>

    <EstadoVacio v-if="!filas.length">No hay pedidos para este período y estos filtros.</EstadoVacio>
    <template v-else>
      <div class="table-scroll">
        <table class="tabla-compacta tabla-autorizaciones">
          <thead>
            <tr>
              <th scope="col" class="col-fecha">Fecha</th>
              <th scope="col" class="col-sector">Sector</th>
              <th scope="col" class="col-estado">Estado</th>
              <th scope="col" class="num">Pedidas</th>
              <th scope="col" class="num">Autorizadas</th>
              <th scope="col" class="col-acciones">Acción</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="f in visibles" :key="f.p.id">
              <td class="col-fecha">{{ formatDate(f.p.fecha) }}</td>
              <td class="col-sector"><strong>{{ nombreSector(f.p.sectorId) }}</strong></td>
              <td class="col-estado">
                <span class="badge" :class="ESTADO_BADGE[f.p.estado]">{{ ESTADO_LABEL[f.p.estado] ?? f.p.estado }}</span>
              </td>
              <td class="num"><span class="cantidad">{{ f.pedidas }}</span></td>
              <td class="num"><span class="cantidad">{{ f.autorizadas }}</span></td>
              <td class="col-acciones">
                <button type="button" class="btn btn-primary btn--sm btn-tabla-accion" @click="$emit('abrir-detalle', f.p.id)">
                  {{ f.p.estado === 'confirmado' && f.p.fecha >= hoy ? 'Revisar' : 'Ver detalle' }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <PaginacionTabla :pagina="pagina" :total-paginas="totalPaginas" @cambiar="pagina = $event" />
    </template>
  </section>
</template>

<style scoped>
.tabla-header-acciones {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.btn:disabled {
  opacity: 0.45;
  cursor: not-allowed;
  pointer-events: auto;
  background-color: var(--neutral-bg, #f1f5f9);
  color: var(--text-muted, #64748b);
  border-color: var(--border, #cbd5e1);
  box-shadow: none;
}

.btn:disabled:hover,
.btn:disabled:focus {
  background-color: var(--neutral-bg, #f1f5f9);
  color: var(--text-muted, #64748b);
  border-color: var(--border, #cbd5e1);
  transform: none;
}
</style>
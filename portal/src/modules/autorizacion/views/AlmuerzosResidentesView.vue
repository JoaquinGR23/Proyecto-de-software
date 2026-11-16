<script setup>
/**
 * AlmuerzosResidentesView.vue — Generación de almuerzos de residentes (Servicio de Alimentación).
 *
 * El Servicio elige un rango de fechas y, si hace falta, excluye residentes. La API
 * (POST /resident-lunches) genera el almuerzo de cada residente activo en el pedido del
 * sector "Residentes" de cada fecha (ya autorizado, sin cupo) y devuelve cuántos generó y
 * cuáles omitió con el motivo (por ejemplo, ya tenía un almuerzo pedido por otro sector).
 */
import { computed, onMounted, ref } from 'vue'
import { useAvisosStore } from '@/stores/avisos'
import { notifyApiError } from '@/shared/notifyApiError'
import { useAsyncAction } from '@/shared/useAsyncAction'
import { formatDate } from '@/shared/formatDate'
import { aIso } from '@/utils/fechas'
import { idTipoResidente, listarPersonalActivo } from '@/modules/pedidos/services/personal'
import { generarAlmuerzosResidentes } from '../services/almuerzosResidentesService'

const avisos = useAvisosStore()

const hoy = aIso(new Date())
// Campos que ya muestran su propio mensaje (no deben repetirse en la lista general)
const CAMPOS_CON_MENSAJE_PROPIO = ['fecha_desde', 'fecha_hasta', 'residentes']

const fechaDesde = ref('')
const fechaHasta = ref('')
const residentes = ref([])
const excluidos = ref([]) // ids de residentes que NO reciben almuerzo
const busqueda = ref('')
const cargando = ref(true)
const errorCarga = ref(false)
const errores = ref({}) // campo -> mensaje (validación local o 400 de la API)
const confirmando = ref(false)
const resultado = ref(null)

const nombreCompleto = (p) => `${p.apellido}, ${p.nombre}`
const alfabetico = (lista) =>
  [...lista].sort((a, b) => nombreCompleto(a).localeCompare(nombreCompleto(b), 'es'))

/** Cantidad de días del rango (inclusive); sin fecha hasta es un solo día. */
const cantidadDias = computed(() => {
  if (!fechaDesde.value) return 0
  if (!fechaHasta.value) return 1
  const [ya, ym, yd] = fechaDesde.value.split('-').map(Number)
  const [za, zm, zd] = fechaHasta.value.split('-').map(Number)
  const dias = (Date.UTC(za, zm - 1, zd) - Date.UTC(ya, ym - 1, yd)) / 86400000 + 1
  return Number.isFinite(dias) && dias > 0 ? dias : 0
})

const incluidos = computed(() => residentes.value.length - excluidos.value.length)

const visibles = computed(() => {
  const texto = busqueda.value.trim().toLowerCase()
  if (!texto) return residentes.value
  return residentes.value.filter((p) =>
    `${nombreCompleto(p)} ${p.dni ?? ''}`.toLowerCase().includes(texto),
  )
})

/** Mensajes que no pertenecen a un campo concreto (rango, sector, exclusiones). */
const mensajesGenerales = computed(() =>
  Object.entries(errores.value)
    .filter(([campo]) => !CAMPOS_CON_MENSAJE_PROPIO.includes(campo))
    .map(([, mensaje]) => mensaje),
)

const rangoTexto = computed(() => {
  if (!fechaDesde.value) return ''
  if (!fechaHasta.value || fechaHasta.value === fechaDesde.value) return formatDate(fechaDesde.value)
  return `${formatDate(fechaDesde.value)} al ${formatDate(fechaHasta.value)}`
})

function estaExcluido(id) {
  return excluidos.value.includes(id)
}

function alternar(id) {
  excluidos.value = estaExcluido(id)
    ? excluidos.value.filter((x) => x !== id)
    : [...excluidos.value, id]
}

function incluirTodos() {
  excluidos.value = []
}

function excluirTodos() {
  excluidos.value = residentes.value.map((p) => p.id)
}

/** Mismas reglas que la API (la API vuelve a validar). Devuelve true si todo está bien. */
function validar() {
  const e = {}
  if (!fechaDesde.value) e.fecha_desde = 'Indicá la fecha desde la cual generar los almuerzos.'
  else if (fechaDesde.value < hoy) e.fecha_desde = 'No se pueden generar almuerzos de fechas pasadas.'
  if (fechaHasta.value) {
    if (fechaHasta.value < hoy) e.fecha_hasta = 'No se pueden generar almuerzos de fechas pasadas.'
    else if (fechaDesde.value && fechaHasta.value < fechaDesde.value)
      e.fecha_hasta = 'La fecha hasta no puede ser anterior a la fecha desde.'
  }
  if (!residentes.value.length) e.residentes = 'No hay residentes activos para generar almuerzos.'
  else if (!incluidos.value) e.residentes = 'Dejá al menos un residente incluido.'
  errores.value = e
  return Object.keys(e).length === 0
}

function pedirConfirmacion() {
  resultado.value = null
  if (validar()) confirmando.value = true
}

function cancelarConfirmacion() {
  confirmando.value = false
}

const { run: generar, loading: generando } = useAsyncAction(async () => {
  try {
    resultado.value = await generarAlmuerzosResidentes({
      fechaDesde: fechaDesde.value,
      fechaHasta: fechaHasta.value,
      excluirIds: excluidos.value,
    })
    confirmando.value = false
    avisos.exito(
      resultado.value.generados
        ? `Se generaron ${resultado.value.generados} almuerzo(s) de residentes.`
        : 'No se generó ningún almuerzo nuevo.',
    )
  } catch (e) {
    confirmando.value = false
    // Un 400 con `errors` se muestra junto a los campos; el resto, como aviso general
    if (e?.status === 400 && e.errors && Object.keys(e.errors).length) errores.value = e.errors
    else notifyApiError(e)
  }
})

function nuevaGeneracion() {
  resultado.value = null
  errores.value = {}
}

async function cargarResidentes() {
  cargando.value = true
  errorCarga.value = false
  try {
    const { personas } = await idTipoResidente().then(listarPersonalActivo)
    residentes.value = alfabetico(personas)
  } catch (e) {
    errorCarga.value = true
    notifyApiError(e)
  } finally {
    cargando.value = false
  }
}

onMounted(cargarResidentes)
</script>

<template>
  <section class="card res-card">
    <h2>Almuerzos de residentes</h2>
    <p class="is-muted">
      Generá el almuerzo de los residentes para uno o más días. Quedan autorizados y se informan
      agrupados como <strong>Residentes</strong> en los reportes por sector.
    </p>
  </section>

  <section v-if="cargando" class="card res-card" aria-live="polite">Cargando residentes…</section>

  <section v-else-if="errorCarga" class="card res-card" role="alert">
    <p>No se pudo cargar la lista de residentes.</p>
    <button type="button" class="btn btn-secondary" @click="cargarResidentes">Reintentar</button>
  </section>

  <template v-else>
    <form class="card res-card" novalidate @submit.prevent="pedirConfirmacion">
      <div class="res-fechas">
        <div class="res-campo">
          <label for="res-desde">Desde *</label>
          <input id="res-desde" v-model="fechaDesde" type="date" :min="hoy" required
            :aria-invalid="!!errores.fecha_desde" aria-describedby="res-desde-error" />
          <p v-if="errores.fecha_desde" id="res-desde-error" class="res-error" role="alert">
            {{ errores.fecha_desde }}
          </p>
        </div>
        <div class="res-campo">
          <label for="res-hasta">Hasta (opcional)</label>
          <input id="res-hasta" v-model="fechaHasta" type="date" :min="fechaDesde || hoy"
            :aria-invalid="!!errores.fecha_hasta" aria-describedby="res-hasta-error" />
          <p v-if="errores.fecha_hasta" id="res-hasta-error" class="res-error" role="alert">
            {{ errores.fecha_hasta }}
          </p>
        </div>
      </div>
      <p v-if="cantidadDias" class="is-muted">
        Se generarán los almuerzos de {{ cantidadDias }} {{ cantidadDias === 1 ? 'día' : 'días' }}
        ({{ rangoTexto }}). 
      </p>

      <div class="res-herramientas">
        <input v-model="busqueda" type="search" placeholder="Buscar por nombre o DNI"
          aria-label="Buscar residente por nombre o DNI" />
        <button type="button" class="btn btn-secondary" @click="incluirTodos">Incluir a todos</button>
        <button type="button" class="btn btn-secondary" @click="excluirTodos">Quitar a todos</button>
      </div>
      <p class="res-contador" aria-live="polite">
        {{ incluidos }} de {{ residentes.length }} residentes incluidos
      </p>

      <p v-if="!residentes.length" class="is-muted">No hay residentes activos.</p>
      <p v-else-if="!visibles.length" class="is-muted">Ningún residente coincide con la búsqueda.</p>
      <ul v-else class="res-lista">
        <li v-for="p in visibles" :key="p.id">
          <label class="res-item" :class="{ 'res-item--excluido': estaExcluido(p.id) }">
            <input type="checkbox" :checked="!estaExcluido(p.id)" @change="alternar(p.id)" />
            <span class="res-nombre">{{ nombreCompleto(p) }}</span>
            <span class="res-dni">DNI {{ p.dni }}</span>
            <span v-if="estaExcluido(p.id)" class="res-etiqueta">Excluido</span>
          </label>
        </li>
      </ul>

      <ul v-if="errores.residentes || mensajesGenerales.length" class="res-error-lista" role="alert">
        <li v-if="errores.residentes">{{ errores.residentes }}</li>
        <li v-for="m in mensajesGenerales" :key="m">{{ m }}</li>
      </ul>

      <div v-if="!confirmando" class="res-acciones">
        <button type="submit" class="btn btn-primary" :disabled="generando">
          Generar almuerzos
        </button>
      </div>

      <div v-else class="res-confirmar" role="alertdialog" aria-labelledby="res-confirmar-titulo">
        <p id="res-confirmar-titulo">
          Vas a generar el almuerzo de <strong>{{ incluidos }}</strong>
          {{ incluidos === 1 ? 'residente' : 'residentes' }} para
          <strong>{{ cantidadDias }} {{ cantidadDias === 1 ? 'día' : 'días' }}</strong>
          ({{ rangoTexto }}). ¿Confirmás?
        </p>
        <div class="res-acciones">
          <button type="button" class="btn btn-secondary" :disabled="generando" @click="cancelarConfirmacion">
            Cancelar
          </button>
          <button type="button" class="btn btn-primary" :disabled="generando" @click="generar">
            {{ generando ? 'Generando…' : 'Sí, generar' }}
          </button>
        </div>
      </div>
    </form>

    <section v-if="resultado" class="card res-card" aria-live="polite">
      <h3>Resultado</h3>
      <p :class="resultado.generados ? 'res-ok' : 'res-aviso'">
        <template v-if="resultado.generados">
          Se generaron <strong>{{ resultado.generados }}</strong> almuerzo(s) de residentes
          {{ resultado.fecha_desde === resultado.fecha_hasta
            ? `para el ${formatDate(resultado.fecha_desde)}`
            : `del ${formatDate(resultado.fecha_desde)} al ${formatDate(resultado.fecha_hasta)}` }}.
        </template>
        <template v-else>No se generó ningún almuerzo nuevo.</template>
      </p>

      <template v-if="resultado.omitidos?.length">
        <h4>Omitidos ({{ resultado.omitidos.length }})</h4>
        <p class="is-muted">No se generó el almuerzo de estas personas en las fechas indicadas:</p>
        <ul class="res-omitidos">
          <li v-for="(o, i) in resultado.omitidos" :key="`${o.person_id}-${o.fecha}-${i}`">
            <strong>{{ o.apellido }}, {{ o.nombre }}</strong>
            <span>{{ formatDate(o.fecha) }}</span>
            <span class="is-muted">{{ o.motivo }}</span>
          </li>
        </ul>
      </template>
      <p v-else class="is-muted">No hubo residentes omitidos.</p>

      <div class="res-acciones">
        <button type="button" class="btn btn-secondary" @click="nuevaGeneracion">
          Generar otro período
        </button>
      </div>
    </section>
  </template>
</template>

<style scoped>
.res-card { padding: 20px; margin-bottom: 16px; }
.res-fechas { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 8px; }
.res-campo { display: flex; flex-direction: column; gap: 6px; }
.res-campo input,
.res-herramientas input[type='search'] {
  min-height: 44px; padding: 8px 12px; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 1rem;
}
.res-herramientas { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
.res-herramientas input[type='search'] { flex: 1 1 220px; }
.res-herramientas .btn { min-height: 44px; }
.res-contador { margin: 8px 0; font-weight: 600; }
.res-lista {
  list-style: none; margin: 0; padding: 0; max-height: 360px; overflow-y: auto;
  border: 1px solid #e2e8f0; border-radius: 8px;
}
.res-lista li + li { border-top: 1px solid #e2e8f0; }
.res-item {
  display: flex; align-items: center; gap: 12px; min-height: 48px; padding: 8px 12px; cursor: pointer;
  flex-wrap: wrap;
}
.res-item input { width: 22px; height: 22px; flex: none; }
.res-nombre { font-weight: 600; flex: 1 1 180px; }
.res-dni { color: #64748b; }
.res-item--excluido { background: #f1f5f9; }
.res-item--excluido .res-nombre { text-decoration: line-through; color: #64748b; }
.res-etiqueta { background: #fee2e2; color: #991b1b; border-radius: 999px; padding: 2px 10px; font-size: 0.8rem; font-weight: 700; }
.res-error { color: #b91c1c; margin: 0; font-size: 0.9rem; }
.res-error-lista { color: #b91c1c; margin: 12px 0 0; padding-left: 20px; }
.res-acciones { display: flex; gap: 10px; justify-content: flex-end; margin-top: 16px; flex-wrap: wrap; }
.res-acciones .btn { min-height: 44px; }
.res-confirmar { margin-top: 16px; padding: 14px; background: #f0fdfa; border: 1px solid #99f6e4; border-radius: 8px; }
.res-ok { background: #dcfce7; color: #14532d; padding: 10px 14px; border-radius: 8px; }
.res-aviso { background: #fef9c3; color: #713f12; padding: 10px 14px; border-radius: 8px; }
.res-omitidos { list-style: none; margin: 0; padding: 0; border: 1px solid #e2e8f0; border-radius: 8px; }
.res-omitidos li { display: flex; gap: 6px 16px; flex-wrap: wrap; padding: 10px 12px; }
.res-omitidos li + li { border-top: 1px solid #e2e8f0; }

/* Móvil (< 768px): una sola columna y botones a todo el ancho */
@media (max-width: 767px) {
  .res-card { padding: 14px; }
  .res-fechas { grid-template-columns: 1fr; }
  .res-acciones .btn, .res-herramientas .btn { width: 100%; }
  .res-lista { max-height: 300px; }
}
/* Tablet (768px - 1024px) */
@media (min-width: 768px) and (max-width: 1024px) {
  .res-lista { max-height: 320px; }
}
</style>
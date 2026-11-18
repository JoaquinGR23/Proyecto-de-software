<script setup>
/**
 * ReportesView.vue — Reportes y estadísticas (Servicio de Alimentación).
 *
 * Consulta los resúmenes del backend (GET /summaries/authorizations y /summaries/deliveries)
 * con los filtros elegidos y los muestra como indicadores, gráficos y tablas de detalle.
 * Todos los totales vienen calculados por la API; el CSV se descarga de la misma API con los
 * mismos filtros, por lo que coincide con lo que se ve en pantalla.
 */
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAvisosStore } from '@/stores/avisos'
import { notifyApiError } from '@/shared/notifyApiError'
import { useAsyncAction } from '@/shared/useAsyncAction'
import { formatDate } from '@/shared/formatDate'
import { logout } from '@/services/auth'
import { aIso } from '@/utils/fechas'
import {
  RESUMEN_AUTORIZACIONES,
  RESUMEN_ENTREGAS,
  descargarCsv,
  listarSectores,
  listarTiposMenu,
  obtenerResumen,
} from '../services/reportesService'
import GraficoReporte from '../components/GraficoReporte.vue'
import TablaResumen from '../components/TablaResumen.vue'

const avisos = useAvisosStore()
const router = useRouter()

const COMIDAS = [
  { id: 'desayuno', label: 'Desayuno' },
  { id: 'almuerzo', label: 'Almuerzo' },
  { id: 'merienda', label: 'Merienda' },
  { id: 'cena', label: 'Cena' },
]
const ESTADOS = [
  { id: 'confirmado', label: 'Pendiente' },
  { id: 'autorizado', label: 'Autorizado' },
  { id: 'rechazado', label: 'Rechazado' },
]
const CONDICIONES = [
  { id: 'regular', label: 'Regular' },
  { id: 'excepcion', label: 'Excepción' },
]
const GRUPOS = [
  { id: 'periodo', label: 'Día / semana / mes', columna: 'Período' },
  { id: 'sector', label: 'Sector', columna: 'Sector' },
  { id: 'comida', label: 'Tipo de comida', columna: 'Tipo de comida' },
  { id: 'tipo_menu', label: 'Tipo de menú', columna: 'Tipo de menú' },
]
const PERIODOS = [
  { id: 'dia', label: 'Día' },
  { id: 'semana', label: 'Semana' },
  { id: 'mes', label: 'Mes' },
]
const COLOR = { pedidas: '#0072B2', autorizadas: '#009E73', entregadas: '#E69F00' }

/* Por defecto: el mes en curso */
const hoy = new Date()
const filtros = reactive({
  fechaDesde: aIso(new Date(hoy.getFullYear(), hoy.getMonth(), 1)),
  fechaHasta: aIso(new Date(hoy.getFullYear(), hoy.getMonth() + 1, 0)),
  sectorId: '',
  tipoComida: '',
  tipoMenuId: '',
  estado: '',
  condicion: '',
})

const sectores = ref([])
const tiposMenu = ref([])
const errores = ref({}) // campo del formulario -> mensaje (validación local o 400 de la API)
const errorCarga = ref(false)
const aplicados = ref(null) // copia de los filtros con los que se pidieron los datos que se ven
const datos = ref(null) // { periodo|sector|comida|tipo_menu: { auth, entr } }
const grupo = ref('periodo')
const granularidad = ref('dia')
let consulta = 0 // descarta respuestas viejas si se aplica de nuevo mientras se carga

/* ───────────── Carga de datos ───────────── */
const criterio = (clave, unidad = granularidad.value) => (clave === 'periodo' ? unidad : clave)

async function pedirGrupo(f, clave, unidad = granularidad.value) {
  const [auth, entr] = await Promise.all([
    obtenerResumen(RESUMEN_AUTORIZACIONES, f, criterio(clave, unidad)),
    obtenerResumen(RESUMEN_ENTREGAS, f, criterio(clave, unidad)),
  ])
  return { auth, entr }
}

/** Mismas reglas que la API (la API vuelve a validar). */
function validar() {
  const e = {}
  if (!filtros.fechaDesde) e.fecha_desde = 'Indicá la fecha desde.'
  if (!filtros.fechaHasta) e.fecha_hasta = 'Indicá la fecha hasta.'
  if (filtros.fechaDesde && filtros.fechaHasta && filtros.fechaDesde > filtros.fechaHasta) {
    e.rango_fechas = 'La fecha desde no puede ser posterior a la fecha hasta.'
  }
  errores.value = e
  return Object.keys(e).length === 0
}

const { run: aplicar, loading: cargando } = useAsyncAction(async () => {
  if (!validar()) return
  const f = { ...filtros }
  const actual = ++consulta
  errorCarga.value = false
  try {
    const claves = GRUPOS.map((g) => g.id)
    const respuestas = await Promise.all(claves.map((c) => pedirGrupo(f, c)))
    if (actual !== consulta) return
    datos.value = Object.fromEntries(claves.map((c, i) => [c, respuestas[i]]))
    aplicados.value = f
  } catch (e) {
    if (actual !== consulta) return
    if (e?.status === 400 && e.errors && Object.keys(e.errors).length) {
      errores.value = e.errors
    } else {
      errorCarga.value = true
      notifyApiError(e)
    }
  }
})

/** Cambiar día/semana/mes solo vuelve a pedir el agrupamiento por período. */
const { run: cambiarGranularidad, loading: cambiandoPeriodo } = useAsyncAction(async (valor) => {
  if (granularidad.value === valor || !aplicados.value) return
  const actual = ++consulta
  try {
    const periodo = await pedirGrupo(aplicados.value, 'periodo', valor)
    if (actual !== consulta) return
    granularidad.value = valor // recién ahora, para no mostrar una unidad sin sus datos si la consulta falla
    datos.value = { ...datos.value, periodo }
  } catch (e) {
    if (actual === consulta) notifyApiError(e)
  }
})

function limpiar() {
  Object.assign(filtros, { sectorId: '', tipoComida: '', tipoMenuId: '', estado: '', condicion: '' })
  errores.value = {}
}

/* ───────────── Indicadores ───────────── */
const totAut = computed(() => datos.value?.comida.auth.total_general ?? {})
const totEnt = computed(() => datos.value?.comida.entr.total_general ?? {})
const hayDatos = computed(() => (totAut.value.pedidas ?? 0) > 0)

const indicadores = computed(() => [
  { id: 'pedidas', label: 'Comidas pedidas', valor: totAut.value.pedidas },
  { id: 'regulares', label: 'Pedidas regulares', valor: totAut.value.regulares },
  { id: 'excepciones', label: 'Pedidas por excepción', valor: totAut.value.excepciones },
  { id: 'residentes', label: 'Almuerzos de residentes', valor: totAut.value.residentes },
  { id: 'autorizadas', label: 'Comidas autorizadas', valor: totAut.value.autorizadas },
  { id: 'entregadas', label: 'Comidas entregadas', valor: totEnt.value.entregadas },
  { id: 'dif-pa', label: 'Diferencia pedidas − autorizadas', valor: totAut.value.diferencia },
  { id: 'dif-ae', label: 'Diferencia autorizadas − entregadas', valor: totEnt.value.diferencia },
])

/* ───────────── Etiquetas ───────────── */
const nombreSector = (id) => sectores.value.find((s) => String(s.id) === String(id))?.nombre ?? id
const nombreMenu = (id) => tiposMenu.value.find((m) => String(m.id) === String(id))?.nombre ?? id
const capitalizar = (t) => (t ? t.charAt(0).toUpperCase() + t.slice(1) : '')
const etiquetaEstado = (id) => ESTADOS.find((e) => e.id === id)?.label ?? id

/** Etiqueta de una fila según el agrupamiento (el período se muestra dd/mm/aaaa). */
function etiquetaFila(fila, clave) {
  if (clave === 'periodo') {
    if (granularidad.value === 'mes') return `${fila.periodo.slice(5, 7)}/${fila.periodo.slice(0, 4)}`
    if (granularidad.value === 'semana') return `Semana del ${formatDate(fila.periodo)}`
    return formatDate(fila.periodo)
  }
  if (clave === 'sector') return fila.sector
  if (clave === 'comida') return capitalizar(fila.tipo_comida)
  return fila.tipo_menu
}

const resumenFiltros = computed(() => {
  const f = aplicados.value
  if (!f) return ''
  const partes = [`${formatDate(f.fechaDesde)} al ${formatDate(f.fechaHasta)}`]
  if (f.sectorId) partes.push(`Sector: ${nombreSector(f.sectorId)}`)
  if (f.tipoComida) partes.push(`Comida: ${capitalizar(f.tipoComida)}`)
  if (f.tipoMenuId) partes.push(`Menú: ${nombreMenu(f.tipoMenuId)}`)
  if (f.estado) partes.push(`Estado: ${etiquetaEstado(f.estado)}`)
  if (f.condicion) partes.push(`Condición: ${CONDICIONES.find((c) => c.id === f.condicion)?.label}`)
  return partes.join(' · ')
})

const avisoEstado = computed(
  () => !!aplicados.value?.estado && aplicados.value.estado !== 'autorizado',
)

/* ───────────── Gráficos ───────────── */
const porSector = computed(() => datos.value?.sector.auth.data ?? [])
const porMenu = computed(() => datos.value?.tipo_menu.auth.data ?? [])

const graficoComparacion = computed(() => ({
  etiquetas: ['Pedidas', 'Autorizadas', 'Entregadas'],
  series: [{
    nombre: 'Comidas',
    valores: [totAut.value.pedidas ?? 0, totAut.value.autorizadas ?? 0, totEnt.value.entregadas ?? 0],
    colores: [COLOR.pedidas, COLOR.autorizadas, COLOR.entregadas],
  }],
}))

const graficoSector = computed(() => ({
  etiquetas: porSector.value.map((f) => f.sector),
  series: [{ nombre: 'Comidas pedidas', valores: porSector.value.map((f) => f.pedidas) }],
}))

const graficoMenu = computed(() => ({
  etiquetas: porMenu.value.map((f) => f.tipo_menu),
  series: [{ nombre: 'Comidas pedidas', valores: porMenu.value.map((f) => f.pedidas) }],
}))

const graficoEvolucion = computed(() => {
  const per = datos.value?.periodo
  if (!per) return { etiquetas: [], series: [] }
  const entregadas = new Map(per.entr.data.map((f) => [f.periodo, f.entregadas]))
  const periodos = [...new Set([...per.auth.data.map((f) => f.periodo), ...entregadas.keys()])].sort()
  const autPorPeriodo = new Map(per.auth.data.map((f) => [f.periodo, f]))
  const valor = (p, campo) => autPorPeriodo.get(p)?.[campo] ?? 0
  return {
    etiquetas: periodos.map((p) => etiquetaFila({ periodo: p }, 'periodo')),
    series: [
      { nombre: 'Pedidas', valores: periodos.map((p) => valor(p, 'pedidas')), color: COLOR.pedidas },
      { nombre: 'Autorizadas', valores: periodos.map((p) => valor(p, 'autorizadas')), color: COLOR.autorizadas },
      { nombre: 'Entregadas', valores: periodos.map((p) => entregadas.get(p) ?? 0), color: COLOR.entregadas },
    ],
  }
})

/* ───────────── Tablas de detalle ───────────── */
const columnaPrimera = computed(() => GRUPOS.find((g) => g.id === grupo.value).columna)
const COLUMNAS_AUT = [
  { clave: 'pedidas', titulo: 'Pedidas' },
  { clave: 'autorizadas', titulo: 'Autorizadas' },
  { clave: 'diferencia', titulo: 'Diferencia' },
  { clave: 'regulares', titulo: 'Regulares' },
  { clave: 'excepciones', titulo: 'Excepciones' },
  { clave: 'residentes', titulo: 'Residentes' },
]
const COLUMNAS_ENT = [
  { clave: 'autorizadas', titulo: 'Autorizadas' },
  { clave: 'entregadas', titulo: 'Entregadas' },
  { clave: 'diferencia', titulo: 'Diferencia' },
  { clave: 'regulares', titulo: 'Regulares' },
  { clave: 'excepciones', titulo: 'Excepciones' },
  { clave: 'residentes', titulo: 'Residentes' },
]
const filasDe = (resumen) => (resumen?.data ?? []).map((f) => ({ ...f, etiqueta: etiquetaFila(f, grupo.value) }))
const filasAut = computed(() => filasDe(datos.value?.[grupo.value].auth))
const filasEnt = computed(() => filasDe(datos.value?.[grupo.value].entr))

/* ───────────── CSV (mismos filtros y agrupamiento que la tabla) ───────────── */
async function bajarCsv(tipo) {
  try {
    await descargarCsv(tipo, aplicados.value, criterio(grupo.value))
    avisos.exito('Archivo CSV descargado.')
  } catch (e) {
    if (e?.status === 401) {
      // Token vencido: igual que apiFetch, se cierra la sesión y se va al login
      try { await logout() } catch { /* el cierre local alcanza */ }
      router.push({ name: 'login' })
      return
    }
    notifyApiError(e)
  }
}
const { run: csvAutorizaciones, loading: bajandoAut } = useAsyncAction(() => bajarCsv(RESUMEN_AUTORIZACIONES))
const { run: csvEntregas, loading: bajandoEnt } = useAsyncAction(() => bajarCsv(RESUMEN_ENTREGAS))

onMounted(async () => {
  try {
    ;[sectores.value, tiposMenu.value] = await Promise.all([listarSectores(), listarTiposMenu()])
  } catch (e) {
    notifyApiError(e)
  }
  aplicar()
})
</script>

<template>
  <section class="card rep-card">
    <h2>Reportes y estadísticas</h2>
    <p class="is-muted">
      Consultá los pedidos, autorizaciones y entregas de comidas. Los totales los calcula el servidor
      con los filtros que elijas.
    </p>

    <form class="rep-filtros" novalidate @submit.prevent="aplicar">
      <div class="rep-campo">
        <label for="rep-desde">Desde *</label>
        <input id="rep-desde" v-model="filtros.fechaDesde" type="date" required :aria-invalid="!!errores.fecha_desde" />
        <p v-if="errores.fecha_desde" class="rep-error" role="alert">{{ errores.fecha_desde }}</p>
      </div>
      <div class="rep-campo">
        <label for="rep-hasta">Hasta *</label>
        <input id="rep-hasta" v-model="filtros.fechaHasta" type="date" required :min="filtros.fechaDesde" :aria-invalid="!!errores.fecha_hasta" />
        <p v-if="errores.fecha_hasta" class="rep-error" role="alert">{{ errores.fecha_hasta }}</p>
      </div>
      <div class="rep-campo">
        <label for="rep-sector">Sector</label>
        <select id="rep-sector" v-model="filtros.sectorId">
          <option value="">Todos</option>
          <option v-for="s in sectores" :key="s.id" :value="s.id">{{ s.nombre }}</option>
        </select>
        <p v-if="errores.sector_id" class="rep-error" role="alert">{{ errores.sector_id }}</p>
      </div>
      <div class="rep-campo">
        <label for="rep-comida">Tipo de comida</label>
        <select id="rep-comida" v-model="filtros.tipoComida">
          <option value="">Todas</option>
          <option v-for="c in COMIDAS" :key="c.id" :value="c.id">{{ c.label }}</option>
        </select>
        <p v-if="errores.tipo_comida" class="rep-error" role="alert">{{ errores.tipo_comida }}</p>
      </div>
      <div class="rep-campo">
        <label for="rep-menu">Tipo de menú</label>
        <select id="rep-menu" v-model="filtros.tipoMenuId">
          <option value="">Todos</option>
          <option v-for="m in tiposMenu" :key="m.id" :value="m.id">{{ m.nombre }}</option>
        </select>
        <p v-if="errores.tipo_menu_id" class="rep-error" role="alert">{{ errores.tipo_menu_id }}</p>
      </div>
      <div class="rep-campo">
        <label for="rep-estado">Estado del pedido</label>
        <select id="rep-estado" v-model="filtros.estado">
          <option value="">Todos</option>
          <option v-for="e in ESTADOS" :key="e.id" :value="e.id">{{ e.label }}</option>
        </select>
        <p v-if="errores.estado" class="rep-error" role="alert">{{ errores.estado }}</p>
      </div>
      <div class="rep-campo">
        <label for="rep-cond">Condición</label>
        <select id="rep-cond" v-model="filtros.condicion">
          <option value="">Todas</option>
          <option v-for="c in CONDICIONES" :key="c.id" :value="c.id">{{ c.label }}</option>
        </select>
        <p v-if="errores.condicion" class="rep-error" role="alert">{{ errores.condicion }}</p>
      </div>
      <div class="rep-acciones">
        <button type="button" class="btn btn-secondary" :disabled="cargando" @click="limpiar">Limpiar filtros</button>
        <button type="submit" class="btn btn-primary" :disabled="cargando">
          {{ cargando ? 'Consultando…' : 'Aplicar filtros' }}
        </button>
      </div>
    </form>
    <p v-if="errores.rango_fechas" class="rep-error" role="alert">{{ errores.rango_fechas }}</p>
  </section>

  <section v-if="cargando && !datos" class="card rep-card" aria-live="polite">Cargando reportes…</section>

  <section v-else-if="errorCarga && !datos" class="card rep-card" role="alert">
    <p>No se pudieron cargar los reportes.</p>
    <button type="button" class="btn btn-secondary" @click="aplicar">Reintentar</button>
  </section>

  <template v-else-if="datos">
    <section class="card rep-card" :aria-busy="cargando">
      <p class="rep-aplicados"><strong>Mostrando:</strong> {{ resumenFiltros }}</p>
      <p v-if="avisoEstado" class="nota-advertencia" role="status">
        Las entregas solo cuentan comidas autorizadas de pedidos autorizados: con este estado
        pueden figurar en 0.
      </p>

      <p v-if="!hayDatos" class="is-muted">No hay comidas pedidas para los filtros elegidos.</p>

      <div class="rep-indicadores">
        <div v-for="i in indicadores" :key="i.id" class="rep-indicador">
          <span class="rep-indicador__label">{{ i.label }}</span>
          <span class="rep-indicador__valor">{{ i.valor ?? 0 }}</span>
          <span v-if="i.detalle" class="rep-indicador__detalle">{{ i.detalle }}</span>
        </div>
      </div>
    </section>

    <section class="card rep-card">
      <h3>Gráficos</h3>
      <div class="rep-graficos">
        <GraficoReporte
          tipo="barras"
          titulo="Pedidas, autorizadas y entregadas"
          columna-etiqueta="Etapa"
          descripcion="Comparación del total de comidas en cada etapa. El detalle está en las tablas."
          :etiquetas="graficoComparacion.etiquetas"
          :series="graficoComparacion.series"
        />
        <GraficoReporte
          tipo="dona"
          titulo="Distribución de comidas por sector"
          columna-etiqueta="Sector"
          descripcion="Comidas pedidas por sector; los residentes figuran como sector Residentes."
          :etiquetas="graficoSector.etiquetas"
          :series="graficoSector.series"
        />
        <GraficoReporte
          tipo="dona"
          titulo="Distribución por tipo de menú"
          columna-etiqueta="Tipo de menú"
          descripcion="Comidas pedidas por tipo de menú."
          :etiquetas="graficoMenu.etiquetas"
          :series="graficoMenu.series"
        />
        <GraficoReporte
          tipo="linea"
          :titulo="`Evolución en el período (por ${granularidad})`"
          columna-etiqueta="Período"
          descripcion="Pedidas, autorizadas y entregadas a lo largo del período seleccionado."
          :etiquetas="graficoEvolucion.etiquetas"
          :series="graficoEvolucion.series"
        />
      </div>
    </section>

    <section class="card rep-card">
      <h3>Detalle</h3>
      <div class="rep-pestanas" role="group" aria-label="Agrupar el detalle por">
        <button
          v-for="g in GRUPOS" :key="g.id" type="button" class="btn"
          :class="grupo === g.id ? 'btn-primary' : 'btn-secondary'"
          :aria-pressed="grupo === g.id"
          @click="grupo = g.id"
        >{{ g.label }}</button>
      </div>
      <div v-if="grupo === 'periodo'" class="rep-pestanas" role="group" aria-label="Unidad de período">
        <button
          v-for="p in PERIODOS" :key="p.id" type="button" class="btn btn--sm"
          :class="granularidad === p.id ? 'btn-primary' : 'btn-secondary'"
          :aria-pressed="granularidad === p.id"
          :disabled="cambiandoPeriodo || cargando"
          @click="cambiarGranularidad(p.id)"
        >{{ p.label }}</button>
      </div>

      <TablaResumen
        titulo="Pedidas y autorizadas"
        ayuda="Diferencia = pedidas − autorizadas. Regulares, excepciones y residentes desglosan las comidas pedidas."
        :etiqueta-columna="columnaPrimera"
        :columnas="COLUMNAS_AUT"
        :filas="filasAut"
        :total="datos[grupo].auth.total_general"
        :descargando="bajandoAut"
        @descargar="csvAutorizaciones"
      />
      <TablaResumen
        titulo="Autorizadas y entregadas"
        ayuda="Diferencia = autorizadas − entregadas. Regulares, excepciones y residentes desglosan las comidas autorizadas."
        :etiqueta-columna="columnaPrimera"
        :columnas="COLUMNAS_ENT"
        :filas="filasEnt"
        :total="datos[grupo].entr.total_general"
        :descargando="bajandoEnt"
        @descargar="csvEntregas"
      />
    </section>
  </template>
</template>

<style scoped>
.rep-card { padding: 20px; margin-bottom: 16px; }
.rep-filtros { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-top: 12px; }
.rep-campo { display: flex; flex-direction: column; gap: 6px; }
.rep-campo input, .rep-campo select { min-height: 44px; padding: 8px 12px; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 1rem; background: #fff; }
.rep-error { color: #b91c1c; margin: 0; font-size: 0.9rem; }
.rep-acciones { grid-column: 1 / -1; display: flex; justify-content: flex-end; gap: 10px; flex-wrap: wrap; }
.rep-acciones .btn { min-height: 44px; }
.rep-aplicados { margin: 0 0 12px; }
.rep-indicadores { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.rep-indicador { display: flex; flex-direction: column; gap: 4px; padding: 14px; border: 1px solid #e2e8f0; border-radius: 12px; background: #f8fafc; }
.rep-indicador__label { font-size: 0.85rem; color: #475569; font-weight: 600; }
.rep-indicador__valor { font-size: 1.8rem; font-weight: 800; font-variant-numeric: tabular-nums; }
.rep-indicador__detalle { font-size: 0.8rem; color: #64748b; }
.rep-graficos { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
.rep-pestanas { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 12px; }
.rep-pestanas .btn { min-height: 44px; }

/* Tablet (768px - 1024px) */
@media (max-width: 1024px) {
  .rep-filtros { grid-template-columns: repeat(2, 1fr); }
  .rep-indicadores { grid-template-columns: repeat(2, 1fr); }
}
/* Móvil (< 768px) */
@media (max-width: 767px) {
  .rep-card { padding: 14px; }
  .rep-filtros { grid-template-columns: 1fr; }
  .rep-indicadores { grid-template-columns: 1fr 1fr; }
  .rep-indicador__valor { font-size: 1.4rem; }
  .rep-graficos { grid-template-columns: 1fr; }
  .rep-acciones .btn, .rep-pestanas .btn { flex: 1 1 100%; }
}
</style>
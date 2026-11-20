<script setup>
/**
 * AutorizacionView.vue — Módulo de Autorización (Servicio de Alimentación)
 * Vue 3 + Composition API + Pinia.
 */
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { useAutorizacionStore } from '../stores/Autorizacion'
import { api } from '../services/Autorizacionapi' // TODO: ajustar la ruta según dónde esté el servicio
import { aIso } from '@/utils/fechas'
import { formatDate } from '@/shared/formatDate'
import { notifyApiError } from '@/shared/notifyApiError'
import { useAvisosStore } from '@/stores/avisos'
import { useAsyncAction } from '@/shared/useAsyncAction'
import { descargarComidasAutorizadasCsv, descargarTotalesCsv } from '../services/exportacionAutorizacionesService'

import AutorizacionTabla from '../components/AutorizacionTabla.vue'

/* Estilos específicos extraídos a un CSS independiente */
import '@/assets/autorizacion.css'

/* ───────────────────────── Constantes y utilidades ───────────────────────── */
const pad = (n) => String(n).padStart(2, '0')
const fromISO = (s) => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d) }
const addDays = (s, n) => { const d = fromISO(s); d.setDate(d.getDate() + n); return aIso(d) }
const lunes = (s) => addDays(s, -((fromISO(s).getDay() + 6) % 7))
const hoy = aIso(new Date())

const COMIDAS = ['desayuno', 'almuerzo', 'merienda', 'cena']
const COMIDA_LABEL = { desayuno: 'Desayuno', almuerzo: 'Almuerzo', merienda: 'Merienda', cena: 'Cena' }
const CONDICIONES = ['Regular', 'Excepción']
const AGRUPACIONES = [
  { id: 'sector', label: 'Sector' },
  { id: 'fecha', label: 'Fecha' },
  { id: 'comida', label: 'Comida' },
  { id: 'menu', label: 'Tipo de menú' },
]
const ESTADO_LABEL = { confirmado: 'Pendiente', autorizado: 'Autorizado', rechazado: 'Rechazado' }
const DIAS = ['Domingo', 'Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado']
const DIAS_CORTOS = ['L', 'M', 'X', 'J', 'V', 'S', 'D']

/* ───────────────────────── Estado global y Router ───────────────────────── */
const route = useRoute()
const router = useRouter()
const store = useAutorizacionStore()
const avisos = useAvisosStore()
const { pedidos, pedidosGrupos, perPage, sectores, tiposMenu, cargando } = storeToRefs(store)

const nombreSector = (id) => sectores.value.find((x) => String(x.id) === String(id))?.nombre ?? `Sector ${id}`
const nombreMenu = (id) => tiposMenu.value.find((x) => String(x.id) === String(id))?.nombre ?? `Menú ${id}`


// Sincronización de estado con la URL
const enQuery = (clave, porDefecto = '') =>
  computed({
    get: () => route.query[clave] || porDefecto,
    set: (v) => router.replace({ query: { ...route.query, [clave]: v || undefined } }),
  })

const vista = enQuery('vista', 'diaria')
const fecha = enQuery('fecha', hoy)
const agruparPor = enQuery('agrupar', 'sector')
const filtros = reactive({
  sector: enQuery('sector'),
  comida: enQuery('comida'),
  menu: enQuery('menu'),
  condicion: enQuery('condicion'),
  estado: enQuery('estado'),
})
const mesVisible = ref(fecha.value.slice(0, 7))

/* ───────────────────────── Carga de Datos ───────────────────────── */
// `filtrosServidor` (con los filtros que se mandan a la API) se define más abajo, después de `rango`.
async function cargarInicial() {
  try {
    await store.cargarTodo(filtrosServidor.value)
  } catch (e) {
    notifyApiError(e, { onRetry: cargarInicial })
  }
}

async function recargarPedidos() {
  try {
    await store.cargarPedidos(filtrosServidor.value)
  } catch (e) {
    notifyApiError(e, { onRetry: recargarPedidos })
  }
}

onMounted(cargarInicial)

const VENTANA_MESES = 6
const fechasInfo = ref([]) // [{ fecha, pendientes, autorizados, rechazados }]
let ultimaPeticionFechas = 0

async function cargarFechas() {
  const peticion = ++ultimaPeticionFechas
  const [y, m] = mesVisible.value.split('-').map(Number)
  const desde = aIso(new Date(y, m - 1 - VENTANA_MESES, 1))
  const hasta = aIso(new Date(y, m + VENTANA_MESES, 0)) // último día del mes final de la ventana
  try {
    // No pasamos `estado` para que el calendario marque siempre todos los días con pedidos
    const res = await api.listarFechas({ desde, hasta, sectorId: filtros.sector })
    if (peticion === ultimaPeticionFechas) fechasInfo.value = res // ignora respuestas viejas
  } catch (e) {
    if (peticion === ultimaPeticionFechas) notifyApiError(e, { onRetry: cargarFechas })
  }
}

// Se vuelve a pedir solo al cambiar de mes o de sector
watch([mesVisible, () => filtros.sector], cargarFechas, { immediate: true })

/* ───────────────────────── Navegación y Calendario ───────────────────────── */
const rango = computed(() => (vista.value === 'diaria' ? [fecha.value, fecha.value] : [lunes(fecha.value), addDays(lunes(fecha.value), 6)]))

/* Filtros que se mandan al servidor. El servidor hace todo el filtrado, así que solo se descargan
   los pedidos del período elegido.
   - tabla: pedidos de la tabla y las tarjetas, con todos los filtros.
   - grupos: pedidos de los totales agrupados; al agrupar por una dimensión se omite el filtro de esa
     misma dimensión (por sector: el sector; por comida: la comida; por menú: el menú). */
const filtrosServidor = computed(() => {
  const dim = agruparPor.value
  const base = {
    fechaDesde: rango.value[0],
    fechaHasta: rango.value[1],
    estado: filtros.estado || undefined,
    condicion: filtros.condicion || undefined,
  }
  return {
    tabla: {
      ...base,
      sectorId: filtros.sector || undefined,
      comida: filtros.comida || undefined,
      menuId: filtros.menu || undefined,
    },
    grupos: {
      ...base,
      sectorId: (dim !== 'sector' && filtros.sector) || undefined,
      comida: (dim !== 'comida' && filtros.comida) || undefined,
      menuId: (dim !== 'menu' && filtros.menu) || undefined,
    },
  }
})

// Se vuelve a pedir al servidor cuando cambia el período o cualquier filtro que le afecta.
watch(() => JSON.stringify(filtrosServidor.value), recargarPedidos)

const esPeriodoAnterior = computed(() => rango.value[1] < hoy)
const etiquetaPeriodo = computed(() =>
  vista.value === 'diaria'
    ? `${DIAS[fromISO(fecha.value).getDay()]} ${formatDate(fecha.value)}`
    : `Semana del ${formatDate(rango.value[0])} al ${formatDate(rango.value[1])}`,
)

const infoPorFecha = computed(() => new Map(fechasInfo.value.map((f) => [f.fecha, f])))
const diasConPedidos = computed(() => new Set(infoPorFecha.value.keys()))
const fechasOrdenadas = computed(() => [...diasConPedidos.value].sort())
const anclas = computed(() => (vista.value === 'diaria' ? fechasOrdenadas.value : [...new Set(fechasOrdenadas.value.map(lunes))]))
const anclaActual = computed(() => (vista.value === 'diaria' ? fecha.value : lunes(fecha.value)))
const anterior = computed(() => [...anclas.value].reverse().find((a) => a < anclaActual.value))
const siguiente = computed(() => anclas.value.find((a) => a > anclaActual.value))

function ir(a) { if (a) { fecha.value = a; mesVisible.value = a.slice(0, 7) } }

const etiquetaMes = computed(() => {
  const [y, m] = mesVisible.value.split('-').map(Number)
  return new Intl.DateTimeFormat('es-AR', { month: 'long', year: 'numeric' }).format(new Date(y, m - 1, 1))
})

function cambiarMes(n) {
  const [y, m] = mesVisible.value.split('-').map(Number)
  const d = new Date(y, m - 1 + n, 1)
  mesVisible.value = `${d.getFullYear()}-${pad(d.getMonth() + 1)}`
}

const celdas = computed(() => {
  const [y, m] = mesVisible.value.split('-').map(Number)
  const vacias = (new Date(y, m - 1, 1).getDay() + 6) % 7
  const total = new Date(y, m, 0).getDate()
  const out = Array.from({ length: vacias }, () => null)
  for (let d = 1; d <= total; d++) {
    const iso = `${y}-${pad(m)}-${pad(d)}`
    const info = infoPorFecha.value.get(iso)
    out.push({
      d,
      iso,
      conDatos: Boolean(info),
      pendientes: info?.pendientes ?? 0,
      detalle: info ? `${info.pendientes} pendientes, ${info.autorizados} autorizados, ${info.rechazados} rechazados` : '',
      enRango: iso >= rango.value[0] && iso <= rango.value[1],
    })
  }
  return out
})

function limpiarFiltros() {
  const q = { ...route.query }
  ;['sector', 'comida', 'menu', 'condicion', 'estado'].forEach((k) => delete q[k])
  router.replace({ query: q })
}
const verPendientes = () => { filtros.estado = 'confirmado' }

/* ───────────────────────── Cálculos de Métricas ───────────────────────── */
// Los totales de cada pedido ya vienen filtrados por el servidor (comida, menú y condición).
function sumar(totalesMap) {
  let n = 0
  for (const porMenu of Object.values(totalesMap ?? {})) {
    for (const cant of Object.values(porMenu)) n += cant
  }
  return n
}

const contarPedido = (p) => ({
  pedidas: sumar(p.totalesPedidos),
  autorizadas: sumar(p.totalesAutorizados),
})

// `pedidos` ya trae solo los del período y los filtros elegidos: acá solo se ordenan.
const pedidosEnPeriodo = computed(() =>
  pedidos.value
    .filter((p) => contarPedido(p).pedidas > 0)
    .sort((a, b) => a.fecha.localeCompare(b.fecha) || nombreSector(a.sectorId).localeCompare(nombreSector(b.sectorId))),
)

const filas = computed(() => pedidosEnPeriodo.value.map((p) => ({ p, ...contarPedido(p) })))

const totales = computed(() => {
  const lista = pedidosEnPeriodo.value

  return {
    totalesPedidos: lista.length,
    autorizados: lista.filter((p) => p.estado === 'autorizado').length,
    rechazados: lista.filter((p) => p.estado === 'rechazado').length,
    pendientes: lista.filter((p) => p.estado === 'confirmado').length,
  }
})

/* Pedidos que alimentan los totales agrupados: los trae el servidor ya filtrados por período y por
   todos los filtros, salvo el de la dimensión agrupada (ver `filtrosServidor`), para ver todos sus valores. */
const pedidosParaGrupos = computed(() => pedidosGrupos.value)

const leyendaAlcance = computed(() => {
  const dim = agruparPor.value
  const partes = [etiquetaPeriodo.value]
  if (filtros.sector && dim !== 'sector') partes.push(nombreSector(filtros.sector))
  if (filtros.comida && dim !== 'comida') partes.push(COMIDA_LABEL[filtros.comida] ?? filtros.comida)
  if (filtros.menu && dim !== 'menu') partes.push(nombreMenu(filtros.menu))
  if (filtros.estado) partes.push(ESTADO_LABEL[filtros.estado] ?? filtros.estado)
  return partes.join(' · ')
})

const etiquetaGrupo = computed(() => AGRUPACIONES.find((a) => a.id === agruparPor.value)?.label ?? 'Grupo')
const grupos = computed(() => {
  const m = new Map()
  const dim = agruparPor.value
  const nuevoGrupo = (etiqueta, orden) => ({ etiqueta, orden, pedidas: 0, autorizadas: 0 })
  const ordenComida = (c) => (COMIDAS.includes(c) ? String(COMIDAS.indexOf(c)) : `9${c}`)

  // Se parte de todos los valores de la dimensión en 0, para que aparezcan aunque no tengan pedidos.
  // Por fecha se precargan los días del período: uno en vista diaria, siete en la semanal.
  if (dim === 'fecha') {
    for (let d = rango.value[0]; d <= rango.value[1]; d = addDays(d, 1)) {
      m.set(formatDate(d), nuevoGrupo(formatDate(d), d))
    }
  }
  if (dim === 'sector') sectores.value.forEach((s) => m.set(s.nombre, nuevoGrupo(s.nombre, s.nombre)))
  if (dim === 'comida') COMIDAS.forEach((c) => m.set(COMIDA_LABEL[c], nuevoGrupo(COMIDA_LABEL[c], ordenComida(c))))
  if (dim === 'menu') tiposMenu.value.forEach((t) => m.set(t.nombre, nuevoGrupo(t.nombre, t.nombre)))

  for (const p of pedidosParaGrupos.value) {
    for (const [comida, porMenu] of Object.entries(p.totalesPedidos)) {
      for (const [menu, cant] of Object.entries(porMenu)) {
        if (!cant) continue
        const etiqueta = { sector: nombreSector(p.sectorId), fecha: formatDate(p.fecha), comida: COMIDA_LABEL[comida] ?? comida, menu: nombreMenu(menu) }[agruparPor.value]
        const orden = dim === 'fecha' ? p.fecha : dim === 'comida' ? ordenComida(comida) : etiqueta

        const cantAut = p.totalesAutorizados?.[comida]?.[menu] ?? 0
        const g = m.get(etiqueta) || nuevoGrupo(etiqueta, orden)
        g.pedidas += cant
        g.autorizadas += p.estado === 'rechazado' ? 0 : cantAut // un pedido rechazado no tiene comidas autorizadas
        m.set(etiqueta, g)
      }
    }
  }
  return [...m.values()].sort((a, b) => a.orden.localeCompare(b.orden))
})

const totalesAgrupados = computed(() =>
  grupos.value.reduce(
    (acc, g) => ({
      pedidas: acc.pedidas + g.pedidas,
      autorizadas: acc.autorizadas + g.autorizadas,
    }),
    { pedidas: 0, autorizadas: 0 },
  ),
)

function abrirDetalle(id) {
  router.push({ name: 'autorizacion-detalle', params: { id } })
}

/* ───────────────────────── Exportación CSV ───────────────────────── */
// Personas autorizadas del período que se está viendo, con los mismos filtros que la tabla.
const { run: exportarDetalle, loading: exportando } = useAsyncAction(async () => {
  const f = filtrosServidor.value.tabla
  try {
    await descargarComidasAutorizadasCsv(f)
    avisos.exito('Se descargó el listado de personas autorizadas.')
  } catch (e) {
    notifyApiError(e, { onRetry: exportarDetalle })
  }
})

/* ───────────────────────── Exportación CSV de totales ───────────────────────── */
// Lo genera el backend (GET /summaries/authorizations?formato=csv) con el mismo agrupamiento, período y
// filtros que la tabla "Totales agrupados" (`filtrosServidor.grupos` omite el filtro de la dimensión agrupada).
const { run: exportarTotales, loading: exportandoTotales } = useAsyncAction(async () => {
  try {
    await descargarTotalesCsv(filtrosServidor.value.grupos, agruparPor.value)
    avisos.exito(`Se descargaron los totales por ${etiquetaGrupo.value.toLowerCase()}.`)
  } catch (e) {
    notifyApiError(e, { onRetry: exportarTotales })
  }
})
</script>

<template>
  <div class="aut-container">
    <h1 class="sr-only">Autorización de pedidos</h1>

    <div v-if="cargando" class="card" style="padding: 24px; text-align: center;">
      <p style="margin: 0; color: var(--text-muted);">Cargando pedidos…</p>
    </div>

    <template v-else>
      <!-- ═════════════ NAVEGACIÓN, CALENDARIO Y FILTROS ═════════════ -->
      <section class="card" style="padding: 20px; margin-bottom: 18px;">
        <div class="toolbar" style="margin-bottom: 14px;">
          <div class="toolbar__group">
            <button type="button" class="btn" :class="vista === 'diaria' ? 'btn-primary' : 'btn-secondary'" @click="vista = 'diaria'">Diaria</button>
            <button type="button" class="btn" :class="vista === 'semanal' ? 'btn-primary' : 'btn-secondary'" @click="vista = 'semanal'">Semanal</button>
          </div>
          <div class="toolbar__group">
            <button type="button" class="btn btn-secondary" :disabled="!anterior" @click="ir(anterior)">Anterior</button>
            <strong class="periodo">{{ etiquetaPeriodo }}</strong>
            <button type="button" class="btn btn-secondary" :disabled="!siguiente" @click="ir(siguiente)">Siguiente</button>
          </div>
        </div>

        <p v-if="esPeriodoAnterior" class="nota-solo-lectura">Período anterior: solo se puede consultar.</p>

        <details class="calendario-caja" open>
          <summary>Calendario (días con pedidos marcados; en ámbar, los que tienen pendientes)</summary>
          <div class="calendario">
            <div class="cal-nav">
              <button type="button" class="btn-icono" aria-label="Mes anterior" @click="cambiarMes(-1)">‹</button>
              <strong class="mes">{{ etiquetaMes }}</strong>
              <button type="button" class="btn-icono" aria-label="Mes siguiente" @click="cambiarMes(1)">›</button>
            </div>
            <div class="cal-grid">
              <span v-for="d in DIAS_CORTOS" :key="d" class="cal-dia-nombre" aria-hidden="true">{{ d }}</span>
              <template v-for="(c, i) in celdas" :key="i">
                <span v-if="!c" />
                <button
                  v-else
                  type="button"
                  class="cal-dia"
                  :class="{ 'con-datos': c.conDatos, 'en-rango': c.enRango, 'con-pendientes': c.pendientes > 0 }"
                  :style="c.pendientes > 0 && !c.enRango ? 'background: var(--amber-bg); color: var(--amber-fg); font-weight: 600;' : ''"
                  :title="c.detalle"
                  :aria-label="c.detalle ? `${c.d}: ${c.detalle}` : String(c.d)"
                  :disabled="!c.conDatos"
                  @click="ir(c.iso)"
                >
                  {{ c.d }}
                </button>
              </template>
            </div>
          </div>
        </details>

        <!-- Filtros Integrados -->
        <form class="filtros" @submit.prevent>
          <div class="form-group">
            <label for="f-sector">Sector</label>
            <select id="f-sector" v-model="filtros.sector" class="field-select">
              <option value="">Todos</option>
              <option v-for="s in sectores" :key="s.id" :value="s.id">{{ s.nombre }}</option>
            </select>
          </div>
          <div class="form-group">
            <label for="f-comida">Tipo de comida</label>
            <select id="f-comida" v-model="filtros.comida" class="field-select">
              <option value="">Todas</option>
              <option v-for="c in COMIDAS" :key="c" :value="c">{{ COMIDA_LABEL[c] }}</option>
            </select>
          </div>
          <div class="form-group">
            <label for="f-menu">Tipo de menú</label>
            <select id="f-menu" v-model="filtros.menu" class="field-select">
              <option value="">Todos</option>
              <option v-for="m in tiposMenu" :key="m.id" :value="m.id">{{ m.nombre }}</option>
            </select>
          </div>
          <div class="form-group">
            <label for="f-cond">Condición</label>
            <select id="f-cond" v-model="filtros.condicion" class="field-select">
              <option value="">Todas</option>
              <option v-for="c in CONDICIONES" :key="c">{{ c }}</option>
            </select>
          </div>
          <div class="form-group">
            <label for="f-estado">Estado</label>
            <select id="f-estado" v-model="filtros.estado" class="field-select">
              <option value="">Todos</option>
              <option v-for="(l, k) in ESTADO_LABEL" :key="k" :value="k">{{ l }}</option>
            </select>
          </div>
          <div class="filtros__acciones">
            <button type="button" class="btn btn-secondary" @click="limpiarFiltros">Limpiar</button>
          </div>
        </form>
      </section>

      <!-- Métricas de Pedidos -->
      <div class="stats-row" style="margin-bottom: 18px;">
        <div class="stat-card">
          <span class="stat-card__label">Total de Pedidos</span>
          <span class="stat-card__value">{{ totales.totalesPedidos }}</span>
        </div>
        <div class="stat-card">
          <span class="stat-card__label">Pedidos Autorizados</span>
          <span class="stat-card__value" style="color: var(--success-fg);">{{ totales.autorizados }}</span>
        </div>
        <div class="stat-card" :style="totales.rechazados > 0 ? 'border-color: var(--danger-fg); background: var(--danger-bg);' : ''">
          <span class="stat-card__label" :style="totales.rechazados > 0 ? 'color: var(--danger-fg); font-weight: 600;' : ''">Pedidos Rechazados</span>
          <span class="stat-card__value" :style="totales.rechazados > 0 ? 'color: var(--danger-fg);' : ''">{{ totales.rechazados }}</span>
        </div>
        <div class="stat-card" :style="totales.pendientes > 0 ? 'border-color: var(--amber-fg); background: var(--amber-bg);' : ''">
          <span class="stat-card__label" :style="totales.pendientes > 0 ? 'color: var(--amber-fg); font-weight: 600;' : ''">Pedidos Pendientes</span>
          <span class="stat-card__value" :style="totales.pendientes > 0 ? 'color: var(--amber-fg);' : ''">{{ totales.pendientes }}</span>
        </div>
      </div>

      <div v-if="totales.pendientes > 0" class="banner-pend" role="status">
        <span><strong>{{ totales.pendientes }}</strong> {{ totales.pendientes === 1 ? 'pedido pendiente' : 'pedidos pendientes' }} de autorización en este período.</span>
        <button v-if="filtros.estado !== 'confirmado'" type="button" class="btn btn-secondary btn-sm" @click="verPendientes">Ver solo pendientes</button>
      </div>

      <!-- ═════════════ TABLA PRINCIPAL DE PEDIDOS ═════════════ -->
      <AutorizacionTabla
        :filas="filas"
        :sectores="sectores"
        :hoy="hoy"
        :por-pagina="perPage"
        :exportando="exportando"
        @abrir-detalle="abrirDetalle"
        @exportar="exportarDetalle"
      />

      <!-- ═════════════ TOTALES AGRUPADOS ═════════════ -->
      <section class="card" style="padding: 20px;">
        <div class="toolbar" style="margin-bottom: 14px;">
          <div>
            <h2 style="font-size: 16px; margin: 0;">Totales agrupados</h2>
            <p style="margin: 4px 0 0; font-size: 13px; color: var(--text-muted);">{{ leyendaAlcance }}</p>
          </div>
          <div class="toolbar__group">
            <button v-for="o in AGRUPACIONES" :key="o.id" type="button" class="btn" :class="agruparPor === o.id ? 'btn-primary' : 'btn-secondary'" @click="agruparPor = o.id">
              {{ o.label }}
            </button>
          </div>
        </div>

        <div style="margin-bottom: 12px;">
          <button type="button" class="btn btn-secondary" :disabled="!grupos.length || exportandoTotales" @click="exportarTotales">
            {{ exportandoTotales ? 'Exportando…' : `Exportar totales por ${etiquetaGrupo.toLowerCase()} (CSV)` }}
          </button>
        </div>

        <div v-if="grupos.length" class="table-scroll">
          <table class="tabla-compacta" style="max-width: 650px;">
            <thead>
              <tr>
                <th scope="col">{{ etiquetaGrupo }}</th>
                <th scope="col" class="num">Pedidas</th>
                <th scope="col" class="num">Autorizadas</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="g in grupos" :key="g.etiqueta">
                <td>{{ g.etiqueta }}</td>
                <td class="num">{{ g.pedidas }}</td>
                <td class="num">{{ g.autorizadas }}</td>
              </tr>
            </tbody>
            <tfoot>
              <tr style="font-weight: 600; background: var(--border-light);">
                <td>Total</td>
                <td class="num">{{ totalesAgrupados.pedidas }}</td>
                <td class="num">{{ totalesAgrupados.autorizadas }}</td>
              </tr>
            </tfoot>
          </table>
        </div>
      </section>
    </template>
  </div>
</template>
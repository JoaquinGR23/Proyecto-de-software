<script setup>
/**
 * AutorizacionView.vue — Módulo de Autorización (Servicio de Alimentación)
 * Vue 3 + Composition API + Pinia.
 */
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { useAutorizacionStore } from '../stores/autorizacion'
import { aIso, formatearFecha as fmt } from '../utils/fechas'

import AutorizacionTabla from '../components/autorizacion/AutorizacionTabla.vue'
import AutorizacionDetalleModal from '../components/autorizacion/AutorizacionDetalleModal.vue'

/* Estilos específicos extraídos a un CSS independiente */
import '../assets/autorizacion.css'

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
const { pedidos, sectores, tiposMenu, cargando } = storeToRefs(store)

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

const aviso = ref(null)
const avisar = (tipo, texto) => { aviso.value = { tipo, texto } }
const detalle = ref(null)
const enviando = ref(false)

/* ───────────────────────── Carga de Datos ───────────────────────── */
const filtrosServidor = () => (filtros.condicion ? { condicion: filtros.condicion } : {})

onMounted(async () => {
  try {
    await store.cargarTodo(filtrosServidor())
  } catch (e) {
    avisar('error', e.message || 'No se pudieron cargar los datos.')
  }
})

watch(() => filtros.condicion, async () => {
  try {
    await store.cargarPedidos(filtrosServidor())
  } catch (e) {
    avisar('error', e.message || 'No se pudieron cargar los pedidos.')
  }
})

/* ───────────────────────── Navegación y Calendario ───────────────────────── */
const rango = computed(() => (vista.value === 'diaria' ? [fecha.value, fecha.value] : [lunes(fecha.value), addDays(lunes(fecha.value), 6)]))
const esPeriodoAnterior = computed(() => rango.value[1] < hoy)
const etiquetaPeriodo = computed(() =>
  vista.value === 'diaria'
    ? `${DIAS[fromISO(fecha.value).getDay()]} ${fmt(fecha.value)}`
    : `Semana del ${fmt(rango.value[0])} al ${fmt(rango.value[1])}`,
)

const diasConPedidos = computed(() => new Set(pedidos.value.map((p) => p.fecha)))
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
    out.push({ d, iso, conDatos: diasConPedidos.value.has(iso), enRango: iso >= rango.value[0] && iso <= rango.value[1] })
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
function sumar(totalesMap, { comida = '', menu = '' } = {}) {
  let n = 0
  for (const [c, porMenu] of Object.entries(totalesMap ?? {})) {
    if (comida && c !== comida) continue
    for (const [m, cant] of Object.entries(porMenu)) {
      if (menu && String(menu) !== m) continue
      n += cant
    }
  }
  return n
}

const contarPedido = (p) => ({
  pedidas: sumar(p.totalesPedidos, { comida: filtros.comida, menu: filtros.menu }),
  autorizadas: sumar(p.totalesAutorizados, { comida: filtros.comida, menu: filtros.menu }),
})

const pedidosEnPeriodo = computed(() =>
  pedidos.value
    .filter((p) => p.fecha >= rango.value[0] && p.fecha <= rango.value[1])
    .filter((p) => (!filtros.sector || String(p.sectorId) === String(filtros.sector)) && (!filtros.estado || p.estado === filtros.estado))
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

const etiquetaGrupo = computed(() => AGRUPACIONES.find((a) => a.id === agruparPor.value)?.label ?? 'Grupo')
const grupos = computed(() => {
  const m = new Map()
  for (const p of pedidosEnPeriodo.value) {
    for (const [comida, porMenu] of Object.entries(p.totalesPedidos)) {
      if (filtros.comida && comida !== filtros.comida) continue
      for (const [menu, cant] of Object.entries(porMenu)) {
        if (filtros.menu && String(filtros.menu) !== menu) continue
        const etiqueta = { sector: nombreSector(p.sectorId), fecha: fmt(p.fecha), comida: COMIDA_LABEL[comida] ?? comida, menu: nombreMenu(menu) }[agruparPor.value]
        const orden = agruparPor.value === 'fecha' ? p.fecha : etiqueta
        
        const cantAut = p.totalesAutorizados?.[comida]?.[menu] ?? 0
        const cantRech = p.estado === 'rechazado' ? cant : (p.estado === 'autorizado' ? cant - cantAut : 0)

        const g = m.get(etiqueta) || { etiqueta, orden, pedidas: 0, autorizadas: 0, rechazadas: 0 }
        g.pedidas += cant
        g.autorizadas += cantAut
        g.rechazadas += cantRech
        m.set(etiqueta, g)
      }
    }
  }
  return [...m.values()].sort((a, b) => a.orden.localeCompare(b.orden))
})

/* ───────────────────────── Acciones del Modal ───────────────────────── */
async function abrirDetalle(id) {
  try {
    const p = await store.obtenerPedido(id)
    detalle.value = { ...p, sectorNombre: nombreSector(p.sectorId) }
  } catch (e) {
    avisar('error', e.message || 'No se pudo cargar el pedido.')
  }
}

function cerrarDetalle() { detalle.value = null }

async function confirmar(decisiones) {
  const p = detalle.value
  enviando.value = true
  try {
    await store.autorizar(p.id, { version: p.version, decisiones })
    avisar('ok', p.estado === 'autorizado' ? 'Autorización corregida con éxito.' : 'Pedido autorizado.')
    cerrarDetalle()
  } catch (e) {
    avisar('error', e.message || 'Error al autorizar el pedido.')
  } finally {
    enviando.value = false
  }
}

async function rechazar(motivoTexto) {
  const p = detalle.value
  if (!p) return

  enviando.value = true
  try {
    // Le pasamos a Pinia el objeto con la versión (updated_at) y el motivo
    await store.rechazar(p.id, { 
      version: p.version, 
      motivo: motivoTexto 
    })
    avisar('ok', 'Pedido rechazado.')
    cerrarDetalle()
  } catch (e) {
    avisar('error', e.message || 'Error al rechazar el pedido.')
  } finally {
    enviando.value = false
  }
}
</script>

<template>
  <div class="aut-container">
    <h1 class="sr-only">Autorización de pedidos</h1>

    <!-- Banner de Avisos -->
    <div aria-live="polite">
      <div v-if="aviso" class="aviso" :class="aviso.tipo" :role="aviso.tipo === 'error' ? 'alert' : 'status'">
        <span>{{ aviso.texto }}</span>
        <button type="button" class="btn btn-secondary btn-sm" @click="aviso = null">Cerrar</button>
      </div>
    </div>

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
          <summary>Calendario (días con pedidos marcados)</summary>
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
                <button v-else type="button" class="cal-dia" :class="{ 'con-datos': c.conDatos, 'en-rango': c.enRango }" :disabled="!c.conDatos" @click="ir(c.iso)">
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
        @abrir-detalle="abrirDetalle"
      />

      <!-- ═════════════ TOTALES AGRUPADOS ═════════════ -->
      <section class="card" style="padding: 20px;">
        <div class="toolbar" style="margin-bottom: 14px;">
          <h2 style="font-size: 16px; margin: 0;">Totales agrupados</h2>
          <div class="toolbar__group">
            <button v-for="o in AGRUPACIONES" :key="o.id" type="button" class="btn" :class="agruparPor === o.id ? 'btn-primary' : 'btn-secondary'" @click="agruparPor = o.id">
              {{ o.label }}
            </button>
          </div>
        </div>

        <div v-if="grupos.length" class="table-scroll">
          <table class="tabla-compacta" style="max-width: 650px;">
            <thead>
              <tr>
                <th scope="col">{{ etiquetaGrupo }}</th>
                <th scope="col" class="num">Pedidas</th>
                <th scope="col" class="num">Autorizadas</th>
                <th scope="col" class="num">Rechazadas</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="g in grupos" :key="g.etiqueta">
                <td>{{ g.etiqueta }}</td>
                <td class="num">{{ g.pedidas }}</td>
                <td class="num">{{ g.autorizadas }}</td>
                <td class="num">{{ g.rechazadas }}</td>
              </tr>
            </tbody>
            <tfoot>
              <tr style="font-weight: 600; background: var(--border-light);">
                <td>Total</td>
                <td class="num">{{ totales.pedidas }}</td>
                <td class="num">{{ totales.autorizadas }}</td>
                <td class="num">{{ totales.rechazadas }}</td>
              </tr>
            </tfoot>
          </table>
        </div>
      </section>
    </template>

    <!-- ═════════════ MODAL DETALLE ═════════════ -->
    <AutorizacionDetalleModal
      v-if="detalle"
      :pedido="detalle"
      :tipos-menu="tiposMenu"
      :enviando="enviando"
      @cerrar="cerrarDetalle"
      @confirmar="confirmar"
      @rechazar="rechazar"
    />
  </div>
</template>
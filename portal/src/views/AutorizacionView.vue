<script setup>
/**
 * AutorizacionView.vue — Módulo de Autorización (Servicio de Alimentación)
 * Vue 3 + Composition API, sin librerías externas.
 *
 * Los datos vienen de la API a través del store (stores/autorizacion.js) y del servicio
 * (services/autorizacionApi.js).
 */
import { ref, reactive, computed, watch, nextTick, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { useAutorizacionStore } from '../stores/autorizacion'
import { pad, fromISO, fmt, addDays, lunes, hoy } from '../utils/fechas'

/* ───────────────────────── Constantes y utilidades ───────────────────────── */
const COMIDAS = ['desayuno', 'almuerzo', 'merienda', 'cena']
const COMIDA_LABEL = { desayuno: 'Desayuno', almuerzo: 'Almuerzo', merienda: 'Merienda', cena: 'Cena' }
const CONDICIONES = ['Regular', 'Excepción']
const ESTADO_LABEL = { confirmado: 'Pendiente', autorizado: 'Autorizado', rechazado: 'Rechazado' }
const DIAS = ['Domingo', 'Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado']
const DIAS_CORTOS = ['L', 'M', 'X', 'J', 'V', 'S', 'D']



/* ───────────────────────── Estado ───────────────────────── */
const route = useRoute()
const router = useRouter()
const store = useAutorizacionStore()
const { pedidos, sectores, tiposMenu, cargando } = storeToRefs(store)

const nombreSector = (id) => sectores.value.find((x) => String(x.id) === String(id))?.nombre ?? `Sector ${id}`
const nombreMenu = (id) => tiposMenu.value.find((x) => String(x.id) === String(id))?.nombre ?? `Menú ${id}`
const etiquetaEstado = (e) => ESTADO_LABEL[e] ?? e
const esExcepcion = (s) => String(s.condicion).toLowerCase().startsWith('excep')

// Vista, fecha y filtros viven en la URL (query): se pueden compartir y sobreviven al recargar.
const enQuery = (clave, porDefecto = '') =>
  computed({
    get: () => route.query[clave] || porDefecto,
    set: (v) => router.replace({ query: { ...route.query, [clave]: v || undefined } }),
  })
const vista = enQuery('vista', 'diaria')
const fecha = enQuery('fecha', hoy)
const agruparPor = enQuery('agrupar', 'sector')
const filtros = reactive({
  sector: enQuery('sector'), comida: enQuery('comida'), menu: enQuery('menu'),
  condicion: enQuery('condicion'), estado: enQuery('estado'),
})
const mesVisible = ref(fecha.value.slice(0, 7))

const aviso = ref(null) // { tipo: 'ok' | 'error', texto }
const avisar = (tipo, texto) => { aviso.value = { tipo, texto } }

/* Detalle de un pedido */
const detalle = ref(null) // pedido abierto, con sus solicitudes
const borrador = reactive({}) // idSolicitud -> true | false (cambios sin guardar)
const seleccion = ref([])
const confirmando = ref(false)
const rechazando = ref(false)
const motivo = ref('')
const errorMotivo = ref('')
const enviando = ref(false)
const tituloDetalle = ref(null)

/* ───────────────────────── Carga ───────────────────────── */
// La condición (Regular / Excepción) se filtra en el servidor porque los totales no la distinguen.
const filtrosServidor = () => (filtros.condicion ? { condicion: filtros.condicion } : {})
onMounted(async () => {
  try {
    await store.cargarTodo(filtrosServidor())
  } catch (e) {
    avisar('error', e.message || 'No se pudieron cargar los datos. Recargá la página para intentar de nuevo.')
  }
})
watch(() => filtros.condicion, async () => {
  try { await store.cargarPedidos(filtrosServidor()) } catch (e) { avisar('error', e.message || 'No se pudieron cargar los pedidos.') }
})

/* ───────────────────────── Período, calendario y navegación ───────────────────────── */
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

/* ───────────────────────── Filtros y cálculos ───────────────────────── */
// Los totales vienen como { comida: { menuId: cantidad } }; se suman respetando los filtros de comida y menú.
function sumar(totales, { comida = '', menu = '' } = {}) {
  let n = 0
  for (const [c, porMenu] of Object.entries(totales ?? {})) {
    if (comida && c !== comida) continue
    for (const [m, cant] of Object.entries(porMenu)) {
      if (menu && String(menu) !== m) continue
      n += cant
    }
  }
  return n
}
const contarPedido = (p) => {
  const f = { comida: filtros.comida, menu: filtros.menu }
  return { pedidas: sumar(p.totalesPedidos, f), autorizadas: sumar(p.totalesAutorizados, f) }
}

const pedidosEnPeriodo = computed(() =>
  pedidos.value
    .filter((p) => p.fecha >= rango.value[0] && p.fecha <= rango.value[1])
    .filter((p) => (!filtros.sector || String(p.sectorId) === String(filtros.sector)) && (!filtros.estado || p.estado === filtros.estado))
    .filter((p) => contarPedido(p).pedidas > 0)
    .sort((a, b) => a.fecha.localeCompare(b.fecha) || nombreSector(a.sectorId).localeCompare(nombreSector(b.sectorId))),
)
const filas = computed(() => pedidosEnPeriodo.value.map((p) => ({ p, ...contarPedido(p) })))
const totales = computed(() => ({
  pedidas: filas.value.reduce((n, f) => n + f.pedidas, 0),
  autorizadas: filas.value.reduce((n, f) => n + f.autorizadas, 0),
  pendientes: pedidosEnPeriodo.value.filter((p) => p.estado === 'confirmado').length,
}))
const grupos = computed(() => {
  const m = new Map()
  for (const p of pedidosEnPeriodo.value) {
    for (const [comida, porMenu] of Object.entries(p.totalesPedidos)) {
      if (filtros.comida && comida !== filtros.comida) continue
      for (const [menu, cant] of Object.entries(porMenu)) {
        if (filtros.menu && String(filtros.menu) !== menu) continue
        const etiqueta = { sector: nombreSector(p.sectorId), fecha: fmt(p.fecha), comida: COMIDA_LABEL[comida] ?? comida, menu: nombreMenu(menu) }[agruparPor.value]
        const orden = agruparPor.value === 'fecha' ? p.fecha : etiqueta
        const g = m.get(etiqueta) || { etiqueta, orden, pedidas: 0, autorizadas: 0 }
        g.pedidas += cant
        g.autorizadas += p.totalesAutorizados?.[comida]?.[menu] ?? 0
        m.set(etiqueta, g)
      }
    }
  }
  return [...m.values()].sort((a, b) => a.orden.localeCompare(b.orden))
})

/* ───────────────────────── Detalle / autorización ───────────────────────── */
const pedidoActual = computed(() => detalle.value)
const hayEntregadas = computed(() => !!pedidoActual.value?.solicitudes.some((s) => s.entregada))
const motivoSoloLectura = computed(() => {
  const p = pedidoActual.value
  if (!p) return ''
  if (p.fecha < hoy) return 'Período anterior: solo se puede consultar.'
  if (p.estado === 'rechazado') return 'Este pedido fue rechazado.'
  if (hayEntregadas.value) return 'Hay comidas ya entregadas: la autorización no se puede corregir.'
  return ''
})
const puedeEditar = computed(() => !!pedidoActual.value && !motivoSoloLectura.value)
const puedeRechazar = computed(() => puedeEditar.value && pedidoActual.value.estado === 'confirmado')
const esCorreccion = computed(() => pedidoActual.value?.estado === 'autorizado')

const decision = (s) => (s.id in borrador ? borrador[s.id] : s.autorizada)
const textoDecision = (s) => ({ true: 'Autorizada', false: 'No autorizada' })[decision(s)] ?? 'Sin decidir'

function decidir(s, valor) {
  if (!puedeEditar.value) return
  if (valor === s.autorizada) delete borrador[s.id]
  else borrador[s.id] = valor
}
function aplicar(sols, valor) { sols.forEach((s) => decidir(s, valor)) }
const seleccionadas = computed(() => pedidoActual.value?.solicitudes.filter((s) => seleccion.value.includes(s.id)) ?? [])
const todasSeleccionadas = computed(() => !!pedidoActual.value && seleccion.value.length === pedidoActual.value.solicitudes.length)
function alternarTodas(e) { seleccion.value = e.target.checked ? pedidoActual.value.solicitudes.map((s) => s.id) : [] }

const resumen = computed(() => {
  const p = pedidoActual.value
  if (!p) return null
  const porComida = COMIDAS.map((c) => {
    const sols = p.solicitudes.filter((s) => s.comida === c)
    return { comida: c, pedidas: sols.length, autorizadas: sols.filter((s) => decision(s) === true).length }
  }).filter((x) => x.pedidas > 0)
  return {
    porComida,
    pedidas: p.solicitudes.length,
    autorizadas: p.solicitudes.filter((s) => decision(s) === true).length,
    sinDecidir: p.solicitudes.filter((s) => decision(s) === null).length,
    guardadas: p.solicitudes.filter((s) => s.autorizada === true).length,
  }
})
const hayCambios = computed(() => Object.keys(borrador).length > 0)
const puedeConfirmar = computed(() => hayCambios.value && resumen.value?.sinDecidir === 0)

function limpiarDetalle() {
  Object.keys(borrador).forEach((k) => delete borrador[k])
  seleccion.value = []
  confirmando.value = false
  rechazando.value = false
  motivo.value = ''
  errorMotivo.value = ''
}
async function abrirDetalle(id) {
  limpiarDetalle()
  try {
    detalle.value = await store.obtenerPedido(id)
  } catch (e) {
    avisar('error', e.message || 'No se pudo cargar el pedido.')
  }
}
function cerrarDetalle() { detalle.value = null; limpiarDetalle() }
watch(() => detalle.value?.id, async (v) => { if (v) { await nextTick(); tituloDetalle.value?.focus() } })

async function manejarError(e) {
  if (e.status === 409) {
    avisar('error', 'El pedido cambió mientras lo revisabas (otro usuario lo rechazó o el Jefe de Servicio lo modificó). Cargamos la versión actual: revisala y volvé a decidir.')
    const id = detalle.value?.id
    limpiarDetalle()
    try {
      await store.cargarPedidos()
      if (id) detalle.value = await store.obtenerPedido(id)
    } catch { cerrarDetalle() }
  } else {
    avisar('error', e.message || 'No se pudo completar la acción. Intentá de nuevo.')
  }
}
async function confirmar() {
  const p = pedidoActual.value
  enviando.value = true
  try {
    const decisiones = p.solicitudes.map((s) => ({ id: s.id, autorizada: decision(s) === true }))
    await store.autorizar(p.id, { version: p.version, decisiones })
    const corregido = esCorreccion.value
    avisar('ok', corregido ? 'Autorización corregida. Se registró tu usuario, la fecha y la hora.' : 'Pedido autorizado.')
    cerrarDetalle()
  } catch (e) { await manejarError(e) } finally { enviando.value = false }
}
async function rechazar() {
  if (!motivo.value.trim()) { errorMotivo.value = 'Escribí el motivo del rechazo.'; return }
  errorMotivo.value = ''
  const p = pedidoActual.value
  enviando.value = true
  try {
    await store.rechazar(p.id, { version: p.version, motivo: motivo.value.trim() })
    avisar('ok', 'Pedido rechazado.')
    cerrarDetalle()
  } catch (e) { await manejarError(e) } finally { enviando.value = false }
}

/* ───────────────────────── Exportación CSV (respeta filtros) ───────────────────────── */
function descargar(nombre, tabla) {
  // Separador ";" y BOM para que Excel en español lo abra bien.
  const csv = '\ufeff' + tabla.map((f) => f.map((c) => `"${String(c).replaceAll('"', '""')}"`).join(';')).join('\r\n')
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
  const a = document.createElement('a')
  a.href = url; a.download = nombre; a.click()
  URL.revokeObjectURL(url)
}
// Detalle de personas autorizadas: hay que pedir el detalle de cada pedido del período.
// TODO: usar GET /authorized-meals?formato=csv cuando apiFetch pueda devolver archivos.
async function exportarDetalle() {
  try {
    const tabla = [['Fecha', 'Apellido y nombre', 'DNI', 'Sector', 'Desayuno', 'Almuerzo', 'Merienda', 'Cena', 'Tipo de menú']]
    const detalles = await Promise.all(pedidosEnPeriodo.value.map((p) => store.obtenerPedido(p.id)))
    for (const d of detalles) {
      const personas = new Map()
      for (const s of d.solicitudes) {
        if (s.autorizada !== true) continue
        if (filtros.comida && s.comida !== filtros.comida) continue
        if (filtros.menu && String(s.menuId) !== String(filtros.menu)) continue
        if (filtros.condicion && (filtros.condicion === 'Excepción') !== esExcepcion(s)) continue
        const e = personas.get(s.personaId) || { persona: s.persona, dni: s.dni, menuId: s.menuId, comidas: {} }
        e.comidas[s.comida] = true
        personas.set(s.personaId, e)
      }
      for (const e of personas.values()) {
        tabla.push([fmt(d.fecha), e.persona, e.dni, nombreSector(d.sectorId), ...COMIDAS.map((c) => (e.comidas[c] ? 'Sí' : 'No')), nombreMenu(e.menuId)])
      }
    }
    descargar(`autorizados_detalle_${rango.value[0]}.csv`, tabla)
  } catch (e) {
    avisar('error', e.message || 'No se pudo exportar el listado.')
  }
}
// Totales por sector: se arman con los totales autorizados que ya trae el listado.
function exportarTotales() {
  const m = new Map()
  for (const p of pedidosEnPeriodo.value) {
    for (const [comida, porMenu] of Object.entries(p.totalesAutorizados)) {
      if (filtros.comida && comida !== filtros.comida) continue
      for (const [menu, cant] of Object.entries(porMenu)) {
        if (filtros.menu && String(filtros.menu) !== menu) continue
        const k = `${p.sectorId}|${menu}`
        const e = m.get(k) || { sector: nombreSector(p.sectorId), menu: nombreMenu(menu), n: Object.fromEntries(COMIDAS.map((c) => [c, 0])) }
        if (comida in e.n) e.n[comida] += cant
        m.set(k, e)
      }
    }
  }
  const tabla = [['Sector', 'Tipo de menú', ...COMIDAS.map((c) => COMIDA_LABEL[c])]]
  ;[...m.values()].sort((a, b) => a.sector.localeCompare(b.sector)).forEach((e) => tabla.push([e.sector, e.menu, ...COMIDAS.map((c) => e.n[c])]))
  descargar(`totales_por_sector_${rango.value[0]}.csv`, tabla)
}
</script>

<template>
  <div class="aut">
    <h1 class="solo-lectores">Autorización de pedidos</h1>

    <div class="aviso-zona" aria-live="polite">
      <div v-if="aviso" class="aviso" :class="aviso.tipo" :role="aviso.tipo === 'error' ? 'alert' : 'status'">
        <span>{{ aviso.texto }}</span>
        <button type="button" class="btn-texto" @click="aviso = null">Cerrar aviso</button>
      </div>
    </div>

    <p v-if="cargando" class="vacio">Cargando pedidos…</p>

    <!-- ═════════════ PEDIDOS ═════════════ -->
    <section v-else>
      <div class="barra">
        <div class="grupo-botones" role="group" aria-label="Tipo de vista">
          <button type="button" :aria-pressed="vista === 'diaria'" @click="vista = 'diaria'">Diaria</button>
          <button type="button" :aria-pressed="vista === 'semanal'" @click="vista = 'semanal'">Semanal</button>
        </div>
        <div class="navegacion">
          <button type="button" :disabled="!anterior" @click="ir(anterior)">Anterior</button>
          <strong class="periodo">{{ etiquetaPeriodo }}</strong>
          <button type="button" :disabled="!siguiente" @click="ir(siguiente)">Siguiente</button>
        </div>
      </div>
      <p v-if="esPeriodoAnterior" class="nota-solo-lectura">Período anterior: solo se puede consultar.</p>

      <details class="calendario-caja" open>
        <summary>Calendario (los días con pedidos están marcados)</summary>
        <div class="calendario">
          <div class="cal-nav">
            <button type="button" aria-label="Mes anterior" @click="cambiarMes(-1)">‹</button>
            <strong class="mes">{{ etiquetaMes }}</strong>
            <button type="button" aria-label="Mes siguiente" @click="cambiarMes(1)">›</button>
          </div>
          <div class="cal-grid">
            <span v-for="d in DIAS_CORTOS" :key="d" class="cal-dia-nombre" aria-hidden="true">{{ d }}</span>
            <template v-for="(c, i) in celdas" :key="i">
              <span v-if="!c" />
              <button v-else type="button" class="cal-dia" :class="{ 'con-datos': c.conDatos, 'en-rango': c.enRango }" :disabled="!c.conDatos" :aria-label="`${fmt(c.iso)}${c.conDatos ? ', con pedidos' : ', sin pedidos'}`" :aria-current="c.enRango ? 'date' : undefined" @click="ir(c.iso)">
                {{ c.d }}
              </button>
            </template>
          </div>
        </div>
      </details>

      <form class="filtros" @submit.prevent>
        <div class="campo">
          <label for="f-sector">Sector</label>
          <select id="f-sector" v-model="filtros.sector"><option value="">Todos</option><option v-for="s in sectores" :key="s.id" :value="s.id">{{ s.nombre }}</option></select>
        </div>
        <div class="campo">
          <label for="f-comida">Tipo de comida</label>
          <select id="f-comida" v-model="filtros.comida"><option value="">Todas</option><option v-for="c in COMIDAS" :key="c" :value="c">{{ COMIDA_LABEL[c] }}</option></select>
        </div>
        <div class="campo">
          <label for="f-menu">Tipo de menú</label>
          <select id="f-menu" v-model="filtros.menu"><option value="">Todos</option><option v-for="m in tiposMenu" :key="m.id" :value="m.id">{{ m.nombre }}</option></select>
        </div>
        <div class="campo">
          <label for="f-cond">Condición</label>
          <select id="f-cond" v-model="filtros.condicion"><option value="">Todas</option><option v-for="c in CONDICIONES" :key="c">{{ c }}</option></select>
        </div>
        <div class="campo">
          <label for="f-estado">Estado</label>
          <select id="f-estado" v-model="filtros.estado"><option value="">Todos</option><option v-for="(l, k) in ESTADO_LABEL" :key="k" :value="k">{{ l }}</option></select>
        </div>
      </form>

      <dl class="totales">
        <div><dt>Pedidas</dt><dd>{{ totales.pedidas }}</dd></div>
        <div><dt>Autorizadas</dt><dd>{{ totales.autorizadas }}</dd></div>
        <div :class="{ alerta: totales.pendientes > 0 }"><dt>Pedidos pendientes de autorización</dt><dd>{{ totales.pendientes }}</dd></div>
      </dl>

      <div class="acciones-fila">
        <button type="button" :disabled="!pedidosEnPeriodo.length" @click="exportarDetalle">Exportar detalle (CSV)</button>
        <button type="button" :disabled="!pedidosEnPeriodo.length" @click="exportarTotales">Exportar totales por sector (CSV)</button>
        <!-- TODO: lo implementa otra persona (POST /resident-lunches). Por ahora no hace nada. -->
        <button type="button">Generar almuerzos de residentes</button>
      </div>

      <p v-if="!filas.length" class="vacio">No hay pedidos para este período y estos filtros.</p>
      <table v-else class="tabla">
        <caption class="solo-lectores">Pedidos del período</caption>
        <thead><tr><th scope="col">Fecha</th><th scope="col">Sector</th><th scope="col">Estado</th><th scope="col">Pedidas</th><th scope="col">Autorizadas</th><th scope="col">Acción</th></tr></thead>
        <tbody>
          <tr v-for="f in filas" :key="f.p.id" :class="{ pendiente: f.p.estado === 'confirmado' }">
            <td data-label="Fecha">{{ fmt(f.p.fecha) }}</td>
            <td data-label="Sector">{{ nombreSector(f.p.sectorId) }}</td>
            <td data-label="Estado"><span class="chip" :class="f.p.estado">{{ etiquetaEstado(f.p.estado) }}</span></td>
            <td data-label="Pedidas">{{ f.pedidas }}</td>
            <td data-label="Autorizadas">{{ f.autorizadas }}</td>
            <td data-label="Acción">
              <button type="button" class="primario" @click="abrirDetalle(f.p.id)">
                {{ f.p.estado === 'confirmado' && f.p.fecha >= hoy ? 'Revisar' : 'Ver detalle' }}<span class="solo-lectores"> del pedido de {{ nombreSector(f.p.sectorId) }} del {{ fmt(f.p.fecha) }}</span>
              </button>
            </td>
          </tr>
        </tbody>
      </table>

      <div class="agrupado">
        <div class="campo">
          <label for="agrupar">Ver totales por</label>
          <select id="agrupar" v-model="agruparPor">
            <option value="sector">Sector</option><option value="fecha">Fecha</option><option value="comida">Comida</option><option value="menu">Tipo de menú</option>
          </select>
        </div>
        <table v-if="grupos.length" class="tabla tabla-simple">
          <caption class="solo-lectores">Totales agrupados</caption>
          <thead><tr><th scope="col">Grupo</th><th scope="col">Pedidas</th><th scope="col">Autorizadas</th></tr></thead>
          <tbody><tr v-for="g in grupos" :key="g.etiqueta"><td data-label="Grupo">{{ g.etiqueta }}</td><td data-label="Pedidas">{{ g.pedidas }}</td><td data-label="Autorizadas">{{ g.autorizadas }}</td></tr></tbody>
        </table>
      </div>

    </section>

    <!-- ═════════════ DETALLE DEL PEDIDO ═════════════ -->
    <div v-if="pedidoActual" class="overlay" @keydown.esc="cerrarDetalle">
      <section class="dialogo" role="dialog" aria-modal="true" aria-labelledby="titulo-detalle">
        <header class="dialogo-cab">
          <div>
            <h2 id="titulo-detalle" ref="tituloDetalle" tabindex="-1">{{ nombreSector(pedidoActual.sectorId) }} · {{ fmt(pedidoActual.fecha) }}</h2>
            <span class="chip" :class="pedidoActual.estado">{{ etiquetaEstado(pedidoActual.estado) }}</span>
          </div>
          <button type="button" @click="cerrarDetalle">Cerrar detalle</button>
        </header>

        <p v-if="motivoSoloLectura" class="nota-solo-lectura">{{ motivoSoloLectura }}</p>
        <p v-if="pedidoActual.estado === 'rechazado' && pedidoActual.motivo" class="nota-motivo"><strong>Motivo del rechazo:</strong> {{ pedidoActual.motivo }}</p>

        <dl class="totales chico">
          <div><dt>Pedidas</dt><dd>{{ pedidoActual.solicitudes.length }}</dd></div>
          <div><dt>Autorizadas (guardadas)</dt><dd>{{ resumen.guardadas }}</dd></div>
        </dl>

        <div v-if="puedeEditar" class="acciones-fila" role="group" aria-label="Acciones masivas">
          <button type="button" @click="aplicar(pedidoActual.solicitudes, true)">Autorizar pedido completo</button>
          <button type="button" @click="aplicar(pedidoActual.solicitudes.filter((s) => !esExcepcion(s)), true)">Autorizar solo regulares</button>
          <button type="button" :disabled="!seleccionadas.length" @click="aplicar(seleccionadas, true)">Autorizar seleccionadas ({{ seleccionadas.length }})</button>
          <button type="button" :disabled="!seleccionadas.length" @click="aplicar(seleccionadas, false)">No autorizar seleccionadas</button>
        </div>

        <table class="tabla">
          <caption class="solo-lectores">Solicitudes por persona y comida</caption>
          <thead>
            <tr>
              <th v-if="puedeEditar" scope="col"><input type="checkbox" :checked="todasSeleccionadas" aria-label="Seleccionar todas las solicitudes" @change="alternarTodas" /></th>
              <th scope="col">Persona</th><th scope="col">DNI</th><th scope="col">Comida</th><th scope="col">Menú</th><th scope="col">Condición</th><th scope="col">Decisión</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="s in pedidoActual.solicitudes" :key="s.id">
              <td v-if="puedeEditar" data-label="Seleccionar"><input v-model="seleccion" type="checkbox" :value="s.id" :aria-label="`Seleccionar ${s.persona}, ${COMIDA_LABEL[s.comida]}`" /></td>
              <td data-label="Persona">{{ s.persona }}</td>
              <td data-label="DNI">{{ s.dni }}</td>
              <td data-label="Comida">{{ COMIDA_LABEL[s.comida] }}<span v-if="s.entregada" class="chip entregada">Entregada</span></td>
              <td data-label="Menú">{{ nombreMenu(s.menuId) }}</td>
              <td data-label="Condición"><span class="chip" :class="esExcepcion(s) ? 'excepcion' : 'regular'">{{ esExcepcion(s) ? 'Excepción' : 'Regular' }}</span></td>
              <td data-label="Decisión">
                <div v-if="puedeEditar" class="decision" role="group" :aria-label="`Decisión para ${s.persona}, ${COMIDA_LABEL[s.comida]}`">
                  <button type="button" class="si" :aria-pressed="decision(s) === true" @click="decidir(s, true)">Autorizar</button>
                  <button type="button" class="no" :aria-pressed="decision(s) === false" @click="decidir(s, false)">No autorizar</button>
                </div>
                <span v-else>{{ textoDecision(s) }}</span>
              </td>
            </tr>
          </tbody>
        </table>

        <ul v-if="pedidoActual.correcciones.length" class="historial" aria-label="Historial de correcciones">
          <li v-for="(c, i) in pedidoActual.correcciones" :key="i">Corregido por {{ c.usuario }} el {{ c.fecha }} a las {{ c.hora }}.</li>
        </ul>

        <!-- Rechazo completo -->
        <div v-if="puedeRechazar" class="rechazo">
          <button v-if="!rechazando" type="button" class="peligro" @click="rechazando = true; confirmando = false">Rechazar pedido completo</button>
          <form v-else novalidate @submit.prevent="rechazar">
            <div class="campo">
              <label for="motivo">Motivo del rechazo (obligatorio)</label>
              <textarea id="motivo" v-model="motivo" rows="3" :aria-invalid="!!errorMotivo" aria-describedby="motivo-error" required />
              <p id="motivo-error" class="error" role="alert">{{ errorMotivo }}</p>
            </div>
            <div class="acciones-fila">
              <button type="submit" class="peligro" :disabled="enviando">Rechazar pedido</button>
              <button type="button" @click="rechazando = false; errorMotivo = ''">Cancelar</button>
            </div>
          </form>
        </div>

        <!-- Barra de confirmación con totales -->
        <footer v-if="puedeEditar && !rechazando" class="barra-confirmar">
          <p class="resumen-linea">
            Pedidas <strong>{{ resumen.pedidas }}</strong> · Quedarían autorizadas <strong>{{ resumen.autorizadas }}</strong>
            <span v-if="resumen.sinDecidir" class="pend"> · Sin decidir {{ resumen.sinDecidir }}</span>
          </p>
          <template v-if="!confirmando">
            <button type="button" class="primario" :disabled="!puedeConfirmar" @click="confirmando = true">
              {{ esCorreccion ? 'Revisar corrección' : 'Revisar y confirmar' }}
            </button>
            <p v-if="hayCambios && resumen.sinDecidir" class="ayuda">Decidí todas las solicitudes para poder confirmar.</p>
          </template>
          <div v-else class="confirmacion">
            <table class="tabla tabla-simple">
              <caption class="solo-lectores">Totales antes de confirmar</caption>
              <thead><tr><th scope="col">Comida</th><th scope="col">Pedidas</th><th scope="col">Quedarían autorizadas</th></tr></thead>
              <tbody><tr v-for="r in resumen.porComida" :key="r.comida"><td data-label="Comida">{{ COMIDA_LABEL[r.comida] }}</td><td data-label="Pedidas">{{ r.pedidas }}</td><td data-label="Quedarían autorizadas">{{ r.autorizadas }}</td></tr></tbody>
            </table>
            <div class="acciones-fila">
              <button type="button" class="primario" :disabled="enviando" @click="confirmar">{{ esCorreccion ? 'Confirmar corrección' : 'Confirmar autorización' }}</button>
              <button type="button" @click="confirmando = false">Volver a editar</button>
            </div>
          </div>
        </footer>
      </section>
    </div>
  </div>
</template>

<style scoped>
.aut {
  --fondo: #eef1ee; --superficie: #fff; --tinta: #1c2a2e; --tinta-suave: #4a5b60; --borde: #b9c4c4;
  --primario: #0b5563; --primario-tx: #fff; --pend: #8a4b00; --pend-bg: #fff0d1; --pend-borde: #c2740a;
  --ok: #14532d; --ok-bg: #d9f0e1; --mal: #8a1c15; --mal-bg: #fbe0de; --exc: #3d2f7d; --exc-bg: #e8e4f6;
  color: var(--tinta); line-height: 1.45;
}

/* Controles táctiles y foco */
button, select, input:not([type='checkbox']), textarea { font: inherit; min-height: 44px; border-radius: 6px; border: 1px solid var(--borde); padding: .4rem .75rem; background: var(--superficie); color: var(--tinta); }
button { cursor: pointer; font-weight: 600; }
button:disabled { opacity: .55; cursor: not-allowed; }
input[type='checkbox'] { width: 24px; height: 24px; accent-color: var(--primario); }
:focus-visible { outline: 3px solid #1a73e8; outline-offset: 2px; }
button.primario { background: var(--primario); color: var(--primario-tx); border-color: var(--primario); }
button.peligro { background: var(--mal); color: #fff; border-color: var(--mal); }
button[aria-pressed='true'] { background: var(--primario); color: #fff; border-color: var(--primario); }
.btn-texto { background: transparent; border: 0; text-decoration: underline; min-height: 44px; }
.solo-lectores { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }

/* Avisos y pestañas */
.aviso-zona { min-height: 0; }
.aviso { display: flex; flex-wrap: wrap; gap: .5rem; align-items: center; justify-content: space-between; padding: .75rem 1rem; border-radius: 8px; margin-bottom: 1rem; border: 1px solid; }
.aviso.ok { background: var(--ok-bg); color: var(--ok); border-color: var(--ok); }
.aviso.error { background: var(--mal-bg); color: var(--mal); border-color: var(--mal); }

/* Barra, calendario, filtros */
.barra { display: flex; flex-direction: column; gap: .75rem; margin-bottom: .75rem; }
.grupo-botones { display: flex; gap: .5rem; }
.navegacion { display: flex; align-items: center; justify-content: space-between; gap: .5rem; flex-wrap: wrap; }
.periodo { flex: 1; text-align: center; font-size: 1.1rem; }
.nota-solo-lectura { background: #e2e8ea; border-left: 6px solid var(--tinta-suave); padding: .6rem .9rem; border-radius: 4px; margin: .5rem 0; }
.nota-motivo { background: var(--mal-bg); border-left: 6px solid var(--mal); padding: .6rem .9rem; border-radius: 4px; }
.calendario-caja { background: var(--superficie); border: 1px solid var(--borde); border-radius: 8px; padding: .5rem .75rem; margin-bottom: 1rem; }
.calendario-caja summary { min-height: 44px; display: flex; align-items: center; cursor: pointer; font-weight: 600; }
.calendario { max-width: 22rem; }
.cal-nav { display: flex; align-items: center; justify-content: space-between; margin-bottom: .5rem; }
.mes { text-transform: capitalize; }
.cal-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 4px; }
.cal-dia-nombre { text-align: center; font-weight: 700; color: var(--tinta-suave); }
.cal-dia { min-height: 44px; padding: 0; border-color: transparent; background: transparent; color: #6b7a7e; font-weight: 400; }
.cal-dia.con-datos { color: var(--tinta); font-weight: 700; border-color: var(--primario); background: #e1f0f2; position: relative; }
.cal-dia.con-datos::after { content: ''; position: absolute; left: 50%; bottom: 5px; width: 6px; height: 6px; border-radius: 50%; background: var(--primario); transform: translateX(-50%); }
.cal-dia.en-rango { background: var(--primario); color: #fff; }
.cal-dia.en-rango::after { background: #fff; }
.filtros { display: grid; grid-template-columns: 1fr; gap: .75rem; margin-bottom: 1rem; }
.campo { display: flex; flex-direction: column; gap: .25rem; }
.campo label, .campo legend { font-weight: 600; }
fieldset.campo { border: 1px solid var(--borde); border-radius: 6px; padding: .5rem .75rem; }
.botones-form { flex-direction: row; align-items: end; gap: .5rem; flex-wrap: wrap; }
.error { color: var(--mal); margin: 0; min-height: 1.2em; font-weight: 600; grid-column: 1 / -1; }

/* Totales */
.totales { display: grid; grid-template-columns: 1fr 1fr; gap: .5rem; margin: 0 0 1rem; }
.totales div { background: var(--superficie); border: 1px solid var(--borde); border-radius: 8px; padding: .6rem .8rem; }
.totales div:last-child:nth-child(odd) { grid-column: 1 / -1; }
.totales dt { color: var(--tinta-suave); font-size: .9rem; }
.totales dd { margin: 0; font-size: 1.75rem; font-weight: 700; }
.totales .alerta { background: var(--pend-bg); border-color: var(--pend-borde); }
.totales .alerta dt { color: var(--pend); }
.totales.chico dd { font-size: 1.3rem; }
.acciones-fila { display: flex; flex-wrap: wrap; gap: .5rem; margin-bottom: 1rem; }

/* Tabla → tarjetas en móvil */
.tabla { width: 100%; border-collapse: collapse; margin-bottom: 1rem; }
.tabla thead { position: absolute; left: -9999px; }
.tabla tr { display: block; background: var(--superficie); border: 1px solid var(--borde); border-radius: 8px; margin-bottom: .6rem; overflow: hidden; }
.tabla tr.pendiente { border-left: 8px solid var(--pend-borde); }
.tabla td { display: flex; justify-content: space-between; align-items: center; gap: 1rem; padding: .5rem .8rem; border-bottom: 1px solid #e3e8e8; }
.tabla td:last-child { border-bottom: 0; }
.tabla td::before { content: attr(data-label); font-weight: 600; color: var(--tinta-suave); }
.tabla-simple { max-width: 40rem; }
.chip { display: inline-block; padding: .1rem .55rem; border-radius: 999px; font-size: .85rem; font-weight: 700; border: 1px solid; margin-left: .35rem; }
.chip.confirmado { background: var(--pend-bg); color: var(--pend); border-color: var(--pend-borde); margin-left: 0; }
.chip.autorizado { background: var(--ok-bg); color: var(--ok); border-color: var(--ok); margin-left: 0; }
.chip.rechazado { background: var(--mal-bg); color: var(--mal); border-color: var(--mal); margin-left: 0; }
.chip.excepcion { background: var(--exc-bg); color: var(--exc); border-color: var(--exc); margin-left: 0; }
.chip.regular { background: #eef1f1; color: var(--tinta); border-color: var(--borde); margin-left: 0; }
.chip.entregada { background: #e2e8ea; color: var(--tinta); border-color: var(--tinta-suave); }
.decision { display: flex; gap: .35rem; }
.decision .si[aria-pressed='true'] { background: var(--ok); border-color: var(--ok); }
.decision .no[aria-pressed='true'] { background: var(--mal); border-color: var(--mal); }
.agrupado { margin-top: 1.5rem; }
.vacio { color: var(--tinta-suave); padding: 1rem 0; }

/* Detalle */
.overlay { position: fixed; inset: 0; background: rgba(20, 30, 34, .55); display: flex; align-items: stretch; justify-content: center; z-index: 1000; }
.dialogo { background: var(--fondo); width: 100%; overflow-y: auto; padding: 1rem; }
.dialogo-cab { display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem; margin-bottom: .75rem; }
.dialogo-cab h2 { margin: 0 0 .35rem; font-size: 1.25rem; }
.historial { margin: 0 0 1rem; padding-left: 1.2rem; color: var(--tinta-suave); }
.rechazo { margin: 1rem 0; }
.rechazo textarea { width: 100%; }
.barra-confirmar { position: sticky; bottom: -1rem; background: var(--superficie); border: 1px solid var(--borde); border-radius: 8px; padding: .75rem 1rem; margin: 1rem 0 0; box-shadow: 0 -2px 8px rgba(0, 0, 0, .12); }
.resumen-linea { margin: 0 0 .6rem; }
.pend { color: var(--pend); font-weight: 700; }
.ayuda { margin: .5rem 0 0; color: var(--tinta-suave); }

/* Tablet: 768px – 1024px */
@media (min-width: 768px) {
  .barra { flex-direction: row; justify-content: space-between; align-items: center; }
  .navegacion { flex: 1; max-width: 36rem; }
  .filtros { grid-template-columns: repeat(2, 1fr); }
  .totales { grid-template-columns: repeat(3, 1fr); }
  .totales div:last-child:nth-child(odd) { grid-column: auto; }
  .tabla thead { position: static; }
  .tabla tr { display: table-row; border: 0; border-radius: 0; margin: 0; overflow: visible; }
  .tabla tr.pendiente { border-left: 0; }
  .tabla tr.pendiente td:first-child { box-shadow: inset 8px 0 0 var(--pend-borde); }
  .tabla td { display: table-cell; background: var(--superficie); border-bottom: 1px solid #e3e8e8; }
  .tabla td::before { display: none; }
  .tabla th { text-align: left; padding: .6rem .8rem; background: #dde5e5; border-bottom: 2px solid var(--borde); }
  .tabla-simple { max-width: 32rem; }
  .overlay { align-items: center; padding: 1.5rem; }
  .dialogo { max-width: 60rem; max-height: 100%; border-radius: 10px; }
}

/* Notebook / escritorio: más de 1025px */
@media (min-width: 1025px) {
  .filtros { grid-template-columns: repeat(5, 1fr); }
  .filtros .error { grid-column: 1 / -1; }
}
</style>
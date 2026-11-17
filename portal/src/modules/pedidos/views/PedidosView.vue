<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { eliminarPedido, listarPedidos, obtenerPedido } from '../services/pedidos'
import { RouterLink, useRouter } from 'vue-router'
import { listarTiposMenu } from '../services/personal'
import { cuposDelSector } from '../services/cupos'
import { useAvisosStore } from '@/stores/avisos'
import { useAuthStore } from '@/stores/auth'
import { notifyApiError } from '@/shared/notifyApiError'
import { formatDate } from '@/shared/formatDate'
import { useCorteStore } from '../stores/corte'
import EstadoCarga from '@/components/EstadoCarga.vue'
import EstadoVacio from '@/components/EstadoVacio.vue'
import PaginacionTabla from '@/components/PaginacionTabla.vue'
import BotonIcono from '@/components/BotonIcono.vue'
import ModalDialogo from '@/components/ModalDialogo.vue'

const avisos = useAvisosStore()
const router = useRouter()
const auth = useAuthStore()

const filtros = reactive({ fechaDesde: '', fechaHasta: '', tipoComida: '', estado: '', tipoMenuId: '' })
const pedidos = ref([])
const tiposMenu = ref([])
const cupos = ref({})
const verCupos = ref(true)
const paginacion = ref({ page: 1, total_pages: 1, total: 0 })
const cargando = ref(false)
const masFiltros = ref(false)

const corteStore = useCorteStore()

const estadoBadge = { confirmado: 'badge--accent', autorizado: 'badge--success', rechazado: 'badge--danger' }

const comidas = ['desayuno', 'almuerzo', 'merienda', 'cena']

// suma los menús de una comida: {"1": 3, "2": 2} -> 5
function cantidad(totales, comida) {
  const porMenu = totales[comida]
  return porMenu ? Object.values(porMenu).reduce((a, b) => a + b, 0) : 0
}

// Para celular, todas las comidas en una línea: 'Des 2 · Alm 5'
const abreviadas = { desayuno: 'Des', almuerzo: 'Alm', merienda: 'Mer', cena: 'Cen' }
function resumenComidas(totales) {
  return comidas
    .filter((c) => cantidad(totales, c))
    .map((c) => `${abreviadas[c]} ${cantidad(totales, c)}`)
    .join(' · ')
}

async function cargar(pagina = 1) {
  cargando.value = true
  try {
    const r = await listarPedidos({ ...filtros, page: pagina })
    pedidos.value = r.data
    seleccion.value = []
    paginacion.value = r.pagination
  } catch (e) {
    notifyApiError(e)
  } finally {
    cargando.value = false
  }
}

const detalle = ref(null)
const cargandoDetalle = ref(false)

// Ya revisado por Alimentación (autorizado o rechazado)
const conAutorizacion = computed(() => !!detalle.value && detalle.value.estado !== 'confirmado')

// En un pedido rechazado ninguna línea queda autorizada
const estaAutorizado = (x) => detalle.value?.estado === 'autorizado' && x.autorizado

const nombreMenu = (id) => tiposMenu.value.find((m) => m.id === id)?.nombre ?? id

// {"1": 3, "2": 1} -> [{ nombre: 'Estándar', n: 3 }, { nombre: 'Celíaco', n: 1 }]
function menusDe(porMenu = {}) {
  return Object.entries(porMenu).map(([id, n]) => ({ nombre: nombreMenu(Number(id)), n }))
}

function tituloDetalle(d) {
  const sector = auth.user?.sector?.nombre
  const partes = [sector, formatDate(d.fecha)]
  return partes.filter(Boolean).join(' · ')
}

const cantAutorizadas = (personas) => personas.filter(estaAutorizado).length

async function verDetalle(p) {
  cargandoDetalle.value = true
  detalle.value = { fecha: p.fecha, estado: p.estado, comidas: {} }
  try {
    detalle.value = await obtenerPedido(p.id)
  } catch (e) {
    detalle.value = null
    notifyApiError(e)
  } finally {
    cargandoDetalle.value = false
  }
}

// Pedidos que se van a eliminar (uno desde su tacho, o varios tildados); lista vacía = cuadro cerrado
const aEliminar = ref([])
const eliminando = ref(false)

// Tildes para eliminar varios: valen solo para la página que se ve
const seleccion = ref([])
const eliminables = computed(() => pedidos.value.filter((p) => corteStore.puedeModificar(p)))
const todosMarcados = computed(
  () => eliminables.value.length > 0 && eliminables.value.every((p) => seleccion.value.includes(p.id)),
)
const marcarTodos = () => {
  seleccion.value = todosMarcados.value ? [] : eliminables.value.map((p) => p.id)
}
const eliminarSeleccion = () => {
  aEliminar.value = pedidos.value.filter((p) => seleccion.value.includes(p.id))
}

async function confirmarEliminar() {
  eliminando.value = true
  const total = aEliminar.value.length
  const fallidos = []
  let ultimoError = null
  // de a uno: la API no tiene borrado en lote
  for (const p of aEliminar.value) {
    try {
      await eliminarPedido(p.id)
    } catch (e) {
      fallidos.push(p)
      ultimoError = e
    }
  }
  const borrados = total - fallidos.length
  aEliminar.value = []
  if (!fallidos.length) {
    avisos.exito(total === 1 ? 'Pedido eliminado.' : `Se eliminaron ${total} pedidos.`)
  } else if (total === 1) {
    notifyApiError(ultimoError)
  } else {
    const fechas = fallidos.map((p) => formatDate(p.fecha)).join(', ')
    avisos.advertencia(`Se eliminaron ${borrados}. No se pudieron eliminar: ${fechas}.`)
  }
  // si se vació la página, vuelve a la anterior
  const pagina = paginacion.value.page
  await cargar(pedidos.value.length <= borrados && pagina > 1 ? pagina - 1 : pagina)
  eliminando.value = false
}

function limpiar() {
  Object.assign(filtros, { fechaDesde: '', fechaHasta: '', tipoComida: '', estado: '', tipoMenuId: '' })
  cargar()
}

onMounted(async () => {
  corteStore.cargar()
  cuposDelSector().then((c) => (cupos.value = c)).catch(notifyApiError)
  try {
    tiposMenu.value = await listarTiposMenu()
  } catch (e) {
    notifyApiError(e)
  }
  cargar()
})
</script>

<template>
  <section class="card" style="padding: 20px">
    <form class="filtros" @submit.prevent="cargar()">
      <div class="form-group">
        <label for="f-desde">Fecha desde</label>
        <input id="f-desde" v-model="filtros.fechaDesde" type="date" />
      </div>
      <div class="form-group">
        <label for="f-hasta">Fecha hasta</label>
        <input id="f-hasta" v-model="filtros.fechaHasta" type="date" />
      </div>
      <div class="form-group">
        <label for="f-estado">Estado</label>
        <select id="f-estado" v-model="filtros.estado">
          <option value="">Todos</option>
          <option value="confirmado">Confirmado</option>
          <option value="autorizado">Autorizado</option>
          <option value="rechazado">Rechazado</option>
        </select>
      </div>
      <template v-if="masFiltros">
        <div class="form-group">
          <label for="f-comida">Comida</label>
          <select id="f-comida" v-model="filtros.tipoComida">
            <option value="">Todas</option>
            <option value="desayuno">Desayuno</option>
            <option value="almuerzo">Almuerzo</option>
            <option value="merienda">Merienda</option>
            <option value="cena">Cena</option>
          </select>
        </div>
        <div class="form-group">
          <label for="f-menu">Menú</label>
          <select id="f-menu" v-model="filtros.tipoMenuId">
            <option value="">Todos</option>
            <option v-for="m in tiposMenu" :key="m.id" :value="m.id">{{ m.nombre }}</option>
          </select>
        </div>
      </template>
      <div class="filtros__acciones">
        <button type="submit" class="btn btn-primary">Filtrar</button>
        <button type="button" class="btn btn-secondary" @click="limpiar">Limpiar</button>
        <button
          type="button"
          class="btn btn-secondary btn-mas"
          :aria-expanded="masFiltros"
          :aria-label="masFiltros ? 'Menos filtros' : 'Más filtros'"
          :title="masFiltros ? 'Menos filtros' : 'Más filtros'"
          @click="masFiltros = !masFiltros"
        >
          {{ masFiltros ? '−' : '+' }}
        </button>
      </div>
    </form>
    <div v-if="corteStore.corte" class="avisos">
      <div class="rango rango--neutro">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor"
             stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="10" />
          <path d="M12 6v6l4 2" />
        </svg>
        <span>Horario de corte: <strong>{{ corteStore.corte }} hs</strong> del día anterior. Pasada esa hora, el pedido ya no se puede modificar ni eliminar.</span>
      </div>
    </div>
  </section>

  <div class="cupos">
    <h2 class="cupos-titulo">
      <button
        type="button"
        class="plegable"
        :aria-expanded="verCupos"
        aria-controls="cupos-lista"
        @click="verCupos = !verCupos"
      >
        Cupos actuales
        <span class="plegable__flecha" :class="{ 'plegable__flecha--cerrada': !verCupos }" aria-hidden="true">▾</span>
      </button>
    </h2>
    <ul v-show="verCupos" id="cupos-lista" class="cupos-actuales">
      <li v-for="c in comidas" :key="c">
        <span>{{ c }}</span>
        <strong>{{ cupos[c] || '--' }}</strong>
      </li>
    </ul>
  </div>

  <section class="card">
    <header class="encabezado">
      <h2>Mis pedidos</h2>
      <div class="encabezado__derecha">
        <button
          v-if="seleccion.length"
          type="button"
          class="btn btn-danger"
          :disabled="eliminando"
          @click="eliminarSeleccion"
        >
          Eliminar ({{ seleccion.length }})
        </button>
        <span class="badge badge--neutral">
          {{ paginacion.total }} {{ paginacion.total === 1 ? 'pedido' : 'pedidos' }}
        </span>
        <RouterLink
          :to="{ name: 'pedido-nuevo' }"
          class="btn btn-primary btn-mas"
          aria-label="Nuevo pedido"
          title="Nuevo pedido"
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <path d="M17,23V20H14V18h3V15h2v3h3v2H19v3H17ZM5,19V5V19Zm0,2q-0.83,0-1.41-0.59T3,19V5Q3,4.17 3.59,3.59T5,3H19q0.83,0 1.41,0.59T21,5v8.82q-0.45-0.28-0.95-0.45T19,13.1V5H5V19h7q0,0.52 0.08,1.02T12.33,21H5Zm3.71-4.29Q9,16.43 9,16T8.71,15.29T8,15q-0.42,0-0.71,0.29T7,16t0.29,0.71T8,17t0.71-0.29Zm0-4Q9,12.43 9,12T8.71,11.29T8,11q-0.42,0-0.71,0.29T7,12t0.29,0.71T8,13t0.71-0.29Zm0-4Q9,8.42 9,8Q9,7.57 8.71,7.29T8,7Q7.58,7 7.29,7.29T7,8Q7,8.42 7.29,8.71T8,9T8.71,8.71ZM11,13h6V11H11v2Zm0-4h6V7H11V9Zm0,8h1.35q0.2-0.57 0.5-1.08q0.3-0.5 0.7-0.92H11v2Z" />
          </svg>
        </RouterLink>
      </div>
    </header>

    <EstadoCarga v-if="cargando" texto="Cargando pedidos…" />
    <EstadoVacio v-else-if="pedidos.length === 0">No se encontraron pedidos con esos filtros.</EstadoVacio>
    <template v-else>
      <div class="table-scroll">
        <table class="tabla-pedidos tabla-compacta">
          <thead>
            <tr>
              <th scope="col" class="col-sel">
                <input
                  type="checkbox"
                  :checked="todosMarcados"
                  :disabled="!eliminables.length"
                  aria-label="Marcar todos los pedidos que se pueden eliminar"
                  title="Marcar todos los pedidos que se pueden eliminar"
                  @change="marcarTodos"
                />
              </th>
              <th scope="col" class="col-fecha">Fecha</th>
              <th scope="col" class="col-estado">Estado</th>
              <th v-for="c in comidas" :key="c" scope="col" class="num col-comida">{{ c }}</th>
              <th scope="col" class="col-resumen">Comidas</th>
              <th scope="col" class="col-acciones">Acciones</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in pedidos" :key="p.id">
              <td class="col-sel">
                <input
                  v-model="seleccion"
                  type="checkbox"
                  :value="p.id"
                  :disabled="!corteStore.puedeModificar(p)"
                  :title="corteStore.puedeModificar(p) ? undefined : corteStore.motivoBloqueo(p, 'eliminarse')"
                  :aria-label="`Marcar el pedido del ${formatDate(p.fecha)}`"
                />
              </td>
              <td class="col-fecha">{{ formatDate(p.fecha) }}</td>
              <td class="col-estado">
                <span class="badge" :class="estadoBadge[p.estado]">{{ p.estado }}</span>
              </td>
              <td
                v-for="c in comidas"
                :key="c"
                class="num col-comida"
              >
                <span v-if="cantidad(p.totales_pedidos, c)" class="cantidad">{{ cantidad(p.totales_pedidos, c) }}</span>
                <span v-else class="is-muted">–</span>
              </td>
              <td class="col-resumen">{{ resumenComidas(p.totales_pedidos) }}</td>
              <td class="col-acciones">
                <BotonIcono etiqueta="Ver detalle" @click="verDetalle(p)">
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                       stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" />
                    <circle cx="12" cy="12" r="3" />
                  </svg>
                </BotonIcono>
                <BotonIcono
                  :etiqueta="corteStore.puedeModificar(p) ? 'Modificar' : corteStore.motivoBloqueo(p, 'modificarse')"
                  :deshabilitado="!corteStore.puedeModificar(p)"
                  @click="router.push({ name: 'pedido-editar', params: { id: p.id } })"
                >
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                       stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z" />
                    <path d="m15 5 4 4" />
                  </svg>
                </BotonIcono>
                <BotonIcono
                  :etiqueta="corteStore.puedeModificar(p) ? 'Eliminar' : corteStore.motivoBloqueo(p, 'eliminarse')"
                  peligro
                  :deshabilitado="!corteStore.puedeModificar(p)"
                  @click="aEliminar = [p]"
                >
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                       stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <path d="M3 6h18" />
                    <path d="M8 6V4h8v2" />
                    <path d="M19 6l-1 14H6L5 6" />
                  </svg>
                </BotonIcono>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <PaginacionTabla :pagina="paginacion.page" :total-paginas="paginacion.total_pages" @cambiar="cargar" />
    </template>
  </section>

  <ModalDialogo :abierto="aEliminar.length > 0" :titulo="aEliminar.length > 1 ? 'Eliminar pedidos' : 'Eliminar pedido'" @cerrar="aEliminar = []">
    <p v-if="aEliminar.length === 1">
      ¿Confirma que desea eliminar el pedido del <strong>{{ formatDate(aEliminar[0].fecha) }}</strong>?
      Esta acción no puede deshacerse.
    </p>
    <template v-else>
      <p>
        ¿Confirma que desea eliminar <strong>{{ aEliminar.length }} pedidos</strong>?
        Esta acción no puede deshacerse.
      </p>
      <p class="is-muted">{{ aEliminar.map((p) => formatDate(p.fecha)).join(', ') }}</p>
    </template>
    <div class="filtros__acciones" style="margin-top: 16px">
      <button type="button" class="btn btn-danger" :disabled="eliminando" @click="confirmarEliminar">
        Eliminar
      </button>
      <button type="button" class="btn btn-secondary" :disabled="eliminando" @click="aEliminar = []">Cancelar</button>
    </div>
  </ModalDialogo>

  <ModalDialogo
    :abierto="detalle !== null"
    ancho
    @cerrar="detalle = null"
  >
    <template #titulo>
      <template v-if="detalle">
        {{ tituloDetalle(detalle) }} · Estado del pedido:
        <span class="badge" :class="estadoBadge[detalle.estado]">{{ detalle.estado }}</span>
      </template>
    </template>
    <template v-if="detalle">
      <div v-if="detalle.motivo_rechazo" class="detalle__motivo" role="alert">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor"
             stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="10" />
          <path d="M12 8v4" />
          <path d="M12 16h.01" />
        </svg>
        <div>
          <strong>Motivo del rechazo</strong>
          <p>{{ detalle.motivo_rechazo }}</p>
        </div>
      </div>

      <EstadoCarga v-if="cargandoDetalle" texto="Cargando detalle…" />
      <template v-else>
        <details v-for="(personas, comida) in detalle.comidas" :key="comida" class="detalle__comida">
          <summary class="detalle__cabecera">
            <span class="detalle__flecha" aria-hidden="true"></span>
            <h3 class="num-izq">{{ comida }}</h3>
            <span v-if="!conAutorizacion" class="badge badge--accent">{{ personas.length }} personas</span>
            <span v-if="conAutorizacion" class="badge badge--success">
              {{ cantAutorizadas(personas) }} de {{ personas.length }} autorizadas
            </span>
            <span class="detalle__menus">
              <span v-for="m in menusDe(detalle.totales_pedidos[comida])" :key="m.nombre" class="badge badge--neutral">
                Menú {{ m.nombre }} · {{ m.n }}
              </span>
            </span>
          </summary>
          <div class="detalle__fila detalle__columnas" :class="{ 'detalle__fila--aut': conAutorizacion }">
            <span>Persona</span>
            <span>Menú</span>
            <span>Tipo de pedido</span>
            <span v-if="conAutorizacion">Autorización</span>
          </div>
          <ul class="detalle__lista">
            <li
              v-for="(x, i) in personas"
              :key="x.persona_id"
              class="detalle__fila"
              :class="{ 'detalle__fila--aut': conAutorizacion }"
            >
              <div class="detalle__quien">
                <span class="detalle__orden">{{ i + 1 }}.</span>
                <strong>{{ x.apellido }}, {{ x.nombre }}</strong>
              </div>
              <span class="detalle__menu" data-etiqueta="Menú">{{ nombreMenu(x.tipo_menu_id) }}</span>
              <span data-etiqueta="Tipo de pedido">
                <span class="badge" :class="x.condicion === 'Excepción' ? 'badge--amber' : 'badge--neutral'">
                  {{ x.condicion }}
                </span>
              </span>
              <span v-if="conAutorizacion" data-etiqueta="Autorización">
                <span class="badge" :class="estaAutorizado(x) ? 'badge--success' : 'badge--danger'">
                  {{ estaAutorizado(x) ? 'Autorizado' : 'No autorizado' }}
                </span>
              </span>
            </li>
          </ul>
        </details>
      </template>
    </template>
  </ModalDialogo>
</template>

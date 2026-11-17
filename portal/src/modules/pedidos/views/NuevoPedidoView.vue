<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useBorradorPedidoStore } from '../stores/borradorPedido'
import { idTipoPersonalFijo, idTipoResidente, listarPersonalActivo, listarTiposMenu } from '../services/personal'
import { obtenerPedido, pedidosDelRango } from '../services/pedidos'
import { notifyApiError } from '@/shared/notifyApiError'
import { formatDate } from '@/shared/formatDate'
import { calcularRango, diasDelRango, primeraFechaPedible } from '@/utils/fechas'
import { useCorteStore } from '../stores/corte'
import { cuposDelSector } from '../services/cupos'
import TablaSeleccion from '../components/TablaSeleccion.vue'
import RangoPedido from '../components/RangoPedido.vue'
import CalendarioDias from '../components/CalendarioDias.vue'
import BotonIcono from '@/components/BotonIcono.vue'

const router = useRouter()
const route = useRoute()
const borrador = useBorradorPedidoStore()
const comidas = ['desayuno', 'almuerzo', 'merienda', 'cena']

const personas = ref([])
const residentes = ref([])
const porPagina = ref(10)
const cargando = ref(true)

const alfabetico = (lista) =>
  [...lista].sort((a, b) => `${a.apellido} ${a.nombre}`.localeCompare(`${b.apellido} ${b.nombre}`, 'es'))
const pedidoId = route.params.id ? Number(route.params.id) : null
const editando = pedidoId !== null
if (borrador.editandoId !== pedidoId) borrador.limpiar()
borrador.editandoId = pedidoId
// Horario de corte "HH:MM". Mientras no llega, la fecha mínima es mañana
const corteStore = useCorteStore()
const minimo = computed(() => primeraFechaPedible(corteStore.corte))
// Cupo por comida ({ almuerzo: 5, ... }) y cómo va quedando con lo elegido
const cupos = ref({})
// Menús que aparecen en las listas: son las columnas de la tabla de totales
const menus = computed(() =>
  [...new Set([...personas.value, ...residentes.value].map((p) => p.tipo_menu ?? 'Sin menú'))]
    .sort((x, y) => x.localeCompare(y, 'es')),
)

// Por comida: cupo, lo que va quedando y cuántas personas hay de cada menú
const totales = computed(() =>
  comidas.map((c) => {
    const cupo = cupos.value[c] ?? 0
    const elegidas = borrador.seleccion[c]
    const porMenu = {}
    elegidas.forEach((id) => {
      const menu = borrador.personas[id]?.tipo_menu ?? 'Sin menú'
      porMenu[menu] = (porMenu[menu] ?? 0) + 1
    })
    return {
      comida: c,
      cupo,
      disponibles: Math.max(cupo - elegidas.length, 0),
      uso: cupo ? Math.min(elegidas.length / cupo, 1) : elegidas.length ? 1 : 0,
      regulares: Math.min(elegidas.length, cupo),
      excepciones: Math.max(elegidas.length - cupo, 0),
      porMenu,
    }
  }),
)
const sumar = (valor) => totales.value.reduce((n, t) => n + valor(t), 0)
const fechaVencida = computed(() => !editando && !!borrador.fecha && borrador.fecha < minimo.value)
watch(minimo, (m) => {
  if (!editando && (!borrador.fecha || borrador.fecha < m)) borrador.fecha = m
}, { immediate: true })

const rango = computed(() => calcularRango(borrador.fecha, borrador.periodicidad))

// Días entre los que se puede elegir (solo cargas semanales y mensuales)
const dias = computed(() =>
  rango.value && !editando && borrador.periodicidad !== 'diaria'
    ? diasDelRango(rango.value.desdeIso, rango.value.hastaIso)
    : [],
)
const verDias = ref(true)
const quitarFinesDeSemana = () => {
  borrador.excluidas = dias.value.filter((d) => d.semana === 0 || d.semana === 6).map((d) => d.iso)
}
const sinDias = computed(() => dias.value.length > 0 && borrador.excluidas.length >= dias.value.length)
watch(() => [borrador.fecha, borrador.periodicidad], () => {
  borrador.excluidas = []
})

// Pedidos del período que ya existen ({ fecha, id, estado }): el backend rechaza toda la carga si hay alguno
const pedidosEnRango = ref([])
// Solo bloquean los que siguen en el pedido: destildar ese día resuelve el conflicto
const ocupadas = computed(() => pedidosEnRango.value.filter((o) => !borrador.excluidas.includes(o.fecha)))
const fechasOcupadas = computed(() => new Set(pedidosEnRango.value.map((o) => o.fecha)))
// Se muestran los primeros y, con el enlace, todos
const MAX_OCUPADAS = 6
const verTodasOcupadas = ref(false)
const ocupadasVisibles = computed(() =>
  verTodasOcupadas.value ? ocupadas.value : ocupadas.value.slice(0, MAX_OCUPADAS),
)
const verificando = ref(false)
let consulta = 0

// Lleva a editar el pedido existente (se descarta el que se estaba armando)
function editarExistente(pedido) {
  router.push({ name: 'pedido-editar', params: { id: pedido.id } })
}

watch(
  rango,
  async (r) => {
    const actual = ++consulta
    pedidosEnRango.value = []
    if (!r || editando) return
    verificando.value = true
    try {
      const pedidos = await pedidosDelRango(r.desdeIso, r.hastaIso)
      if (actual === consulta) pedidosEnRango.value = pedidos
    } catch {
      // si falla la verificación, el backend igual valida al confirmar
    } finally {
      if (actual === consulta) verificando.value = false
    }
  },
  { immediate: true },
)

// Descarta el pedido en construcción y vuelve a la lista
function cancelar() {
  borrador.limpiar()
  router.push({ name: 'pedidos' })
}

// Precarga la selección del pedido. Quienes ya no están activos siguen en el pedido:
// se agregan a su tabla, grisados y bloqueados
async function cargarPedido() {
  const [pedido, tiposMenu, tipoResidente] = await Promise.all([
    obtenerPedido(pedidoId),
    listarTiposMenu(),
    idTipoResidente(),
  ])
  const conocidas = new Set([...personas.value, ...residentes.value].map((p) => p.id))
  const seleccion = {}
  comidas.forEach((c) => {
    const lista = pedido.comidas[c] ?? []
    seleccion[c] = lista.map((x) => x.persona_id)
    lista
      .filter((x) => !conocidas.has(x.persona_id))
      .forEach((x) => {
        conocidas.add(x.persona_id)
        const inactiva = {
          id: x.persona_id,
          nombre: x.nombre,
          apellido: x.apellido,
          dni: x.dni,
          tipo_menu: tiposMenu.find((m) => m.id === x.tipo_menu_id)?.nombre,
          activo: false,
        }
        const lugar = x.tipo_personal_id === tipoResidente ? residentes : personas
        lugar.value = alfabetico([...lugar.value, inactiva])
        borrador.registrarPersonas([inactiva])
      })
  })
  borrador.fecha = pedido.fecha
  borrador.periodicidad = 'diaria'
  borrador.seleccion = seleccion
}

onMounted(async () => {
  try {
    corteStore.cargar()
    const [fijos, resi, cuposCfg] = await Promise.all([
      idTipoPersonalFijo().then(listarPersonalActivo),
      idTipoResidente().then(listarPersonalActivo),
      cuposDelSector().catch(() => ({})),
    ])
    cupos.value = cuposCfg
    personas.value = alfabetico(fijos.personas)
    residentes.value = alfabetico(resi.personas)
    porPagina.value = fijos.porPagina
    borrador.registrarPersonas([...personas.value, ...residentes.value])
    if (editando && !borrador.hayPersonas) await cargarPedido()
  } catch (e) {
    notifyApiError(e)
  } finally {
    cargando.value = false
  }
})
</script>

<template>


  <section class="card" style="padding: 20px">
    <div class="encabezado__titulo">
      <h2>{{ editando ? 'Editar pedido' : 'Nuevo pedido' }}</h2>
      <button type="button" class="btn btn-secondary" @click="cancelar">Cancelar</button>
    </div>
    <form class="filtros" @submit.prevent>
      <div class="form-group">
        <label for="n-fecha">Fecha de inicio</label>
        <input id="n-fecha" v-model="borrador.fecha" type="date" :min="minimo" :disabled="editando" required />
      </div>
      <div v-if="!editando" class="form-group">
        <label for="n-period">Periodicidad</label>
        <select id="n-period" v-model="borrador.periodicidad">
          <option value="diaria">Diaria</option>
          <option value="semanal">Semanal</option>
          <option value="mensual">Mensual</option>
        </select>
      </div>
    </form>
    <div class="avisos">
      <div v-if="corteStore.corte" class="rango rango--neutro">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor"
             stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="10" />
          <path d="M12 6v6l4 2" />
        </svg>
        <span>Horario de corte: <strong>{{ corteStore.corte }} hs</strong> del día anterior</span>
      </div>
      <RangoPedido v-if="rango && !editando" :rango="{ ...rango, dias: rango.dias - borrador.excluidas.length }" />
    </div>
    <section v-if="dias.length" class="dias-pedido">
      <h3 class="dias-pedido__titulo">
        <button
          type="button"
          class="plegable"
          :aria-expanded="verDias"
          aria-controls="dias-pedido-cuerpo"
          @click="verDias = !verDias"
        >
          Días del pedido
          <span class="is-muted">· {{ dias.length - borrador.excluidas.length }} de {{ dias.length }} incluidos</span>
          <span class="plegable__flecha" :class="{ 'plegable__flecha--cerrada': !verDias }" aria-hidden="true">▾</span>
        </button>
      </h3>
      <div v-show="verDias" id="dias-pedido-cuerpo" class="dias-pedido__cuerpo">

        <CalendarioDias
          :dias="dias"
          :excluidas="borrador.excluidas"
          :ocupadas="fechasOcupadas"
          editable
          @alternar="borrador.alternarDia"
        />
        <div class="cal__barra">
          <button type="button" class="btn btn-secondary" @click="quitarFinesDeSemana">Quitar sábados y domingos</button>
          <button type="button" class="btn btn-secondary" @click="borrador.excluidas = []">Todos los días</button>
          <span v-if="fechasOcupadas.size" class="is-muted"><span class="cal__punto" aria-hidden="true"></span> Ya tiene pedido</span>
        </div>
      </div>
    </section>
    <p v-if="sinDias" class="nota-advertencia" role="alert">Tenés que dejar al menos un día en el pedido.</p>
    <p v-if="fechaVencida" class="nota-advertencia" role="alert">
      El horario de corte para esa fecha ya pasó. Elegí el {{ formatDate(minimo) }} o una fecha posterior.
    </p>
    <div v-if="ocupadas.length" class="nota-advertencia" role="alert">
      <p>Ya tenés pedidos cargados en este período. Editá el existente o elegí otras fechas. Al editar se descarta el pedido que estás armando.</p>
      <ul class="ocupadas" :class="{ 'ocupadas--todas': verTodasOcupadas }">
        <li v-for="o in ocupadasVisibles" :key="o.id">
          <span>{{ formatDate(o.fecha) }}</span>
          <span class="badge badge--neutral">{{ o.estado }}</span>
          <BotonIcono
            :etiqueta="corteStore.puedeModificar(o) ? 'Editar este pedido' : corteStore.motivoBloqueo(o, 'modificarse')"
            :deshabilitado="!corteStore.puedeModificar(o)"
            @click="editarExistente(o)"
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                 stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z" />
              <path d="m15 5 4 4" />
            </svg>
          </BotonIcono>
        </li>
      </ul>
      <button
        v-if="ocupadas.length > MAX_OCUPADAS"
        type="button"
        class="link-accent enlace-boton"
        :aria-expanded="verTodasOcupadas"
        @click="verTodasOcupadas = !verTodasOcupadas"
      >
        {{ verTodasOcupadas ? 'Ver menos' : `y ${ocupadas.length - MAX_OCUPADAS} más` }}
      </button>
    </div>
  </section>

  <section class="card" style="padding: 20px">
    <h2>Cupos y totales por menú</h2>
    <div class="table-scroll">
      <table class="tabla-compacta tabla-cupos">
        <thead>
          <tr>
            <th scope="col">Comida</th>
            <th scope="col" class="num">Cupo disponible</th>
            <th v-for="m in menus" :key="m" scope="col" class="num">{{ m }}</th>
            <th scope="col" class="num">Regular</th>
            <th scope="col" class="num">Excepción</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="t in totales" :key="t.comida">
            <th scope="row">{{ t.comida }}</th>
            <td class="num">
              <span class="cupo-cifra">{{ t.disponibles }}/{{ t.cupo }}</span>
              <span class="cupo-barra" :class="{ 'cupo-barra--excedido': t.excepciones }" aria-hidden="true">
                <span :style="{ width: `${t.uso * 100}%` }"></span>
              </span>
            </td>
            <td v-for="m in menus" :key="m" class="num">
              <template v-if="t.porMenu[m]">{{ t.porMenu[m] }}</template>
              <span v-else class="is-muted">–</span>
            </td>
            <td class="num">
              <span v-if="t.regulares" class="badge badge--success">{{ t.regulares }}</span>
              <span v-else class="is-muted">–</span>
            </td>
            <td class="num">
              <span v-if="t.excepciones" class="badge badge--amber">{{ t.excepciones }}</span>
              <span v-else class="is-muted">–</span>
            </td>
          </tr>
        </tbody>
        <tfoot>
          <tr>
            <th scope="row">Total</th>
            <td></td>
            <td v-for="m in menus" :key="m" class="num">{{ sumar((t) => t.porMenu[m] ?? 0) }}</td>
            <td class="num">{{ sumar((t) => t.regulares) }}</td>
            <td class="num">{{ sumar((t) => t.excepciones) }}</td>
          </tr>
        </tfoot>
      </table>
    </div>
  </section>
  <p class="referencias">
    Referencias de los tildes:
    <span class="ref ref--regular">Regular</span>
    <span class="ref ref--excepcion">Excepción</span>
  </p>

  <TablaSeleccion
    v-model="borrador.seleccion"
    titulo="Personal del sector"
    :personas="personas"
    :comidas="comidas"
    :cupos="cupos"
    :por-pagina="porPagina"
    :cargando="cargando"
    texto-vacio="No hay personal activo en tu sector."
  />

  <TablaSeleccion
    v-model="borrador.seleccion"
    titulo="Residentes"
    :personas="residentes"
    :comidas="comidas"
    :cupos="cupos"
    :por-pagina="porPagina"
    :cargando="cargando"
    texto-vacio="No hay residentes activos."
  />

  <div class="acciones-pie">
    <button
      type="button"
      class="btn btn-primary"
      :disabled="!borrador.hayPersonas || !borrador.fecha || verificando || ocupadas.length > 0 || fechaVencida || sinDias"
      @click="router.push({ name: 'pedido-resumen' })"
    >
      Revisar pedido
    </button>
  </div>
</template>

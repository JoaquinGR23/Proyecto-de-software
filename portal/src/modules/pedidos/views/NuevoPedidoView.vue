<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useBorradorPedidoStore } from '../stores/borradorPedido'
import { idTipoPersonalFijo, idTipoResidente, listarPersonalActivo, listarTiposMenu } from '../services/personal'
import { obtenerPedido, pedidosDelRango } from '../services/pedidos'
import { notifyApiError } from '@/shared/notifyApiError'
import { formatDate } from '@/shared/formatDate'
import { calcularRango, primeraFechaPedible } from '@/utils/fechas'
import { useCorteStore } from '../stores/corte'
import { cuposDelSector } from '../services/cupos'
import TablaSeleccion from '../components/TablaSeleccion.vue'
import RangoPedido from '../components/RangoPedido.vue'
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
const estadoCupos = computed(() =>
  comidas.map((c) => {
    const cupo = cupos.value[c] ?? 0
    const elegidas = borrador.seleccion[c].length
    return {
      comida: c,
      cupo,
      disponibles: Math.max(cupo - elegidas, 0),
      regulares: Math.min(elegidas, cupo),
      excepciones: Math.max(elegidas - cupo, 0),
    }
  }),
)
const fechaVencida = computed(() => !editando && !!borrador.fecha && borrador.fecha < minimo.value)
watch(minimo, (m) => {
  if (!editando && (!borrador.fecha || borrador.fecha < m)) borrador.fecha = m
}, { immediate: true })

const rango = computed(() => calcularRango(borrador.fecha, borrador.periodicidad))

// Pedidos del período que ya existen ({ fecha, id, estado }): el backend rechaza toda la carga si hay alguno
const ocupadas = ref([])
const ocupadasVisibles = computed(() => ocupadas.value.slice(0, 6))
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
    ocupadas.value = []
    if (!r || editando) return
    verificando.value = true
    try {
      const pedidos = await pedidosDelRango(r.desdeIso, r.hastaIso)
      if (actual === consulta) ocupadas.value = pedidos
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
      <RangoPedido v-if="rango && !editando" :rango="rango" />
    </div>
    <p v-if="fechaVencida" class="nota-advertencia" role="alert">
      El horario de corte para esa fecha ya pasó. Elegí el {{ formatDate(minimo) }} o una fecha posterior.
    </p>
    <div v-if="ocupadas.length" class="nota-advertencia" role="alert">
      <p>Ya tenés pedidos cargados en este período. Editá el existente o elegí otras fechas. Al editar se descarta el pedido que estás armando.</p>
      <ul class="ocupadas">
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
      <p v-if="ocupadas.length > ocupadasVisibles.length">y {{ ocupadas.length - ocupadasVisibles.length }} más.</p>
    </div>
  </section>

 <section class="cupos" aria-label="Cupos del sector">
    <div v-for="c in estadoCupos" :key="c.comida" class="cupo" :class="{ 'cupo--excedido': c.excepciones }">
      <span class="cupo__comida">{{ c.comida }}</span>
      <strong class="cupo__cifra">{{ c.disponibles }}/{{ c.cupo }}</strong>
      <span class="cupo__detalle">
        {{ c.regulares }} Regular<template v-if="c.excepciones"> · {{ c.excepciones }} Excepción</template>
      </span>
    </div>
  </section>

  <TablaSeleccion
    v-model="borrador.seleccion"
    titulo="Personal del sector"
    :personas="personas"
    :comidas="comidas"
    :por-pagina="porPagina"
    :cargando="cargando"
    texto-vacio="No hay personal activo en tu sector."
  />

  <TablaSeleccion
    v-model="borrador.seleccion"
    titulo="Residentes"
    :personas="residentes"
    :comidas="comidas"
    :por-pagina="porPagina"
    :cargando="cargando"
    texto-vacio="No hay residentes activos."
  />

  <div class="acciones-pie">
    <button
      type="button"
      class="btn btn-primary"
      :disabled="!borrador.hayPersonas || !borrador.fecha || verificando || ocupadas.length > 0 || fechaVencida"
      @click="router.push({ name: 'pedido-resumen' })"
    >
      Revisar pedido
    </button>
  </div>
</template>

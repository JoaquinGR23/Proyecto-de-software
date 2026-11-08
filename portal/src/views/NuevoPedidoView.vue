<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAvisosStore } from '../stores/avisos'
import { useBorradorPedidoStore } from '../stores/borradorPedido'
import { idTipoPersonalFijo, idTipoResidente, listarPersonalActivo, listarTiposMenu } from '../services/personal'
import { fechasConPedido, obtenerPedido } from '../services/pedidos'
import { aIso, calcularRango, formatearFecha } from '../utils/fechas'
import TablaSeleccion from '../components/TablaSeleccion.vue'
import RangoPedido from '../components/RangoPedido.vue'

const router = useRouter()
const route = useRoute()
const avisos = useAvisosStore()
const borrador = useBorradorPedidoStore()
const comidas = ['desayuno', 'almuerzo', 'merienda', 'cena']

const personas = ref([])
const residentes = ref([])
const porPagina = ref(10)
const cargando = ref(true)

const resumenSeleccion = computed(() =>
  comidas
    .filter((c) => borrador.seleccion[c].length)
    .map((c) => `${c} ${borrador.seleccion[c].length}`),
)

const alfabetico = (lista) =>
  [...lista].sort((a, b) => `${a.apellido} ${a.nombre}`.localeCompare(`${b.apellido} ${b.nombre}`, 'es'))

// Con :id en la ruta se edita un pedido existente (un solo día, fecha fija)
const pedidoId = route.params.id ? Number(route.params.id) : null
const editando = pedidoId !== null
if (borrador.editandoId !== pedidoId) borrador.limpiar()
borrador.editandoId = pedidoId

const manana = new Date()
manana.setDate(manana.getDate() + 1)
const minimo = aIso(manana)
if (!editando && (!borrador.fecha || borrador.fecha < minimo)) borrador.fecha = minimo

const rango = computed(() => calcularRango(borrador.fecha, borrador.periodicidad))

// Fechas del período que ya tienen pedido: el backend rechaza toda la carga si hay alguna
const ocupadas = ref([])
const verificando = ref(false)
let consulta = 0

const ocupadasTexto = computed(() => {
  const fechas = ocupadas.value.map(formatearFecha)
  return fechas.length > 6 ? `${fechas.slice(0, 6).join(', ')} y ${fechas.length - 6} más` : fechas.join(', ')
})

watch(
  rango,
  async (r) => {
    const actual = ++consulta
    ocupadas.value = []
    if (!r || editando) return
    verificando.value = true
    try {
      const fechas = await fechasConPedido(r.desdeIso, r.hastaIso)
      if (actual === consulta) ocupadas.value = fechas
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
    const [fijos, resi] = await Promise.all([
      idTipoPersonalFijo().then(listarPersonalActivo),
      idTipoResidente().then(listarPersonalActivo),
    ])
    personas.value = alfabetico(fijos.personas)
    residentes.value = alfabetico(resi.personas)
    porPagina.value = fijos.porPagina
    borrador.registrarPersonas([...personas.value, ...residentes.value])
    if (editando && !borrador.hayPersonas) await cargarPedido()
  } catch (e) {
    avisos.error(e.message)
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
    <RangoPedido v-if="rango && !editando" :rango="rango" />
    <p v-if="ocupadas.length" class="nota-advertencia" role="alert">
      Ya tenés pedidos cargados en este período: <strong>{{ ocupadasTexto }}</strong>.
    </p>
    <p v-if="resumenSeleccion.length" class="resumen-seleccion">
      Seleccionado:
      <span class="badge badge--accent">{{ resumenSeleccion.join(' · ') }}</span>
    </p>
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
      :disabled="!borrador.hayPersonas || !borrador.fecha || verificando || ocupadas.length > 0"
      @click="router.push({ name: 'pedido-resumen' })"
    >
      Revisar pedido
    </button>
  </div>
</template>

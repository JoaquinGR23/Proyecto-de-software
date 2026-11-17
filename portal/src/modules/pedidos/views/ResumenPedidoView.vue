<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useBorradorPedidoStore } from '../stores/borradorPedido'
import { useAvisosStore } from '@/stores/avisos'
import { notifyApiError } from '@/shared/notifyApiError'
import { cuposDelSector } from '../services/cupos'
import { crearPedido, editarPedido, obtenerPedido } from '../services/pedidos'
import { calcularRango, formatearFecha } from '@/utils/fechas'
import RangoPedido from '../components/RangoPedido.vue'
import EstadoCarga from '@/components/EstadoCarga.vue'

const router = useRouter()
const borrador = useBorradorPedidoStore()
const avisos = useAvisosStore()

const comidas = ['desayuno', 'almuerzo', 'merienda', 'cena']
const cupos = ref({})
const cargando = ref(true)
const enviando = ref(false)

const rango = computed(() => calcularRango(borrador.fecha, borrador.periodicidad))

// Por comida: la lista en el orden en que se manda, con su condición según el cupo
const resumen = computed(() =>
  comidas
    .filter((c) => borrador.seleccion[c].length)
    .map((c) => {
      const cupo = cupos.value[c] ?? 0
      const personas = borrador.seleccion[c].map((id, i) => ({
        ...borrador.personas[id],
        id,
        condicion: i < cupo ? 'Regular' : 'Excepción',
      }))
      return {
        comida: c,
        cupo,
        personas,
        excepciones: personas.filter((p) => p.condicion === 'Excepción').length,
      }
    }),
)

const comidasExcepcion = computed(() => resumen.value.reduce((n, r) => n + r.excepciones, 0))
const personasExcepcion = computed(() => {
  const ids = new Set()
  resumen.value.forEach((r) => r.personas.forEach((p) => p.condicion === 'Excepción' && ids.add(p.id)))
  return ids.size
})

// Vuelve al armado, sea de un pedido nuevo o del que se está editando
function volver() {
  const destino = borrador.editandoId
    ? { name: 'pedido-editar', params: { id: borrador.editandoId } }
    : { name: 'pedido-nuevo' }
  router.push(destino)
}

// Avisa cuántas comidas quedaron como Excepción según lo que asignó la API
async function avisarCondicion(mensaje, pedidoId) {
  try {
    const pedido = await obtenerPedido(pedidoId)
    const detalles = Object.values(pedido.comidas).flat()
    const excepciones = detalles.filter((d) => d.condicion === 'Excepción').length
    if (excepciones) {
      const quedaron = excepciones === 1 ? 'comida quedó' : 'comidas quedaron'
      return avisos.advertencia(`${mensaje} ${excepciones} ${quedaron} como Excepción.`)
    }
    avisos.exito(`${mensaje} Todo quedó como Regular.`)
  } catch {
    avisos.exito(mensaje)
  }
}

async function confirmar() {
  enviando.value = true
  try {
    const comidasPedido = Object.fromEntries(
      resumen.value.map((r) => [r.comida, borrador.seleccion[r.comida]]),
    )
    const editando = Boolean(borrador.editandoId)
    // Para varios días, todos los pedidos llevan las mismas personas: alcanza con mirar el primero
    const guardado = editando
      ? await editarPedido(borrador.editandoId, { comidas: comidasPedido })
      : await crearPedido({
          fecha: borrador.fecha,
          periodicidad: borrador.periodicidad,
          comidas: comidasPedido,
        })
    await avisarCondicion(editando ? 'Pedido modificado.' : 'Pedido creado.', guardado.creados?.[0]?.id ?? guardado.id)
    borrador.limpiar()
    router.push({ name: 'pedidos' })
  } catch (e) {
    notifyApiError(e)
  } finally {
    enviando.value = false
  }
}

onMounted(async () => {
  if (!borrador.hayPersonas) return volver()
  try {
    cupos.value = await cuposDelSector()
  } catch (e) {
    notifyApiError(e)
  } finally {
    cargando.value = false
  }
})
</script>

<template>
  <section class="card" style="padding: 20px">
    <h2>Resumen del pedido</h2>
    <p v-if="borrador.editandoId">Pedido del <strong>{{ formatearFecha(borrador.fecha) }}</strong></p>
    <RangoPedido v-else-if="rango" :rango="rango" />
    <p v-if="comidasExcepcion" class="nota-advertencia" role="alert">
      {{ personasExcepcion }} {{ personasExcepcion === 1 ? 'persona quedará' : 'personas quedarán' }}
      como Excepción en {{ comidasExcepcion }} {{ comidasExcepcion === 1 ? 'comida' : 'comidas' }}
      por superar el cupo del sector.
    </p>
    <p class="is-muted">
      Los cupos pueden cambiar hasta que confirmes: la condición definitiva se asigna al guardar.
    </p>
  </section>

  <EstadoCarga v-if="cargando" texto="Consultando cupos…" />
  <template v-else>
    <details v-for="r in resumen" :key="r.comida" class="card detalle__comida" open>
      <summary class="detalle__cabecera">
        <span class="detalle__flecha" aria-hidden="true"></span>
        <h3 class="num-izq">{{ r.comida }}</h3>
        <span class="badge badge--accent">{{ r.personas.length }} personas</span>
        <span class="badge badge--neutral">{{ r.cupo ? `Cupo ${r.cupo}` : 'Sin cupo' }}</span>
        <span v-if="r.excepciones" class="badge badge--amber">{{ r.excepciones }} Excepción</span>
      </summary>
      <div class="detalle__fila detalle__columnas">
        <span>Persona</span>
        <span>Menú</span>
        <span>Tipo de pedido</span>
      </div>
      <ul class="detalle__lista">
        <li v-for="(p, i) in r.personas" :key="p.id" class="detalle__fila">
          <div class="detalle__quien">
            <span class="detalle__orden">{{ i + 1 }}.</span>
            <strong>{{ p.apellido }}, {{ p.nombre }}</strong>
          </div>
          <span class="detalle__menu" data-etiqueta="Menú">{{ p.tipo_menu ?? '—' }}</span>
          <span data-etiqueta="Tipo de pedido">
            <span class="badge" :class="p.condicion === 'Excepción' ? 'badge--amber' : 'badge--neutral'">
              {{ p.condicion }}
            </span>
          </span>
        </li>
      </ul>
    </details>

    <div class="acciones-pie">
      <button type="button" class="btn btn-secondary" @click="volver">
        Volver
      </button>
      <button type="button" class="btn btn-primary" :disabled="enviando" @click="confirmar">
        Confirmar pedido
      </button>
    </div>
  </template>
</template>

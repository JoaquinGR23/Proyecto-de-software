<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useBorradorPedidoStore } from '../stores/borradorPedido'
import { useAvisosStore } from '@/stores/avisos'
import { notifyApiError } from '@/shared/notifyApiError'
import { cuposDelSector } from '../services/cupos'
import { crearPedido, editarPedido, validarPedido } from '../services/pedidos'
import { calcularRango, diasDelRango, formatearFecha } from '@/utils/fechas'
import RangoPedido from '../components/RangoPedido.vue'
import CalendarioDias from '../components/CalendarioDias.vue'
import EstadoCarga from '@/components/EstadoCarga.vue'

const router = useRouter()
const borrador = useBorradorPedidoStore()
const avisos = useAvisosStore()

const comidas = ['desayuno', 'almuerzo', 'merienda', 'cena']
const cupos = ref({})
const conflictos = ref([])
const cargando = ref(true)
const enviando = ref(false)

const rango = computed(() => calcularRango(borrador.fecha, borrador.periodicidad))

// Días del rango en las cargas semanales y mensuales; los excluidos no se crean
const diasRango = computed(() =>
  rango.value && !borrador.editandoId && borrador.periodicidad !== 'diaria'
    ? diasDelRango(rango.value.desdeIso, rango.value.hastaIso)
    : [],
)
const cantPedidos = computed(() => diasRango.value.length - borrador.excluidas.length)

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

// Ids de las personas elegidas por comida, como los recibe la API
const comidasPedido = () =>
  Object.fromEntries(resumen.value.map((r) => [r.comida, borrador.seleccion[r.comida]]))

async function confirmar() {
  enviando.value = true
  try {
    const editando = Boolean(borrador.editandoId)
    // Para varios días, todos los pedidos llevan las mismas personas: alcanza con mirar el primero
    const guardado = editando
      ? await editarPedido(borrador.editandoId, { comidas: comidasPedido() })
      : await crearPedido({
          fecha: borrador.fecha,
          periodicidad: borrador.periodicidad,
          ...(borrador.excluidas.length && { excluded_dates: borrador.excluidas }),
          comidas: comidasPedido(),
        })
    avisos.exito(editando ? 'Pedido modificado.' : 'Pedido creado.')
    borrador.limpiar()
    router.push({
      name: 'pedido-detalle',
      params: { id: guardado.creados?.[0]?.id ?? guardado.id },
      query: { guardado: '1' },
    })
  } catch (e) {
    // 409 (alguna fecha ya tiene pedido, o un residente ya tiene esa comida): se vuelve al armado,
    // que vuelve a consultar los pedidos del período y ofrece editar el existente
    notifyApiError(e, { onConflict: volver })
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
  }
  try {
    // Si falla se sigue igual: al confirmar la API vuelve a controlar lo mismo (409)
    conflictos.value = (
      await validarPedido({
        fecha: borrador.fecha,
        periodicidad: borrador.editandoId ? 'diaria' : borrador.periodicidad,
        ...(borrador.excluidas.length && { excluded_dates: borrador.excluidas }),
        comidas: comidasPedido(),
      })
    ).conflictos
  } catch {
    conflictos.value = []
  } finally {
    cargando.value = false
  }
})
</script>

<template>
  <section class="card" style="padding: 20px">
    <h2>Resumen del pedido</h2>
    <p v-if="borrador.editandoId">Pedido del <strong>{{ formatearFecha(borrador.fecha) }}</strong></p>
    <RangoPedido v-else-if="rango" :rango="{ ...rango, dias: rango.dias - borrador.excluidas.length }" />
    <template v-if="diasRango.length">
      <p>
        Se {{ cantPedidos === 1 ? 'va a crear' : 'van a crear' }}
        <strong>{{ cantPedidos }} {{ cantPedidos === 1 ? 'pedido' : 'pedidos' }}</strong>.
        Para los siguientes días:
      </p>
      <CalendarioDias :dias="diasRango" :excluidas="borrador.excluidas" />
    </template>
    <p v-if="comidasExcepcion" class="nota-advertencia" role="alert">
      {{ personasExcepcion }} {{ personasExcepcion === 1 ? 'persona quedará' : 'personas quedarán' }}
      como Excepción en {{ comidasExcepcion }} {{ comidasExcepcion === 1 ? 'comida' : 'comidas' }}
      por superar el cupo del sector.
    </p>
    <div v-if="conflictos.length" class="nota-advertencia" role="alert">
      <p>No se puede confirmar: hay residentes que ya tienen esa comida pedida por otro sector.</p>
      <ul>
        <li v-for="c in conflictos" :key="`${c.persona}-${c.tipo_comida}-${c.sector}`">
          <strong>{{ c.persona }}</strong>: {{ c.tipo_comida }} el
          {{ c.fechas.map(formatearFecha).join(', ') }} (sector {{ c.sector }})
        </li>
      </ul>
      <p>Volvé al armado y sacalos de la comida (o de los días indicados) para poder confirmar.</p>
    </div>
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
      <button type="button" class="btn btn-primary" :disabled="enviando || conflictos.length > 0" @click="confirmar">
        Confirmar pedido
      </button>
    </div>
  </template>
</template>

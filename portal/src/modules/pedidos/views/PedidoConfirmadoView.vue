<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { obtenerPedido } from '../services/pedidos'
import { listarTiposMenu } from '../services/personal'
import { notifyApiError } from '@/shared/notifyApiError'
import { formatearFecha } from '@/utils/fechas'
import { useCorteStore } from '../stores/corte'
import EstadoCarga from '@/components/EstadoCarga.vue'

const route = useRoute()
const router = useRouter()
const corteStore = useCorteStore()

const pedido = ref(null)
const tiposMenu = ref([])
const cargando = ref(true)

const nombreMenu = (id) => tiposMenu.value.find((m) => m.id === id)?.nombre ?? id

// Lo que asignó la API: la condición de cada persona en cada comida
const detalles = computed(() => Object.values(pedido.value?.comidas ?? {}).flat())
const regulares = computed(() => detalles.value.filter((d) => d.condicion !== 'Excepción').length)
const excepciones = computed(() => detalles.value.length - regulares.value)

onMounted(async () => {
  corteStore.cargar()
  try {
    ;[pedido.value, tiposMenu.value] = await Promise.all([
      obtenerPedido(route.params.id),
      listarTiposMenu(),
    ])
  } catch (e) {
    notifyApiError(e)
    router.replace({ name: 'pedidos' })
  } finally {
    cargando.value = false
  }
})
</script>

<template>
  <EstadoCarga v-if="cargando" texto="Cargando el pedido…" />
  <template v-else-if="pedido">
    <section class="card" style="padding: 20px">
      <div class="rango rango--exito">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor"
             stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="10" />
          <path d="m8 12 3 3 5-6" />
        </svg>
        <span>
          <strong>Pedido confirmado</strong> para el {{ formatearFecha(pedido.fecha) }}.
        </span>
      </div>
      <p class="confirmado__totales">
        <span class="badge badge--neutral">{{ regulares }} Regular</span>
        <span class="badge" :class="excepciones ? 'badge--amber' : 'badge--neutral'">
          {{ excepciones }} Excepción
        </span>
      </p>
      <div class="confirmado__acciones">
        <RouterLink :to="{ name: 'pedidos' }" class="btn btn-primary">Ver mis pedidos</RouterLink>
        <RouterLink
          v-if="corteStore.puedeModificar(pedido)"
          :to="{ name: 'pedido-editar', params: { id: pedido.id } }"
          class="btn btn-secondary"
        >
          Editar pedido
        </RouterLink>
        <RouterLink :to="{ name: 'pedido-nuevo' }" class="btn btn-secondary">Cargar otro pedido</RouterLink>
      </div>
    </section>

    <section v-for="(personas, comida) in pedido.comidas" :key="comida" class="card">
      <header class="encabezado">
        <h2 class="confirmado__comida">{{ comida }}</h2>
        <span class="badge badge--neutral">
          {{ personas.length }} {{ personas.length === 1 ? 'persona' : 'personas' }}
        </span>
      </header>
      <div class="table-scroll">
        <table class="tabla-compacta">
          <caption class="sr-only">Personas del pedido en {{ comida }}</caption>
          <thead>
            <tr>
              <th scope="col">Nombre y apellido</th>
              <th scope="col">Menú</th>
              <th scope="col">Condición</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(x, i) in personas" :key="x.persona_id">
              <td>{{ i + 1 }}. {{ x.apellido }}, {{ x.nombre }}</td>
              <td class="is-muted">{{ nombreMenu(x.tipo_menu_id) }}</td>
              <td>
                <span class="badge" :class="x.condicion === 'Excepción' ? 'badge--amber' : 'badge--neutral'">
                  {{ x.condicion }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </template>
</template>

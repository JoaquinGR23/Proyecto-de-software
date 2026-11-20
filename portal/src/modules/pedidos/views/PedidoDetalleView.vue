<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { obtenerPedido } from '../services/pedidos'
import { listarTiposMenu } from '../services/personal'
import { useAuthStore } from '@/stores/auth'
import { notifyApiError } from '@/shared/notifyApiError'
import { formatearFecha } from '@/utils/fechas'
import { useCorteStore } from '../stores/corte'
import EstadoCarga from '@/components/EstadoCarga.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const corteStore = useCorteStore()

const pedido = ref(null)
const tiposMenu = ref([])
const cargando = ref(true)

// Se llega con ?guardado justo después de crear o modificar el pedido
const recienGuardado = computed(() => route.query.guardado !== undefined)

const estadoBadge = { confirmado: 'badge--accent', autorizado: 'badge--success', rechazado: 'badge--danger' }
const nombreMenu = (id) => tiposMenu.value.find((m) => m.id === id)?.nombre ?? id

// {"1": 3, "2": 1} -> [{ nombre: 'Estándar', n: 3 }, { nombre: 'Celíaco', n: 1 }]
const menusDe = (porMenu = {}) =>
  Object.entries(porMenu).map(([id, n]) => ({ nombre: nombreMenu(Number(id)), n }))

// Ya revisado por Alimentación (autorizado o rechazado): lo autorizado se muestra aparte, solo lectura
const conAutorizacion = computed(() => pedido.value?.estado !== 'confirmado')
const estaAutorizado = (x) => pedido.value?.estado === 'autorizado' && x.autorizado
const cantAutorizadas = (personas) => personas.filter(estaAutorizado).length

const cantidad = (porMenu = {}) => Object.values(porMenu).reduce((a, b) => a + b, 0)

// Pedido vs. autorizado por comida, para compararlos (cada uno sale de su propio total en la API)
const comparacion = computed(() =>
  Object.keys(pedido.value?.comidas ?? {}).map((comida) => {
    const pedidos = pedido.value.totales_pedidos[comida]
    const autorizado = pedido.value.totales_autorizados?.[comida] ?? {}
    // rechazados = lo pedido que no quedó autorizado, por tipo de menú
    const rechazado = Object.fromEntries(
      Object.entries(pedidos)
        .map(([id, n]) => [id, n - (autorizado[id] ?? 0)])
        .filter(([, n]) => n > 0),
    )
    return { comida, pedido: pedidos, autorizado, rechazado }
  }),
)
const totalPedido = computed(() => comparacion.value.reduce((n, r) => n + cantidad(r.pedido), 0))
const totalAutorizado = computed(() => comparacion.value.reduce((n, r) => n + cantidad(r.autorizado), 0))
const totalRechazado = computed(() => totalPedido.value - totalAutorizado.value)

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
      <div v-if="recienGuardado" class="rango rango--exito" role="status">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor"
             stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="10" />
          <path d="m8 12 3 3 5-6" />
        </svg>
        <span><strong>Pedido confirmado</strong> para el {{ formatearFecha(pedido.fecha) }}.</span>
      </div>

      <div class="encabezado__titulo">
        <h2>Pedido del {{ formatearFecha(pedido.fecha) }}</h2>
        <span class="badge" :class="estadoBadge[pedido.estado]">{{ pedido.estado }}</span>
      </div>
      <p v-if="auth.user?.sector?.nombre" class="is-muted">{{ auth.user.sector.nombre }}</p>

      <div v-if="pedido.motivo_rechazo" class="detalle__motivo" role="alert">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor"
             stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="10" />
          <path d="M12 8v4" />
          <path d="M12 16h.01" />
        </svg>
        <div>
          <strong>Motivo del rechazo</strong>
          <p>{{ pedido.motivo_rechazo }}</p>
        </div>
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
        <RouterLink v-if="recienGuardado" :to="{ name: 'pedido-nuevo' }" class="btn btn-secondary">
          Cargar otro pedido
        </RouterLink>
      </div>
    </section>

    <section v-if="conAutorizacion" class="card" style="padding: 20px">
      <h2>Pedido vs. autorizado</h2>
      <div class="table-scroll detalle__resumen">
        <table class="tabla-compacta tabla-cupos">
          <caption class="sr-only">Cantidades pedidas y autorizadas por comida y tipo de menú</caption>
          <thead>
            <tr>
              <th scope="col">Comida</th>
              <th scope="col">Pedido</th>
              <th scope="col">Autorizado</th>
              <th scope="col">Rechazado</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="r in comparacion" :key="r.comida">
              <th scope="row">{{ r.comida }}</th>
              <td>
                <strong>{{ cantidad(r.pedido) }}</strong>
                <span v-for="m in menusDe(r.pedido)" :key="m.nombre" class="badge badge--neutral">
                  {{ m.nombre }} · {{ m.n }}
                </span>
              </td>
              <td>
                <strong>{{ cantidad(r.autorizado) }}</strong>
                <span v-for="m in menusDe(r.autorizado)" :key="m.nombre" class="badge badge--success">
                  {{ m.nombre }} · {{ m.n }}
                </span>
              </td>
              <td>
                <strong>{{ cantidad(r.rechazado) }}</strong>
                <span v-for="m in menusDe(r.rechazado)" :key="m.nombre" class="badge badge--danger">
                  {{ m.nombre }} · {{ m.n }}
                </span>
              </td>
            </tr>
          </tbody>
          <tfoot>
            <tr>
              <th scope="row">Total</th>
              <td><strong>{{ totalPedido }}</strong></td>
              <td><strong>{{ totalAutorizado }}</strong></td>
              <td><strong>{{ totalRechazado }}</strong></td>
            </tr>
          </tfoot>
        </table>
      </div>
    </section>

    <section class="card" style="padding: 20px">
      <h2>Detalle por comida</h2>
      <details v-for="(personas, comida) in pedido.comidas" :key="comida" class="detalle__comida" open>
        <summary class="detalle__cabecera">
          <span class="detalle__flecha" aria-hidden="true"></span>
          <h3 class="num-izq">{{ comida }}</h3>
          <span v-if="!conAutorizacion" class="badge badge--accent">{{ personas.length }} personas</span>
          <span v-if="conAutorizacion" class="badge badge--success">
            {{ cantAutorizadas(personas) }} de {{ personas.length }} autorizadas
          </span>
          <span class="detalle__menus">
            <span v-for="m in menusDe(pedido.totales_pedidos[comida])" :key="m.nombre" class="badge badge--neutral">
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
    </section>
  </template>
</template>

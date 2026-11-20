<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter, RouterLink } from 'vue-router'
import { eliminarCupo, listarCupos, listarSectores } from '../services/cuposService'
import { useAvisosStore } from '@/stores/avisos'
import { notifyApiError } from '@/shared/notifyApiError'
import EstadoCarga from '@/components/EstadoCarga.vue'
import EstadoVacio from '@/components/EstadoVacio.vue'
import PaginacionTabla from '@/components/PaginacionTabla.vue'
import BotonIcono from '@/components/BotonIcono.vue'
import ModalDialogo from '@/components/ModalDialogo.vue'

const route = useRoute()
const router = useRouter()
const avisos = useAvisosStore()

const comidas = [
  { value: 'desayuno', label: 'Desayuno' },
  { value: 'almuerzo', label: 'Almuerzo' },
  { value: 'merienda', label: 'Merienda' },
  { value: 'cena', label: 'Cena' },
]

const filtros = reactive({
  sectorId: route.query.sector_id ? String(route.query.sector_id) : '',
  tipoComida: route.query.tipo_comida ? String(route.query.tipo_comida) : '',
  order: route.query.order === 'desc' ? 'desc' : 'asc',
})

const cupos = ref([])
const sectores = ref([])
const paginacion = ref({ page: 1, total_pages: 1, total: 0 })
const cargando = ref(false)

const aEliminar = ref(null)
const eliminando = ref(false)

function sincronizarUrl(pagina) {
  const query = {}
  if (filtros.sectorId) query.sector_id = filtros.sectorId
  if (filtros.tipoComida) query.tipo_comida = filtros.tipoComida
  if (filtros.order !== 'asc') query.order = filtros.order
  if (pagina > 1) query.page = String(pagina)
  router.replace({ query })
}

async function cargar(pagina = 1) {
  cargando.value = true
  sincronizarUrl(pagina)
  try {
    const r = await listarCupos({
      page: pagina,
      sectorId: filtros.sectorId,
      tipoComida: filtros.tipoComida,
      sort: 'sector',
      order: filtros.order,
    })
    cupos.value = r.data
    paginacion.value = r.pagination
  } catch (e) {
    notifyApiError(e)
  } finally {
    cargando.value = false
  }
}

function alternarOrdenSector() {
  filtros.order = filtros.order === 'asc' ? 'desc' : 'asc'
  cargar(1)
}

function limpiar() {
  filtros.sectorId = ''
  filtros.tipoComida = ''
  filtros.order = 'asc'
  cargar(1)
}

async function confirmarEliminar() {
  if (!aEliminar.value) return
  eliminando.value = true
  try {
    await eliminarCupo(aEliminar.value.id)
    avisos.exito('Cupo eliminado correctamente.')
    aEliminar.value = null
    const pagina = paginacion.value.page
    cargar(cupos.value.length === 1 && pagina > 1 ? pagina - 1 : pagina)
  } catch (e) {
    notifyApiError(e)
    if (e?.status === 404) {
      aEliminar.value = null
      cargar(paginacion.value.page)
    }
  } finally {
    eliminando.value = false
  }
}

onMounted(async () => {
  try {
    const rSectores = await listarSectores({ estado: 'todos' })
    sectores.value = rSectores.data
  } catch (e) {
    notifyApiError(e)
  }
  const paginaInicial = Number(route.query.page) || 1
  cargar(paginaInicial)
})
</script>

<template>
  <section class="card" style="padding: 20px">
    <form class="filtros" @submit.prevent="cargar(1)">
      <div class="form-group">
        <label for="f-sector">Sector</label>
        <select id="f-sector" v-model="filtros.sectorId">
          <option value="">Todos los sectores</option>
          <option v-for="s in sectores" :key="s.id" :value="String(s.id)">
            {{ s.nombre }} {{ s.estado === 'inactivo' ? '(Inactivo)' : '' }}
          </option>
        </select>
      </div>

      <div class="form-group">
        <label for="f-comida">Tipo de comida</label>
        <select id="f-comida" v-model="filtros.tipoComida">
          <option value="">Todas</option>
          <option v-for="c in comidas" :key="c.value" :value="c.value">
            {{ c.label }}
          </option>
        </select>
      </div>

      <div class="filtros__acciones">
        <button type="submit" class="btn btn-primary">Filtrar</button>
        <button type="button" class="btn btn-secondary" @click="limpiar">Limpiar</button>
      </div>
    </form>
  </section>

  <section class="card">
    <header class="encabezado">
      <h2>Cupos por sector</h2>
      <div class="encabezado__derecha">
        <span class="badge badge--neutral">
          {{ paginacion.total }} {{ paginacion.total === 1 ? 'cupo' : 'cupos' }}
        </span>
        <RouterLink :to="{ name: 'cupo-nuevo' }" class="btn btn-primary">
          + Nuevo cupo
        </RouterLink>
      </div>
    </header>

    <EstadoCarga v-if="cargando" texto="Cargando cupos…" />
    <EstadoVacio v-else-if="cupos.length === 0">
      No se encontraron cupos con esos filtros.
    </EstadoVacio>
    <template v-else>
      <div class="table-scroll">
        <table class="tabla-compacta">
          <thead>
            <tr>
              <th scope="col">
                <button
                  type="button"
                  style="background: none; border: 0; font: inherit; font-weight: 600; color: inherit; cursor: pointer; padding: 0; text-transform: uppercase;"
                  @click="alternarOrdenSector"
                >
                  Sector {{ filtros.order === 'asc' ? '↑' : '↓' }}
                </button>
              </th>
              <th scope="col">Tipo de comida</th>
              <th scope="col" class="num">Cantidad</th>
              <th scope="col" style="text-align: center; width: 140px;">Acciones</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="c in cupos" :key="c.id">
              <td><strong>{{ c.sector_nombre }}</strong></td>
              <td class="num-izq">{{ c.tipo_comida }}</td>
              <td class="num">
                <span class="cantidad">{{ c.cantidad }}</span>
              </td>
              <td style="text-align: center;">
                <BotonIcono
                  etiqueta="Modificar"
                  @click="router.push({ name: 'cupo-editar', params: { id: c.id } })"
                >
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                       stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <path d="M17 3a2.85 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5Z" />
                    <path d="m15 5 4 4" />
                  </svg>
                </BotonIcono>
                <BotonIcono
                  etiqueta="Eliminar"
                  peligro
                  @click="aEliminar = c"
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
      <PaginacionTabla
        :pagina="paginacion.page"
        :total-paginas="paginacion.total_pages"
        @cambiar="cargar"
      />
    </template>
  </section>

  <ModalDialogo :abierto="aEliminar !== null" titulo="Eliminar cupo" @cerrar="aEliminar = null">
    <template v-if="aEliminar">
      <p>
        ¿Seguro que querés eliminar el cupo de <strong>{{ aEliminar.sector_nombre }}</strong>
        para <strong style="text-transform: capitalize;">{{ aEliminar.tipo_comida }}</strong>?
      </p>
      <p v-if="aEliminar.tiene_pedidos" class="nota-advertencia" role="status">
        Este sector ya tiene pedidos cargados para esta comida. Los pedidos existentes no se modifican, pero los próximos se registrarán como Excepción.
      </p>
      <div class="filtros__acciones" style="margin-top: 16px; justify-content: flex-end;">
        <button type="button" class="btn btn-secondary" :disabled="eliminando" @click="aEliminar = null">
          Cancelar
        </button>
        <button type="button" class="btn btn-danger" :disabled="eliminando" @click="confirmarEliminar">
          {{ eliminando ? 'Eliminando…' : 'Eliminar' }}
        </button>
      </div>
    </template>
  </ModalDialogo>

</template>

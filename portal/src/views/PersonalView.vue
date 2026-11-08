<script setup>
import { onMounted, reactive, ref } from 'vue'
import {
  crearPersonal,
  editarPersonal,
  eliminarPersonal,
  listarPersonal,
  listarTiposMenu,
  listarTiposPersonal,
} from '../services/personal'
import { useAvisosStore } from '../stores/avisos'
import EstadoCarga from '../components/EstadoCarga.vue'
import EstadoVacio from '../components/EstadoVacio.vue'
import PaginacionTabla from '../components/PaginacionTabla.vue'
import BotonIcono from '../components/BotonIcono.vue'
import ModalDialogo from '../components/ModalDialogo.vue'

const avisos = useAvisosStore()

const filtros = reactive({ nombre: '', dni: '', activo: 'todos' })
const personas = ref([])
const paginacion = ref({ page: 1, total_pages: 1, total: 0 })
const cargando = ref(false)
const tiposMenu = ref([])
const formulario = ref(null)
const guardando = ref(false)
const aEliminar = ref(null)
let tipoFijoId = null

async function cargar(pagina = 1) {
  cargando.value = true
  try {
    const respuesta = await listarPersonal({ ...filtros, tipoPersonal: tipoFijoId, page: pagina })
    personas.value = respuesta.data
    paginacion.value = respuesta.pagination
  } catch (e) {
    avisos.error(e.message)
  } finally {
    cargando.value = false
  }
}

function limpiar() {
  filtros.nombre = ''
  filtros.dni = ''
  filtros.activo = 'todos'
  cargar()
}

function nuevo() {
  formulario.value = { id: null, dni: '', nombre: '', apellido: '', tipo_menu_id: '' }
}

function editar(p) {
  formulario.value = {
    id: p.id,
    dni: p.dni,
    nombre: p.nombre,
    apellido: p.apellido,
    tipo_menu_id: tiposMenu.value.find((m) => m.nombre === p.tipo_menu)?.id ?? '',
  }
}

async function guardar() {
  const { id, ...datos } = formulario.value
  datos.tipo_personal_id = tipoFijoId
  guardando.value = true
  try {
    if (id) {
      await editarPersonal(id, datos)
      avisos.exito('Personal actualizado.')
    } else {
      await crearPersonal(datos)
      avisos.exito('Personal creado.')
    }
    formulario.value = null
    cargar(paginacion.value.page)
  } catch (e) {
    avisos.error(e.message)
  } finally {
    guardando.value = false
  }
}

async function confirmarEliminar() {
  guardando.value = true
  try {
    const r = await eliminarPersonal(aEliminar.value.id)
    avisos.exito(r.mensaje)
    aEliminar.value = null
    cargar(paginacion.value.page)
  } catch (e) {
    avisos.error(e.message)
  } finally {
    guardando.value = false
  }
}

onMounted(async () => {
  try {
    tiposMenu.value = await listarTiposMenu()
    const tipos = await listarTiposPersonal()
    tipoFijoId = tipos.find((t) => t.nombre === 'Personal Fijo')?.id ?? null
  } catch (e) {
    avisos.error(e.message)
    return
  }
  cargar()
})
</script>

<template>
  <section class="card" style="padding: 20px">
    <form class="filtros" @submit.prevent="cargar()">
      <div class="form-group">
        <label for="f-nombre">Nombre o apellido</label>
        <input id="f-nombre" v-model="filtros.nombre" type="text" placeholder="Buscar por texto..." />
      </div>
      <div class="form-group">
        <label for="f-dni">DNI</label>
        <input id="f-dni" v-model="filtros.dni" type="text" inputmode="numeric" placeholder="Número sin puntos" />
      </div>
      <div class="form-group">
        <label for="f-estado">Estado</label>
        <select id="f-estado" v-model="filtros.activo">
          <option value="todos">Todos</option>
          <option value="true">Activos</option>
          <option value="false">Inactivos</option>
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
      <h2>Personal del sector</h2>
      <div class="encabezado__derecha">
        <span class="is-muted">{{ paginacion.total }} personas</span>
        <button type="button" class="btn btn-primary" @click="nuevo">Nuevo personal</button>
      </div>
    </header>

    <ModalDialogo
      :abierto="formulario !== null"
      :titulo="formulario?.id ? 'Editar personal' : 'Nuevo personal'"
      @cerrar="formulario = null"
    >
      <form v-if="formulario" class="formulario" @submit.prevent="guardar">
        <div class="form-group">
          <label for="p-dni">DNI</label>
          <input id="p-dni" v-model="formulario.dni" type="text" inputmode="numeric" required />
        </div>
        <div class="form-group">
          <label for="p-nombre">Nombre</label>
          <input id="p-nombre" v-model="formulario.nombre" type="text" required />
        </div>
        <div class="form-group">
          <label for="p-apellido">Apellido</label>
          <input id="p-apellido" v-model="formulario.apellido" type="text" required />
        </div>
        <div class="form-group">
          <label for="p-menu">Menú predeterminado</label>
          <select id="p-menu" v-model="formulario.tipo_menu_id" required>
            <option value="" disabled>Elegí un menú</option>
            <option v-for="m in tiposMenu" :key="m.id" :value="m.id">{{ m.nombre }}</option>
          </select>
        </div>
        <div class="filtros__acciones">
          <button type="submit" class="btn btn-primary" :disabled="guardando">
            {{ formulario.id ? 'Guardar cambios' : 'Crear' }}
          </button>
          <button type="button" class="btn btn-secondary" @click="formulario = null">Cancelar</button>
        </div>
      </form>
    </ModalDialogo>

    <ModalDialogo :abierto="aEliminar !== null" titulo="Eliminar personal" @cerrar="aEliminar = null">
      <p v-if="aEliminar">
        ¿Eliminar a <strong>{{ aEliminar.apellido }}, {{ aEliminar.nombre }}</strong>?
        Si tiene pedidos anteriores, no se borra: queda como inactivo.
      </p>
      <div class="filtros__acciones" style="margin-top: 16px">
        <button type="button" class="btn btn-danger" :disabled="guardando" @click="confirmarEliminar">Eliminar</button>
        <button type="button" class="btn btn-secondary" @click="aEliminar = null">Cancelar</button>
      </div>
    </ModalDialogo>

    <EstadoCarga v-if="cargando" texto="Cargando personal…" />
    <EstadoVacio v-else-if="personas.length === 0">
      No se encontró personal con esos filtros.
    </EstadoVacio>
    <template v-else>
      <div class="table-scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">Nombre y apellido</th>
              <th scope="col" class="mono">DNI</th>
              <th scope="col">Menú predeterminado</th>
              <th scope="col">Estado</th>
              <th scope="col">Acciones</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in personas" :key="p.id">
              <td>{{ p.apellido }}, {{ p.nombre }}</td>
              <td class="mono is-muted">{{ p.dni }}</td>
              <td>{{ p.tipo_menu ?? '—' }}</td>
              <td>
                <span class="badge" :class="p.activo ? 'badge--success' : 'badge--neutral'">
                  {{ p.activo ? 'Activo' : 'Inactivo' }}
                </span>
              </td>
              <td>
                <BotonIcono etiqueta="Editar" @click="editar(p)">
                  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor"
                       stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <path d="M12 20h9" />
                    <path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z" />
                  </svg>
                </BotonIcono>
                <BotonIcono etiqueta="Eliminar" peligro @click="aEliminar = p">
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
</template>

<style scoped>
.filtros {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 14px;
  align-items: flex-end;
}
.filtros__acciones {
  display: flex;
  gap: 10px;
}
.encabezado {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border);
}
.encabezado__derecha {
  display: flex;
  align-items: center;
  gap: 14px;
}
.formulario {
  display: grid;
  gap: 14px;
}
.encabezado h2 {
  font-size: 16px;
}
</style>

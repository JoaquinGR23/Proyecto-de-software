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
import { erroresDeApi, hayErrores, NOMBRE_MAX, PATRON_NOMBRE_PERSONA, validarDni, validarSeleccion, validarTexto } from '@/utils/validaciones'
import { useAvisosStore } from '@/stores/avisos'
import { notifyApiError } from '@/shared/notifyApiError'
import EstadoCarga from '@/components/EstadoCarga.vue'
import EstadoVacio from '@/components/EstadoVacio.vue'
import EstadoError from '@/components/EstadoError.vue'
import PaginacionTabla from '@/components/PaginacionTabla.vue'
import BotonIcono from '@/components/BotonIcono.vue'
import ModalDialogo from '@/components/ModalDialogo.vue'

const avisos = useAvisosStore()

// Por defecto solo el personal activo; el estado se puede cambiar en el filtro
const filtros = reactive({ nombre: '', dni: '', activo: 'true' })
const personas = ref([])
const paginacion = ref({ page: 1, total_pages: 1, total: 0 })
const cargando = ref(false)
const errorCarga = ref(false)
const tiposMenu = ref([])
const formulario = ref(null)
const errores = ref({})
const guardando = ref(false)
const aEliminar = ref(null)
let tipoFijoId = null

async function cargar(pagina = 1) {
  cargando.value = true
  errorCarga.value = false
  try {
    const respuesta = await listarPersonal({ ...filtros, tipoPersonal: tipoFijoId, page: pagina })
    personas.value = respuesta.data
    paginacion.value = respuesta.pagination
  } catch (e) {
    errorCarga.value = true
    notifyApiError(e)
  } finally {
    cargando.value = false
  }
}

function limpiar() {
  filtros.nombre = ''
  filtros.dni = ''
  filtros.activo = 'true'
  cargar()
}

const CAMPOS = ['dni', 'nombre', 'apellido', 'tipo_menu']

function validar(f) {
  const persona = (etiqueta) => ({
    maximo: NOMBRE_MAX,
    patron: PATRON_NOMBRE_PERSONA,
    msgPatron: `${etiqueta} solo puede tener letras, espacios, apóstrofes y guiones.`,
  })
  return {
    dni: validarDni(f.dni),
    nombre: validarTexto(f.nombre, 'El nombre', persona('El nombre')),
    apellido: validarTexto(f.apellido, 'El apellido', persona('El apellido')),
    tipo_menu: validarSeleccion(f.tipo_menu_id, 'un tipo de menú'),
  }
}

function nuevo() {
  errores.value = {}
  formulario.value = { id: null, dni: '', nombre: '', apellido: '', tipo_menu_id: '' }
}

function editar(p) {
  errores.value = {}
  formulario.value = {
    id: p.id,
    dni: p.dni,
    nombre: p.nombre,
    apellido: p.apellido,
    tipo_menu_id: tiposMenu.value.find((m) => m.nombre === p.tipo_menu)?.id ?? '',
  }
}

async function guardar() {
  errores.value = validar(formulario.value)
  if (hayErrores(errores.value)) return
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
    // Si la API informa errores de campos del formulario, van junto a cada campo
    const deApi = erroresDeApi(e.errors)
    if (deApi.dni_existente) deApi.dni = deApi.dni_existente
    if (CAMPOS.some((c) => deApi[c])) errores.value = deApi
    else notifyApiError(e)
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
    // 409: la ficha cambió: se cierra el aviso y se recarga la lista
    notifyApiError(e, {
      onConflict: () => {
        aEliminar.value = null
        cargar(paginacion.value.page)
      },
    })
  } finally {
    guardando.value = false
  }
}

// Primero los datos que necesita la tabla (tipos de menú y de personal) y después la tabla
async function iniciar() {
  cargando.value = true
  errorCarga.value = false
  try {
    tiposMenu.value = await listarTiposMenu()
    const tipos = await listarTiposPersonal()
    tipoFijoId = tipos.find((t) => t.nombre === 'Personal Fijo')?.id ?? null
  } catch (e) {
    errorCarga.value = true
    cargando.value = false
    notifyApiError(e)
    return
  }
  cargar()
}

onMounted(iniciar)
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
          <option value="true">Activos</option>
          <option value="false">Inactivos</option>
          <option value="todos">Todos</option>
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
        <span class="badge badge--neutral">
          {{ paginacion.total }} {{ paginacion.total === 1 ? 'persona' : 'personas' }}
        </span>
        <button type="button" class="btn btn-primary btn-mas" aria-label="Nuevo personal" title="Nuevo personal" @click="nuevo">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <path d="M15 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm-9-2V7H4v3H1v2h3v3h2v-3h3v-2H6zm9 4c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" />
          </svg>
        </button>
      </div>
    </header>

    <ModalDialogo
      :abierto="formulario !== null"
      :titulo="formulario?.id ? 'Editar personal' : 'Nuevo personal'"
      @cerrar="formulario = null"
    >
      <form v-if="formulario" class="formulario" novalidate @submit.prevent="guardar">
        <div class="form-group">
          <label for="p-dni">DNI</label>
          <input id="p-dni" v-model="formulario.dni" type="text" inputmode="numeric" :aria-invalid="!!errores.dni" />
          <p v-if="errores.dni" class="campo-error" role="alert">{{ errores.dni }}</p>
        </div>
        <div class="form-group">
          <label for="p-nombre">Nombre</label>
          <input id="p-nombre" v-model="formulario.nombre" type="text" :aria-invalid="!!errores.nombre" />
          <p v-if="errores.nombre" class="campo-error" role="alert">{{ errores.nombre }}</p>
        </div>
        <div class="form-group">
          <label for="p-apellido">Apellido</label>
          <input id="p-apellido" v-model="formulario.apellido" type="text" :aria-invalid="!!errores.apellido" />
          <p v-if="errores.apellido" class="campo-error" role="alert">{{ errores.apellido }}</p>
        </div>
        <div class="form-group">
          <label for="p-menu">Menú predeterminado</label>
          <select id="p-menu" v-model="formulario.tipo_menu_id" :aria-invalid="!!errores.tipo_menu">
            <option value="" disabled>Elegí un menú</option>
            <option v-for="m in tiposMenu" :key="m.id" :value="m.id">{{ m.nombre }}</option>
          </select>
          <p v-if="errores.tipo_menu" class="campo-error" role="alert">{{ errores.tipo_menu }}</p>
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
    <EstadoError v-else-if="errorCarga" texto="No se pudo cargar el personal." @reintentar="iniciar" />
    <EstadoVacio v-else-if="personas.length === 0">
      No se encontró personal con esos filtros.
    </EstadoVacio>
    <template v-else>
      <div class="table-scroll">
        <table class="tabla-compacta tabla-personal">
          <thead>
            <tr>
              <th scope="col">Nombre y apellido</th>
              <th scope="col" class="mono">DNI</th>
              <th scope="col" class="col-menu">Menú</th>
              <th scope="col">Estado</th>
              <th scope="col">Acciones</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in personas" :key="p.id">
              <td>{{ p.apellido }}, {{ p.nombre }}</td>
              <td class="mono is-muted">{{ p.dni }}</td>
              <td class="col-menu">{{ p.tipo_menu ?? '—' }}</td>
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

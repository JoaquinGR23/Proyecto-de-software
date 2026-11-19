<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  crearCupo,
  editarCupo,
  listarCupos,
  listarSectores,
  obtenerCupo,
} from '../services/cuposService'
import { useAvisosStore } from '@/stores/avisos'
import { notifyApiError } from '@/shared/notifyApiError'
import EstadoCarga from '@/components/EstadoCarga.vue'

const route = useRoute()
const router = useRouter()
const avisos = useAvisosStore()

const cupoId = route.params.id ? Number(route.params.id) : null
const editando = computed(() => cupoId !== null)

const comidas = ref([
  { value: 'desayuno', label: 'Desayuno' },
  { value: 'almuerzo', label: 'Almuerzo' },
  { value: 'merienda', label: 'Merienda' },
  { value: 'cena', label: 'Cena' },
])

const form = reactive({
  sector_id: '',
  tipo_comida: '',
  cantidad: '',
})

const sectores = ref([])
const cargando = ref(false)
const guardando = ref(false)
const errores = ref({})
const cupoDuplicadoId = ref(null)

function validarCliente() {
  const err = {}
  if (!form.sector_id) {
    err.sector_id = 'Seleccioná un sector.'
  }
  if (!form.tipo_comida) {
    err.tipo_comida = 'Seleccioná un tipo de comida.'
  }
  const cant = Number(form.cantidad)
  if (!form.cantidad || !Number.isInteger(cant) || cant <= 0) {
    err.cantidad = 'La cantidad debe ser un número entero mayor a 0.'
  }
  return err
}

async function guardar() {
  cupoDuplicadoId.value = null
  errores.value = validarCliente()
  if (Object.keys(errores.value).length > 0) return

  const payload = {
    sector_id: Number(form.sector_id),
    tipo_comida: form.tipo_comida,
    cantidad: Number(form.cantidad),
  }

  guardando.value = true
  try {
    if (editando.value) {
      await editarCupo(cupoId, payload)
      avisos.exito('Cupo actualizado correctamente.')
    } else {
      await crearCupo(payload)
      avisos.exito('Cupo creado correctamente.')
    }
    router.push({ name: 'cupos' })
  } catch (e) {
    if (e?.status === 400 && e?.errors) {
      const apiErr = {}
      for (const [campo, msgs] of Object.entries(e.errors)) {
        apiErr[campo] = Array.isArray(msgs) ? msgs[0] : msgs
      }
      errores.value = apiErr
      return
    }

    if (e?.status === 404) {
      notifyApiError(e)
      router.push({ name: 'cupos' })
      return
    }

    if (e?.status === 409) {
      notifyApiError(e)
      // Buscar el ID del cupo existente para ofrecer ir a editarlo
      try {
        const res = await listarCupos({
          sectorId: payload.sector_id,
          tipoComida: payload.tipo_comida,
        })
        if (res.data?.length > 0) {
          cupoDuplicadoId.value = res.data[0].id
        }
      } catch {}
      return
    }

    notifyApiError(e)
  } finally {
    guardando.value = false
  }
}

onMounted(async () => {
  cargando.value = true
  try {
    // En alta solo sectores activos; en edición traemos todos por si el sector se desactivó luego
    const rSectores = await listarSectores({ estado: editando.value ? 'todos' : 'activo' })
    sectores.value = rSectores.data.filter(
      (s) => s.nombre.trim().toLowerCase() !== 'residentes',
    )

    if (editando.value) {
      const res = await obtenerCupo(cupoId)
      const cupo = res.data
      form.sector_id = String(cupo.sector_id)
      form.tipo_comida = cupo.tipo_comida
      form.cantidad = cupo.cantidad
    }
  } catch (e) {
    notifyApiError(e)
    if (e?.status === 404) {
      router.push({ name: 'cupos' })
    }
  } finally {
    cargando.value = false
  }
})
</script>

<template>
  <section class="card" style="max-width: 720px; width: 100%; margin-inline: auto;">
    <header class="encabezado">
      <h2>{{ editando ? 'Modificar cupo' : 'Nuevo cupo' }}</h2>
    </header>

    <div style="padding: 20px;">
      <p v-if="editando" class="nota-advertencia" role="status" style="margin-top: 0; margin-bottom: 16px;">
        El cambio se aplica solo a los pedidos que se registren a partir de ahora.
      </p>

      <div v-if="cupoDuplicadoId" class="nota-advertencia" role="alert" style="margin-top: 0; margin-bottom: 16px; display: flex; align-items: center; justify-content: space-between; gap: 12px;">
        <span>Ya existe un cupo para ese sector y tipo de comida.</span>
        <button
          type="button"
          class="btn btn-secondary"
          @click="router.push({ name: 'cupo-editar', params: { id: cupoDuplicadoId } })"
        >
          Editar cupo existente
        </button>
      </div>

      <EstadoCarga v-if="cargando" texto="Cargando datos…" />
      <form v-else class="formulario" novalidate @submit.prevent="guardar">
        <div class="form-group">
          <label for="c-sector">Sector</label>
          <select
            id="c-sector"
            v-model="form.sector_id"
            :disabled="editando"
            :aria-invalid="!!errores.sector_id"
          >
            <option value="" disabled>Seleccioná un sector</option>
            <option v-for="s in sectores" :key="s.id" :value="String(s.id)">
              {{ s.nombre }}
            </option>
          </select>
          <p v-if="errores.sector_id" class="campo-error" role="alert">{{ errores.sector_id }}</p>
        </div>

        <div class="form-group">
          <label for="c-comida">Tipo de comida</label>
          <select
            id="c-comida"
            v-model="form.tipo_comida"
            :disabled="editando"
            :aria-invalid="!!errores.tipo_comida"
          >
            <option value="" disabled>Seleccioná un tipo de comida</option>
            <option v-for="c in comidas" :key="c.value" :value="c.value">
              {{ c.label }}
            </option>
          </select>
          <p v-if="errores.tipo_comida" class="campo-error" role="alert">{{ errores.tipo_comida }}</p>
        </div>

        <div class="form-group">
          <label for="c-cantidad">Cantidad máxima (solicitudes regulares)</label>
          <input
            id="c-cantidad"
            v-model.number="form.cantidad"
            type="number"
            min="1"
            step="1"
            inputmode="numeric"
            placeholder="Ej: 15"
            :aria-invalid="!!errores.cantidad"
          />
          <p v-if="errores.cantidad" class="campo-error" role="alert">{{ errores.cantidad }}</p>
        </div>

        <div class="acciones-pie" style="margin-bottom: 0;">
          <button
            type="button"
            class="btn btn-secondary"
            @click="router.push({ name: 'cupos' })"
          >
            Cancelar
          </button>
          <button type="submit" class="btn btn-primary" :disabled="guardando">
            {{ guardando ? 'Guardando…' : (editando ? 'Guardar cambios' : 'Crear cupo') }}
          </button>
        </div>
      </form>
    </div>
  </section>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAutorizacionStore } from '../stores/Autorizacion'
import { useAvisosStore } from '@/stores/avisos'
import { formatDate } from '@/shared/formatDate'
import { notifyApiError } from '@/shared/notifyApiError'
import { useAsyncAction } from '@/shared/useAsyncAction'
import ModalDialogo from '@/components/ModalDialogo.vue' // TODO: ajustar la ruta según dónde esté el componente

const route = useRoute()
const router = useRouter()
const store = useAutorizacionStore()
const avisos = useAvisosStore()

const pedidoId = route.params.id
const pedido = ref(null)
const cargando = ref(true)

/* Constantes y utilidades */
const COMIDAS = ['desayuno', 'almuerzo', 'merienda', 'cena']
const COMIDA_LABEL = { desayuno: 'Desayuno', almuerzo: 'Almuerzo', merienda: 'Merienda', cena: 'Cena' }
const ESTADO_LABEL = { confirmado: 'Pendiente', autorizado: 'Autorizado', rechazado: 'Rechazado' }
const ESTADO_BADGE = { confirmado: 'badge--accent', autorizado: 'badge--success', rechazado: 'badge--danger' }

const hoy = new Date().toISOString().split('T')[0]

const nombreMenu = (id) => store.tiposMenu.find((m) => String(m.id) === String(id))?.nombre ?? `Menú ${id}`
const etiquetaEstado = (e) => ESTADO_LABEL[e] ?? e
const esExcepcion = (s) => String(s.condicion).toLowerCase().startsWith('excep')

/* Estado local de la vista */
const borrador = reactive({})
const confirmando = ref(false)
const rechazando = ref(false)
const motivo = ref('')
const errorMotivo = ref('')

async function cargarDetalle() {
  cargando.value = true
  try {
    if (!store.tiposMenu.length) {
      await store.cargarTodo()
    }
    pedido.value = await store.obtenerPedido(pedidoId)
  } catch (e) {
    notifyApiError(e, { onRetry: cargarDetalle })
  } finally {
    cargando.value = false
  }
}

onMounted(cargarDetalle)

/* Lógica de permisos y decisiones */
const hayEntregadas = computed(() => !!pedido.value?.solicitudes?.some((s) => s.entregada))

const motivoSoloLectura = computed(() => {
  const p = pedido.value
  if (!p) return ''
  if (p.fecha < hoy) return 'Período anterior: solo se puede consultar.'
  if (p.estado === 'rechazado') return 'Este pedido fue rechazado.'
  if (hayEntregadas.value) return 'Hay comidas ya entregadas: la autorización no se puede corregir.'
  return ''
})

const puedeEditar = computed(() => {
  if (!pedido.value) return false
  if (pedido.value.fecha < hoy) return false
  if (hayEntregadas.value) return false
  return ['confirmado', 'autorizado'].includes(pedido.value.estado)
})

const puedeRechazar = computed(() => puedeEditar.value)
const esCorreccion = computed(() => pedido.value?.estado === 'autorizado')

const decision = (s) => (s.id in borrador ? borrador[s.id] : s.autorizada)
const textoDecision = (s) => (decision(s) ? 'Autorizada' : 'No autorizada')
const badgeDecision = (s) => (decision(s) ? 'badge--success' : 'badge--neutral')

function decidir(s, valor) {
  if (!puedeEditar.value) return
  if (valor === s.autorizada) delete borrador[s.id]
  else borrador[s.id] = valor
}

function aplicar(sols, valor) {
  sols.forEach((s) => decidir(s, valor))
}

const resumen = computed(() => {
  const p = pedido.value
  if (!p) return null
  const porComida = COMIDAS.map((c) => {
    const sols = p.solicitudes.filter((s) => s.comida === c)
    return { comida: c, pedidas: sols.length, autorizadas: sols.filter((s) => decision(s)).length }
  }).filter((x) => x.pedidas > 0)
  return {
    porComida,
    pedidas: p.solicitudes.length,
    autorizadas: p.solicitudes.filter((s) => decision(s)).length,
    guardadas: p.solicitudes.filter((s) => s.autorizada).length,
  }
})

const hayCambios = computed(() => Object.keys(borrador).length > 0)
const puedeConfirmar = computed(() => (esCorreccion.value ? hayCambios.value : resumen.value?.autorizadas > 0))

const comidasDelPedido = computed(() => COMIDAS.filter((c) => pedido.value?.solicitudes.some((s) => s.comida === c)))
const delGrupo = (pred) => pedido.value?.solicitudes.filter(pred) ?? []
const grupoMarcado = (pred) => {
  const g = delGrupo(pred)
  return g.length > 0 && g.every((s) => decision(s))
}
const alternarGrupo = (pred) => aplicar(delGrupo(pred), !grupoMarcado(pred))
const todasAutorizadas = computed(() => grupoMarcado(() => true))

function descartarCambios() {
  Object.keys(borrador).forEach((k) => delete borrador[k])
  confirmando.value = false
}

function abrirRechazo() {
  motivo.value = ''
  errorMotivo.value = ''
  rechazando.value = true
}

function cerrarRechazo() {
  rechazando.value = false
  errorMotivo.value = ''
}

function volver() {
  router.back()
}

async function recargarPorConflicto(limpiarBorrador = false) {
  try {
    pedido.value = await store.obtenerPedido(pedidoId)
    if (limpiarBorrador) descartarCambios()
  } catch (err) {
    notifyApiError(err)
  }
}

const MAX_MOTIVO = 500

async function ejecutarConfirmacion() {
  const decisiones = pedido.value.solicitudes.map((s) => ({
    id: s.id,
    autorizada: decision(s) === true,
  }))

  try {
    await store.autorizar(pedido.value.id, { version: pedido.value.version, decisiones })
    avisos.exito(esCorreccion.value ? 'Autorización corregida con éxito.' : 'Pedido autorizado.')
    volver()
  } catch (e) {
    notifyApiError(e, {
      onConflict: () => recargarPorConflicto(true),
      onRetry: () => ejecutarConfirmacion(),
    })
  }
}

const { run: solicitarConfirmar, loading: enviandoConfirmar } = useAsyncAction(async () => {
  await ejecutarConfirmacion()
})

async function ejecutarRechazo(textoMotivo) {
  try {
    await store.rechazar(pedido.value.id, {
      version: pedido.value.version,
      motivo: textoMotivo,
    })
    avisos.exito('Pedido rechazado.')
    volver()
  } catch (e) {
    if (e?.status === 400 && e?.errors?.motivo) {
      errorMotivo.value = Array.isArray(e.errors.motivo) ? e.errors.motivo[0] : e.errors.motivo
      return
    }
    notifyApiError(e, {
      onConflict: () => { cerrarRechazo(); recargarPorConflicto(false) },
      onRetry: () => ejecutarRechazo(textoMotivo),
    })
  }
}

const { run: solicitarRechazar, loading: enviandoRechazar } = useAsyncAction(async () => {
  const textoMotivo = motivo.value.trim()
  if (!textoMotivo) {
    errorMotivo.value = 'Escribí el motivo del rechazo.'
    return
  }
  if (textoMotivo.length > MAX_MOTIVO) {
    errorMotivo.value = `El motivo no puede superar los ${MAX_MOTIVO} caracteres.`
    return
  }

  errorMotivo.value = ''
  await ejecutarRechazo(textoMotivo)
})

const enviando = computed(() => enviandoConfirmar.value || enviandoRechazar.value)
</script>

<template>
  <div class="container" style="padding-top: 20px; padding-bottom: 40px;">
    <!-- Botón Volver -->
    <button type="button" class="btn btn-secondary" style="margin-bottom: 16px;" @click="volver">
      ← Volver al listado
    </button>

    <div v-if="cargando" class="card" style="padding: 24px; text-align: center;">
      Cargando detalle del pedido...
    </div>

    <div v-else-if="pedido" class="card" style="padding: 24px;">
      <!-- Encabezado de la Vista -->
      <header style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px; flex-wrap: wrap; gap: 12px;">
        <div>
          <h1 style="margin: 0 0 6px; font-size: 22px;">
            {{ pedido.sectorNombre || `Sector ${pedido.sectorId}` }} · {{ formatDate(pedido.fecha) }}
          </h1>
          <span class="badge" :class="ESTADO_BADGE[pedido.estado]">{{ etiquetaEstado(pedido.estado) }}</span>
        </div>
      </header>

      <p v-if="motivoSoloLectura" class="nota-solo-lectura">{{ motivoSoloLectura }}</p>

      <div v-if="pedido.estado === 'rechazado' && pedido.motivo" class="detalle__motivo modal-seccion-espacio">
        <strong>Motivo del rechazo:</strong> {{ pedido.motivo }}
      </div>

      <!-- Métricas del Pedido -->
      <div class="stats-row modal-seccion-espacio">
        <div class="stat-card modal-stat-card">
          <span class="stat-card__label">Solicitudes Pedidas</span>
          <span class="stat-card__value modal-stat-value">{{ pedido.solicitudes.length }}</span>
        </div>
        <div class="stat-card modal-stat-card">
          <span class="stat-card__label">Autorizadas (Guardadas)</span>
          <span class="stat-card__value modal-stat-value">{{ resumen.guardadas }}</span>
        </div>
      </div>

      <!-- Acciones Masivas -->
      <div v-if="puedeEditar" class="card modal-acciones-card">
        <p class="modal-acciones-ayuda">
          Marcá las solicitudes que querés autorizar: las que no marques quedan sin autorizar.
        </p>
        <div class="toolbar__group modal-acciones-grupo">
          <button type="button" class="btn btn-secondary btn--sm" @click="aplicar(pedido.solicitudes, true)">Autorizar pedido completo</button>
          <button type="button" class="btn btn-secondary btn--sm" @click="aplicar(pedido.solicitudes.filter((s) => !esExcepcion(s)), true)">Autorizar solo regulares</button>
          <button type="button" class="btn btn-secondary btn--sm" @click="aplicar(pedido.solicitudes, false)">Desmarcar todas</button>
        </div>

        <fieldset class="modal-fieldset">
          <legend class="modal-fieldset-leyenda">Autorizar por grupo</legend>
          <div class="toolbar__group">
            <button v-for="c in comidasDelPedido" :key="c" type="button" class="btn btn--xs" :class="grupoMarcado((s) => s.comida === c) ? 'btn-primary' : 'btn-secondary'" @click="alternarGrupo((s) => s.comida === c)">
              {{ COMIDA_LABEL[c] }}
            </button>
            <button type="button" class="btn btn--xs" :class="grupoMarcado((s) => !esExcepcion(s)) ? 'btn-primary' : 'btn-secondary'" @click="alternarGrupo((s) => !esExcepcion(s))">
              Regulares
            </button>
            <button type="button" class="btn btn--xs" :class="grupoMarcado(esExcepcion) ? 'btn-primary' : 'btn-secondary'" @click="alternarGrupo(esExcepcion)">
              Excepciones
            </button>
          </div>
        </fieldset>
      </div>

      <!-- Tabla de Solicitudes -->
      <div class="table-scroll">
        <table class="tabla-compacta">
          <thead>
            <tr>
              <th v-if="puedeEditar" scope="col" class="col-center width-40">
                <input type="checkbox" :checked="todasAutorizadas" aria-label="Autorizar todas las solicitudes" @change="aplicar(pedido.solicitudes, $event.target.checked)" />
              </th>
              <th scope="col">Persona</th>
              <th scope="col">DNI</th>
              <th scope="col">Comida</th>
              <th scope="col">Menú</th>
              <th scope="col">Condición</th>
              <th scope="col">Estado</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="s in pedido.solicitudes" :key="s.id" :class="{ 'fila-modificada': s.id in borrador }">
              <td v-if="puedeEditar" class="col-center">
                <input type="checkbox" :checked="decision(s)" :aria-label="`Autorizar ${s.persona}`" @change="decidir(s, $event.target.checked)" />
              </td>
              <td><strong>{{ s.persona }}</strong></td>
              <td class="is-muted">{{ s.dni }}</td>
              <td>
                {{ COMIDA_LABEL[s.comida] }}
                <span v-if="s.entregada" class="badge badge--neutral badge-entregada">Entregada</span>
              </td>
              <td>{{ nombreMenu(s.menuId) }}</td>
              <td>
                <span class="badge" :class="esExcepcion(s) ? 'badge--amber' : 'badge--neutral'">
                  {{ esExcepcion(s) ? 'Excepción' : 'Regular' }}
                </span>
              </td>
              <td>
                <span class="badge" :class="badgeDecision(s)">{{ textoDecision(s) }}</span>
                <span v-if="s.id in borrador" class="texto-cambio-borrador">Cambio sin guardar</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>


      <!-- Rechazo del pedido completo (el motivo se pide en un modal) -->
      <div v-if="puedeRechazar" class="modal-seccion-rechazo">
        <p class="modal-ayuda-rechazo">
          Rechazar el pedido completo lo deja en estado «Rechazado» y todas sus comidas pasan a quedar sin autorizar.
        </p>
        <button type="button" class="btn btn-danger" @click="abrirRechazo">
          Rechazar pedido completo
        </button>
      </div>

      <!-- Pie de Pagina -->
      <footer v-if="puedeEditar" style="margin-top: 24px; padding-top: 16px; border-top: 1px solid var(--border);">
        <div class="modal-footer-resumen">
          <span class="texto-resumen-totales">
            Pedidas <strong>{{ resumen.pedidas }}</strong> · Quedarían autorizadas <strong>{{ resumen.autorizadas }}</strong>
          </span>
          <div class="toolbar__group">
            <button type="button" class="btn btn-primary" :disabled="!puedeConfirmar" @click="confirmando = true">
              {{ esCorreccion ? 'Revisar corrección' : 'Revisar y confirmar' }}
            </button>
            <button v-if="hayCambios" type="button" class="btn btn-secondary" @click="descartarCambios">Descartar cambios</button>
          </div>
        </div>
      </footer>

      <!-- Modal: confirmar autorización o corrección -->
      <ModalDialogo
        :abierto="confirmando"
        :titulo="esCorreccion ? 'Confirmar corrección' : 'Confirmar autorización'"
        @cerrar="confirmando = false"
      >
        <div class="modal-confirmacion-bloque">
          <table class="tabla-compacta modal-seccion-espacio-sm">
            <thead>
              <tr>
                <th scope="col">Comida</th>
                <th scope="col" class="num">Pedidas</th>
                <th scope="col" class="num">Quedarían autorizadas</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in resumen.porComida" :key="r.comida">
                <td>{{ COMIDA_LABEL[r.comida] }}</td>
                <td class="num">{{ r.pedidas }}</td>
                <td class="num">{{ r.autorizadas }}</td>
              </tr>
            </tbody>
          </table>
          <div class="toolbar__group modal-flex-end">
            <button type="button" class="btn btn-primary" :disabled="enviando" @click="solicitarConfirmar">
              {{ enviandoConfirmar ? 'Guardando...' : (esCorreccion ? 'Confirmar corrección' : 'Confirmar autorización') }}
            </button>
            <button type="button" class="btn btn-secondary" :disabled="enviando" @click="confirmando = false">
              Volver a editar
            </button>
          </div>
        </div>
      </ModalDialogo>

      <!-- Modal: rechazar el pedido completo (motivo obligatorio) -->
      <ModalDialogo :abierto="rechazando" titulo="Rechazar pedido completo" @cerrar="cerrarRechazo">
        <form novalidate class="form-group" @submit.prevent="solicitarRechazar">
          <label for="motivo">Motivo del rechazo (obligatorio)</label>
          <textarea
            id="motivo"
            v-model="motivo"
            rows="3"
            :maxlength="MAX_MOTIVO"
            class="form-control full-width"
            :aria-invalid="!!errorMotivo"
            required
            autofocus
            @input="errorMotivo = ''"
          />
          <p v-if="errorMotivo" class="texto-error-motivo">{{ errorMotivo }}</p>
          <div class="toolbar__group modal-top-10">
            <button type="submit" class="btn btn-danger" :disabled="enviando">
              {{ enviandoRechazar ? 'Rechazando...' : 'Confirmar rechazo' }}
            </button>
            <button type="button" class="btn btn-secondary" :disabled="enviando" @click="cerrarRechazo">
              Cancelar
            </button>
          </div>
        </form>
      </ModalDialogo>
    </div>
  </div>
</template>
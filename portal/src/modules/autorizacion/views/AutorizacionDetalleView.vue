<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAutorizacionStore } from '../stores/Autorizacion'
import { aIso } from '@/utils/fechas'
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

const hoy = aIso(new Date()) // fecha local (toISOString da la fecha en UTC y de noche adelanta un día)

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

const filasPersonas = computed(() => {
  const m = new Map()
  for (const s of pedido.value?.solicitudes ?? []) {
    const clave = s.personaId ?? s.dni
    if (!m.has(clave)) m.set(clave, { clave, persona: s.persona, dni: s.dni, porComida: {}, todas: [] })
    const fila = m.get(clave)
    ;(fila.porComida[s.comida] ??= []).push(s)
    fila.todas.push(s)
  }
  return [...m.values()]
})
const personaMarcada = (f) => f.todas.every((s) => decision(s))
const personaModificada = (f) => f.todas.some((s) => s.id in borrador)
const autorizadasDe = (f) => f.todas.filter((s) => decision(s)).length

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
  <div class="container aut-container detalle-wrapper">
    <!-- Barra superior de navegación -->
    <nav class="detalle-nav">
      <button type="button" class="btn btn-secondary btn--sm" @click="volver">
        ← Volver al listado
      </button>
    </nav>

    <!-- Estado de carga -->
    <div v-if="cargando" class="card detalle-estado-vacio">
      <span class="is-muted">Cargando detalle del pedido...</span>
    </div>

    <!-- Contenido principal -->
    <div v-else-if="pedido" class="card detalle-card">
      <!-- Encabezado -->
      <header class="detalle-header">
        <div class="detalle-titulo-bloque">
          <span class="detalle-subtitulo">Detalle de solicitud</span>
          <h1 class="detalle-titulo">
            {{ pedido.sectorNombre || `Sector ${pedido.sectorId}` }}
            <span class="detalle-separador">·</span>
            <span class="detalle-fecha">{{ formatDate(pedido.fecha) }}</span>
          </h1>
        </div>
        <span class="badge detalle-badge-estado" :class="ESTADO_BADGE[pedido.estado]">
          {{ etiquetaEstado(pedido.estado) }}
        </span>
      </header>

      <!-- Avisos de estado -->
      <p v-if="motivoSoloLectura" class="nota-solo-lectura">{{ motivoSoloLectura }}</p>

      <div v-if="pedido.estado === 'rechazado' && pedido.motivo" class="aviso error">
        <div>
          <strong>Motivo del rechazo:</strong> {{ pedido.motivo }}
        </div>
      </div>

      <!-- Métricas del Pedido -->
      <div class="stats-row modal-seccion-espacio">
        <div class="stat-card modal-stat-card">
          <span class="stat-card__label">Personas</span>
          <span class="stat-card__value modal-stat-value">{{ filasPersonas.length }}</span>
        </div>
        <div class="stat-card modal-stat-card">
          <span class="stat-card__label">Solicitudes Pedidas</span>
          <span class="stat-card__value modal-stat-value">{{ pedido.solicitudes.length }}</span>
        </div>
        <div class="stat-card modal-stat-card">
          <span class="stat-card__label">Autorizadas (Guardadas)</span>
          <span class="stat-card__value modal-stat-value">{{ resumen.guardadas }}</span>
        </div>
        <div v-if="puedeEditar" class="stat-card modal-stat-card stat-card--highlight">
          <span class="stat-card__label">Selección Actual</span>
          <span class="stat-card__value modal-stat-value">{{ resumen.autorizadas }}</span>
        </div>
      </div>

      <!-- Panel de Acciones Masivas -->
      <section v-if="puedeEditar" class="card modal-acciones-card" aria-label="Acciones rápidas">
        <p class="modal-acciones-ayuda">
          Marcá las solicitudes que querés autorizar; las que queden sin marcar no serán autorizadas.
        </p>

        <div class="toolbar__group modal-acciones-grupo">
          <button type="button" class="btn btn-secondary btn--sm" @click="aplicar(pedido.solicitudes, true)">
            Autorizar pedido completo
          </button>
          <button type="button" class="btn btn-secondary btn--sm" @click="aplicar(pedido.solicitudes.filter((s) => !esExcepcion(s)), true)">
            Autorizar solo regulares
          </button>
          <button type="button" class="btn btn-secondary btn--sm" @click="aplicar(pedido.solicitudes, false)">
            Desmarcar todas
          </button>
        </div>

        <fieldset class="modal-fieldset">
          <legend class="modal-fieldset-leyenda">Alternar selección por grupo</legend>
          <div class="toolbar__group">
            <button
              v-for="c in comidasDelPedido"
              :key="c"
              type="button"
              class="btn btn--xs"
              :class="grupoMarcado((s) => s.comida === c) ? 'btn-primary' : 'btn-secondary'"
              @click="alternarGrupo((s) => s.comida === c)"
            >
              {{ COMIDA_LABEL[c] }}
            </button>
            <button
              type="button"
              class="btn btn--xs"
              :class="grupoMarcado((s) => !esExcepcion(s)) ? 'btn-primary' : 'btn-secondary'"
              @click="alternarGrupo((s) => !esExcepcion(s))"
            >
              Regulares
            </button>
            <button
              type="button"
              class="btn btn--xs"
              :class="grupoMarcado(esExcepcion) ? 'btn-primary' : 'btn-secondary'"
              @click="alternarGrupo(esExcepcion)"
            >
              Excepciones
            </button>
          </div>
        </fieldset>
      </section>

      <!-- Tabla por persona -->
      <div class="table-scroll detalle-tabla-wrap">
        <table class="tabla-compacta tabla-personas">
          <caption class="sr-only">Solicitudes del pedido por persona y comida</caption>
          <thead>
            <tr>
              <th scope="col" class="col-persona">
                <label v-if="puedeEditar" class="celda-check">
                  <input
                    type="checkbox"
                    :checked="todasAutorizadas"
                    aria-label="Autorizar todas las solicitudes del pedido"
                    @change="aplicar(pedido.solicitudes, $event.target.checked)"
                  />
                  <span>Persona</span>
                </label>
                <template v-else>Persona</template>
              </th>
              <th v-for="c in comidasDelPedido" :key="c" scope="col">
                <label v-if="puedeEditar" class="celda-check">
                  <input
                    type="checkbox"
                    :checked="grupoMarcado((s) => s.comida === c)"
                    :aria-label="`Autorizar todos los pedidos de ${COMIDA_LABEL[c]}`"
                    @change="aplicar(delGrupo((s) => s.comida === c), $event.target.checked)"
                  />
                  <span>{{ COMIDA_LABEL[c] }}</span>
                </label>
                <template v-else>{{ COMIDA_LABEL[c] }}</template>
              </th>
              <th scope="col" class="num col-total-persona">Autorizadas</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="f in filasPersonas" :key="f.clave" :class="{ 'fila-modificada': personaModificada(f) }">
              <td class="col-persona">
                <label v-if="puedeEditar" class="celda-check">
                  <input
                    type="checkbox"
                    :checked="personaMarcada(f)"
                    :aria-label="`Autorizar todas las comidas de ${f.persona}`"
                    @change="aplicar(f.todas, $event.target.checked)"
                  />
                  <span class="persona-info">
                    <strong class="persona-nombre">{{ f.persona }}</strong>
                    <small class="persona-dni is-muted">DNI {{ f.dni }}</small>
                  </span>
                </label>
                <div v-else class="persona-info">
                  <strong class="persona-nombre">{{ f.persona }}</strong>
                  <small class="persona-dni is-muted">DNI {{ f.dni }}</small>
                </div>
              </td>

              <td v-for="c in comidasDelPedido" :key="c" class="celda-comida">
                <template v-if="f.porComida[c]">
                  <div
                    v-for="s in f.porComida[c]"
                    :key="s.id"
                    class="celda-solicitud"
                    :class="{ 'celda-solicitud--borrador': s.id in borrador }"
                  >
                    <div class="celda-solicitud-top">
                      <label v-if="puedeEditar" class="celda-check celda-check--compact">
                        <input
                          type="checkbox"
                          :checked="decision(s)"
                          :aria-label="`Autorizar ${COMIDA_LABEL[c]} de ${f.persona}`"
                          @change="decidir(s, $event.target.checked)"
                        />
                        <span :class="{ 'texto-autorizado': decision(s) }">
                          {{ decision(s) ? 'Autorizar' : 'No autorizar' }}
                        </span>
                      </label>
                      <span v-else class="badge" :class="badgeDecision(s)">{{ textoDecision(s) }}</span>
                    </div>

                    <span class="celda-menu">{{ nombreMenu(s.menuId) }}</span>

                    <div class="celda-badges">
                      <span class="badge" :class="esExcepcion(s) ? 'badge--amber' : 'badge--neutral'">
                        {{ esExcepcion(s) ? 'Excepción' : 'Regular' }}
                      </span>
                      <span v-if="s.entregada" class="badge badge--neutral">Entregada</span>
                    </div>

                    <span v-if="s.id in borrador" class="texto-cambio-borrador">● Cambio sin guardar</span>
                  </div>
                </template>
                <span v-else class="celda-vacia is-muted">
                  <span aria-hidden="true">—</span>
                  <span class="sr-only">Sin solicitud</span>
                </span>
              </td>

              <td class="num col-total-persona">
                <span class="contador-persona" :class="{ 'contador-persona--completo': autorizadasDe(f) === f.todas.length }">
                  <strong>{{ autorizadasDe(f) }}</strong> / {{ f.todas.length }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Zona de Rechazo del Pedido -->
      <section v-if="puedeRechazar" class="modal-seccion-rechazo detalle-zona-peligro">
        <div class="detalle-zona-peligro-info">
          <strong class="detalle-zona-peligro-titulo">Rechazar pedido completo</strong>
          <p class="modal-ayuda-rechazo">
            Deja el pedido en estado «Rechazado» y todas sus comidas pasan a quedar sin autorizar.
          </p>
        </div>
        <button type="button" class="btn btn-danger btn--sm" @click="abrirRechazo">
          Rechazar pedido
        </button>
      </section>

      <!-- Barra de Confirmación (Sticky en la parte inferior) -->
      <footer v-if="puedeEditar" class="detalle-footer-sticky">
        <div class="modal-footer-resumen">
          <div class="texto-resumen-totales">
            <span>Pedidas: <strong>{{ resumen.pedidas }}</strong></span>
            <span class="detalle-separador">·</span>
            <span>Quedarían autorizadas: <strong>{{ resumen.autorizadas }}</strong></span>
            <span v-if="hayCambios" class="badge badge--accent badge-cambios">Cambios pendientes</span>
          </div>

          <div class="toolbar__group">
            <button v-if="hayCambios" type="button" class="btn btn-secondary" @click="descartarCambios">
              Descartar cambios
            </button>
            <button type="button" class="btn btn-primary" :disabled="!puedeConfirmar" @click="confirmando = true">
              {{ esCorreccion ? 'Revisar corrección' : 'Revisar y confirmar' }}
            </button>
          </div>
        </div>
      </footer>
    </div>

    <!-- Modal: confirmar autorización o corrección -->
    <ModalDialogo
      v-if="pedido"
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
          <button type="button" class="btn btn-secondary" :disabled="enviando" @click="confirmando = false">
            Volver a editar
          </button>
          <button type="button" class="btn btn-primary" :disabled="enviando" @click="solicitarConfirmar">
            {{ enviandoConfirmar ? 'Guardando...' : (esCorreccion ? 'Confirmar corrección' : 'Confirmar autorización') }}
          </button>
        </div>
      </div>
    </ModalDialogo>

    <!-- Modal: rechazar el pedido completo -->
    <ModalDialogo v-if="pedido" :abierto="rechazando" titulo="Rechazar pedido completo" @cerrar="cerrarRechazo">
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
        <div class="toolbar__group modal-top-10 modal-flex-end">
          <button type="button" class="btn btn-secondary" :disabled="enviando" @click="cerrarRechazo">
            Cancelar
          </button>
          <button type="submit" class="btn btn-danger" :disabled="enviando">
            {{ enviandoRechazar ? 'Rechazando...' : 'Confirmar rechazo' }}
          </button>
        </div>
      </form>
    </ModalDialogo>
  </div>
</template>

<style scoped>
.detalle-wrapper {
  padding-top: 20px;
  padding-bottom: 48px;
}

.detalle-nav {
  margin-bottom: 14px;
}

.detalle-estado-vacio {
  padding: 40px 24px;
  text-align: center;
}

.detalle-card {
  padding: 24px;
  border-radius: var(--radius-sm, 8px);
}

/* Encabezado */
.detalle-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  flex-wrap: wrap;
  padding-bottom: 16px;
  margin-bottom: 16px;
  border-bottom: 1px solid var(--border);
}

.detalle-subtitulo {
  display: block;
  font-size: 11.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-muted);
  margin-bottom: 4px;
}

.detalle-titulo {
  margin: 0;
  font-size: 21px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.25;
}

.detalle-separador {
  margin: 0 6px;
  color: var(--text-muted);
  font-weight: 400;
}

.detalle-fecha {
  font-weight: 500;
  color: var(--text-secondary);
}

.detalle-badge-estado {
  font-size: 13px;
  padding: 5px 12px;
}

/* Métrica destacada */
.stat-card--highlight {
  border-color: var(--accent);
  background: var(--accent-bg);
}

/* Tabla y Celdas */
.detalle-tabla-wrap {
  border: 1px solid var(--border);
  border-radius: var(--radius-sm, 6px);
  background: var(--bg-card, #fff);
}

.tabla-personas {
  min-width: 600px;
  margin: 0;
}

.tabla-personas th {
  background: var(--bg-app);
  border-bottom: 1px solid var(--border);
  font-size: 12.5px;
  color: var(--text-secondary);
}

.tabla-personas th,
.tabla-personas td {
  vertical-align: top;
  padding: 10px 12px;
}

.col-persona {
  min-width: 190px;
  position: sticky;
  left: 0;
  z-index: 2;
  background: var(--bg-card, #fff);
  border-right: 1px solid var(--border-light, var(--border));
}

.tabla-personas thead .col-persona {
  background: var(--bg-app);
}

.tabla-personas tr.fila-modificada .col-persona {
  background: var(--accent-bg);
}

.persona-info {
  display: flex;
  flex-direction: column;
  line-height: 1.3;
}

.persona-nombre {
  font-size: 13.5px;
  color: var(--text-primary);
}

.persona-dni {
  font-size: 11.5px;
  margin-top: 2px;
}

.celda-comida {
  min-width: 165px;
}

.celda-solicitud {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 5px;
  padding: 6px 8px;
  border-radius: 6px;
  background: var(--bg-app);
  border: 1px solid transparent;
}

.celda-solicitud--borrador {
  border-color: var(--accent);
  background: var(--bg-card, #fff);
}

.celda-solicitud + .celda-solicitud {
  margin-top: 8px;
}

.celda-menu {
  font-size: 12.5px;
  font-weight: 500;
  color: var(--text-primary);
}

.celda-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.celda-vacia {
  display: inline-block;
  padding: 6px 8px;
}

.texto-autorizado {
  font-weight: 600;
  color: var(--text-primary);
}

/* Checkboxes con buena área táctil */
.celda-check {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 36px;
  cursor: pointer;
  font-weight: inherit;
  user-select: none;
}

.celda-check--compact {
  min-height: 26px;
  font-size: 12.5px;
}

.celda-check input {
  width: 18px;
  height: 18px;
  flex: none;
  accent-color: var(--accent);
  cursor: pointer;
}

/* Columna de total por persona */
.col-total-persona {
  width: 110px;
  text-align: right;
  vertical-align: middle !important;
}

.contador-persona {
  display: inline-block;
  padding: 3px 8px;
  border-radius: 12px;
  font-size: 12.5px;
  background: var(--neutral-bg);
  color: var(--text-secondary);
}

.contador-persona--completo {
  background: var(--success-bg);
  color: var(--success-fg);
}

/* Zona de rechazo */
.detalle-zona-peligro {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  padding: 14px 16px;
  border-radius: var(--radius-sm, 6px);
  background: var(--bg-app);
  border: 1px solid var(--border);
}

.detalle-zona-peligro-titulo {
  display: block;
  font-size: 13.5px;
  color: var(--text-primary);
  margin-bottom: 2px;
}

.detalle-zona-peligro .modal-ayuda-rechazo {
  margin: 0;
}

/* Footer Sticky */
.detalle-footer-sticky {
  position: sticky;
  bottom: 12px;
  z-index: 10;
  margin-top: 20px;
  padding: 14px 18px;
  background: var(--bg-card, #fff);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm, 8px);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
}

.badge-cambios {
  margin-left: 10px;
  font-size: 11.5px;
}

@media (max-width: 767px) {
  .detalle-card {
    padding: 16px;
  }

  .detalle-zona-peligro {
    flex-direction: column;
    align-items: stretch;
  }

  .detalle-footer-sticky {
    bottom: 0;
    border-radius: 0;
    margin-left: -16px;
    margin-right: -16px;
    margin-bottom: -16px;
  }
}
</style>
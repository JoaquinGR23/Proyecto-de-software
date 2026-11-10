<script setup>
import { ref, reactive, computed, watch, nextTick } from 'vue'

const props = defineProps({
  pedido: { type: Object, required: true },
  tiposMenu: { type: Array, default: () => [] },
  enviando: { type: Boolean, default: false },
})

const emit = defineEmits(['cerrar', 'confirmar', 'rechazar'])

/* Constantes y utilidades */
const COMIDAS = ['desayuno', 'almuerzo', 'merienda', 'cena']
const COMIDA_LABEL = { desayuno: 'Desayuno', almuerzo: 'Almuerzo', merienda: 'Merienda', cena: 'Cena' }
const ESTADO_LABEL = { confirmado: 'Pendiente', autorizado: 'Autorizado', rechazado: 'Rechazado' }
const ESTADO_BADGE = { confirmado: 'badge--accent', autorizado: 'badge--success', rechazado: 'badge--danger' }

const hoy = new Date().toISOString().slice(0, 10)
const pad = (n) => String(n).padStart(2, '0')
const fmt = (s) => {
  if (!s) return ''
  const [y, m, d] = s.split('-')
  return `${d}/${m}/${y}`
}

const nombreMenu = (id) => props.tiposMenu.find((m) => String(m.id) === String(id))?.nombre ?? `Menú ${id}`
const etiquetaEstado = (e) => ESTADO_LABEL[e] ?? e
const esExcepcion = (s) => String(s.condicion).toLowerCase().startsWith('excep')

/* Estado del modal */
const borrador = reactive({})
const confirmando = ref(false)
const rechazando = ref(false)
const motivo = ref('')
const errorMotivo = ref('')
const tituloDetalle = ref(null)

// Restablecer borrador al cambiar de pedido
watch(
  () => props.pedido?.id,
  async (v) => {
    Object.keys(borrador).forEach((k) => delete borrador[k])
    confirmando.value = false
    rechazando.value = false
    motivo.value = ''
    errorMotivo.value = ''
    if (v) {
      await nextTick()
      tituloDetalle.value?.focus()
    }
  },
  { immediate: true },
)

/* Lógica de autorización */
const hayEntregadas = computed(() => !!props.pedido?.solicitudes?.some((s) => s.entregada))
const motivoSoloLectura = computed(() => {
  const p = props.pedido
  if (!p) return ''
  if (p.fecha < hoy) return 'Período anterior: solo se puede consultar.'
  if (p.estado === 'rechazado') return 'Este pedido fue rechazado.'
  if (hayEntregadas.value) return 'Hay comidas ya entregadas: la autorización no se puede corregir.'
  return ''
})
const puedeEditar = computed(() => !!props.pedido && !motivoSoloLectura.value)
const puedeRechazar = computed(() => puedeEditar.value && props.pedido.estado === 'confirmado')
const esCorreccion = computed(() => props.pedido?.estado === 'autorizado')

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
  const p = props.pedido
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

const comidasDelPedido = computed(() => COMIDAS.filter((c) => props.pedido?.solicitudes.some((s) => s.comida === c)))
const delGrupo = (pred) => props.pedido?.solicitudes.filter(pred) ?? []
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

function solicitarConfirmar() {
  const decisiones = props.pedido.solicitudes.map((s) => ({ id: s.id, autorizada: decision(s) === true }))
  emit('confirmar', decisiones)
}

function solicitarRechazar() {
  if (!motivo.value.trim()) {
    errorMotivo.value = 'Escribí el motivo del rechazo.'
    return
  }
  errorMotivo.value = ''
  // Emitimos explícitamente la cadena de texto con el motivo
  emit('rechazar', motivo.value.trim())
}
</script>

<template>
  <div class="modal-overlay" @keydown.esc="$emit('cerrar')">
    <div class="modal modal--ancho" role="dialog" aria-modal="true">
      <header class="modal__encabezado">
        <div>
          <h2 id="titulo-detalle" ref="tituloDetalle" tabindex="-1" style="margin: 0 0 4px;">
            {{ pedido.sectorNombre || `Sector ${pedido.sectorId}` }} · {{ fmt(pedido.fecha) }}
          </h2>
          <span class="badge" :class="ESTADO_BADGE[pedido.estado]">{{ etiquetaEstado(pedido.estado) }}</span>
        </div>
        <button type="button" class="modal__cerrar" aria-label="Cerrar" @click="$emit('cerrar')">×</button>
      </header>

      <div class="modal__cuerpo">
        <p v-if="motivoSoloLectura" class="nota-solo-lectura">{{ motivoSoloLectura }}</p>

        <div v-if="pedido.estado === 'rechazado' && pedido.motivo" class="detalle__motivo" style="margin-bottom: 14px;">
          <strong>Motivo del rechazo:</strong> {{ pedido.motivo }}
        </div>

        <div class="stats-row" style="margin-bottom: 14px;">
          <div class="stat-card" style="padding: 12px 16px;">
            <span class="stat-card__label">Solicitudes Pedidas</span>
            <span class="stat-card__value" style="font-size: 20px;">{{ pedido.solicitudes.length }}</span>
          </div>
          <div class="stat-card" style="padding: 12px 16px;">
            <span class="stat-card__label">Autorizadas (Guardadas)</span>
            <span class="stat-card__value" style="font-size: 20px;">{{ resumen.guardadas }}</span>
          </div>
        </div>

        <!-- Acciones Masivas -->
        <div v-if="puedeEditar" class="card" style="padding: 14px; margin-bottom: 14px; background: var(--bg-app);">
          <p style="margin: 0 0 8px; font-size: 13px; color: var(--text-muted);">
            Marcá las solicitudes que querés autorizar: las que no marques quedan sin autorizar.
          </p>
          <div class="toolbar__group" style="margin-bottom: 10px;">
            <button type="button" class="btn btn-secondary" style="height: 32px; font-size: 12px;" @click="aplicar(pedido.solicitudes, true)">Autorizar pedido completo</button>
            <button type="button" class="btn btn-secondary" style="height: 32px; font-size: 12px;" @click="aplicar(pedido.solicitudes.filter((s) => !esExcepcion(s)), true)">Autorizar solo regulares</button>
            <button type="button" class="btn btn-secondary" style="height: 32px; font-size: 12px;" @click="aplicar(pedido.solicitudes, false)">Desmarcar todas</button>
          </div>

          <fieldset style="border: 1px solid var(--border); border-radius: 6px; padding: 8px 12px; margin: 0; background: #fff;">
            <legend style="font-size: 12px; font-weight: 600; color: var(--text-secondary); padding: 0 4px;">Autorizar por grupo</legend>
            <div class="toolbar__group">
              <button v-for="c in comidasDelPedido" :key="c" type="button" class="btn" :class="grupoMarcado((s) => s.comida === c) ? 'btn-primary' : 'btn-secondary'" style="height: 28px; font-size: 12px; padding: 0 10px;" @click="alternarGrupo((s) => s.comida === c)">
                {{ COMIDA_LABEL[c] }}
              </button>
              <button type="button" class="btn" :class="grupoMarcado((s) => !esExcepcion(s)) ? 'btn-primary' : 'btn-secondary'" style="height: 28px; font-size: 12px; padding: 0 10px;" @click="alternarGrupo((s) => !esExcepcion(s))">
                Regulares
              </button>
              <button type="button" class="btn" :class="grupoMarcado(esExcepcion) ? 'btn-primary' : 'btn-secondary'" style="height: 28px; font-size: 12px; padding: 0 10px;" @click="alternarGrupo(esExcepcion)">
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
                <th v-if="puedeEditar" scope="col" style="width: 40px; text-align: center;">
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
              <tr v-for="s in pedido.solicitudes" :key="s.id" :style="s.id in borrador ? 'background: var(--accent-bg);' : ''">
                <td v-if="puedeEditar" style="text-align: center;">
                  <input type="checkbox" :checked="decision(s)" :aria-label="`Autorizar ${s.persona}`" @change="decidir(s, $event.target.checked)" />
                </td>
                <td><strong>{{ s.persona }}</strong></td>
                <td class="is-muted">{{ s.dni }}</td>
                <td>
                  {{ COMIDA_LABEL[s.comida] }}
                  <span v-if="s.entregada" class="badge badge--neutral" style="margin-left: 4px;">Entregada</span>
                </td>
                <td>{{ nombreMenu(s.menuId) }}</td>
                <td>
                  <span class="badge" :class="esExcepcion(s) ? 'badge--amber' : 'badge--neutral'">
                    {{ esExcepcion(s) ? 'Excepción' : 'Regular' }}
                  </span>
                </td>
                <td>
                  <!-- Muestra únicamente Autorizada o No autorizada -->
                  <span class="badge" :class="badgeDecision(s)">{{ textoDecision(s) }}</span>
                  <small v-if="s.id in borrador" style="display: block; color: var(--accent); font-weight: 600; font-size: 11px;">Cambio sin guardar</small>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <ul v-if="pedido.correcciones?.length" style="margin: 14px 0 0; padding-left: 20px; font-size: 12px; color: var(--text-muted);">
          <li v-for="(c, i) in pedido.correcciones" :key="i">Corregido por {{ c.usuario }} el {{ c.fecha }} a las {{ c.hora }}.</li>
        </ul>

        <!-- Formulario de Rechazo -->
        <div v-if="puedeRechazar" style="margin-top: 16px; border-top: 1px solid var(--border); padding-top: 14px;">
          <p v-if="!rechazando" style="font-size: 13px; color: var(--text-muted); margin: 0 0 8px;">
            Rechazar el pedido completo lo deja en estado «Rechazado» y ninguna de sus comidas queda autorizada.
          </p>
          <button v-if="!rechazando" type="button" class="btn btn-danger" @click="rechazando = true; confirmando = false">
            Rechazar pedido completo
          </button>
          <form v-else novalidate @submit.prevent="solicitarRechazar" class="form-group">
            <label for="motivo">Motivo del rechazo (obligatorio)</label>
            <textarea id="motivo" v-model="motivo" rows="3" class="form-control" style="width: 100%;" required />
            <p v-if="errorMotivo" style="color: var(--danger-fg); font-size: 12px; margin: 4px 0 0;">{{ errorMotivo }}</p>
            <div class="toolbar__group" style="margin-top: 10px;">
              <button type="submit" class="btn btn-danger" :disabled="enviando">Confirmar Rechazo</button>
              <button type="button" class="btn btn-secondary" @click="rechazando = false; errorMotivo = ''">Cancelar</button>
            </div>
          </form>
        </div>
      </div>

      <!-- Footer / Confirmación -->
      <footer v-if="puedeEditar && !rechazando" class="modal-footer">
        <div style="display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;">
          <span style="font-size: 13.5px;">
            Pedidas <strong>{{ resumen.pedidas }}</strong> · Quedarían autorizadas <strong>{{ resumen.autorizadas }}</strong>
          </span>
          <template v-if="!confirmando">
            <div class="toolbar__group">
              <button type="button" class="btn btn-primary" :disabled="!puedeConfirmar" @click="confirmando = true">
                {{ esCorreccion ? 'Revisar corrección' : 'Revisar y confirmar' }}
              </button>
              <button v-if="hayCambios" type="button" class="btn btn-secondary" @click="descartarCambios">Descartar cambios</button>
            </div>
          </template>
        </div>

        <div v-if="confirmando" style="margin-top: 14px; padding-top: 14px; border-top: 1px solid var(--border);">
          <table class="tabla-compacta" style="margin-bottom: 12px;">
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
          <div class="toolbar__group" style="justify-content: flex-end;">
            <button type="button" class="btn btn-primary" :disabled="enviando" @click="solicitarConfirmar">
              {{ esCorreccion ? 'Confirmar corrección' : 'Confirmar autorización' }}
            </button>
            <button type="button" class="btn btn-secondary" @click="confirmando = false">Volver a editar</button>
          </div>
        </div>
      </footer>
    </div>
  </div>
</template>

<style scoped>
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 100;
  padding: 16px;
}
.modal-footer {
  padding: 14px 20px;
  border-top: 1px solid var(--border);
  background: var(--bg-card);
  border-radius: 0 0 12px 12px;
}
.nota-solo-lectura {
  background: var(--neutral-bg);
  border-left: 4px solid var(--text-muted);
  padding: 8px 12px;
  border-radius: 4px;
  font-size: 13px;
  margin: 0 0 12px;
}
</style>
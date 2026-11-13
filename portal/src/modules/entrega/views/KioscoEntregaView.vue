<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../../../stores/auth'
import { useAvisosStore } from '../../../stores/avisos'
import { useAsyncAction } from '../../../shared/useAsyncAction'
import { notifyApiError } from '../../../shared/notifyApiError'
import { formatDate } from '../../../shared/formatDate'
import { entregaService } from '../services/entregaService'
import TecladoNumerico from '../components/TecladoNumerico.vue'

const router = useRouter()
const auth = useAuthStore()
const avisos = useAvisosStore()

function obtenerHoyIso() {
  const d = new Date()
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

const fechaHoy = ref(obtenerHoyIso())
const COMIDAS = ['desayuno', 'almuerzo', 'merienda', 'cena']
const comidaActual = ref('almuerzo')

const sinConexion = ref(false)
let healthInterval = null

let inactivityTimer = null
function reiniciarInactividad() {
  clearTimeout(inactivityTimer)
  inactivityTimer = setTimeout(() => {
    if (carrito.value.length > 0 || personasEncontradas.value.length > 0) {
      limpiarPantalla()
      avisos.info('Pantalla reiniciada por inactividad.')
    }
  }, 60000)
}

const modoBusqueda = ref('dni')
const inputDni = ref('')
const inputNombre = ref('')
const sectorSeleccionado = ref('')
const sectores = ref([])

const personasEncontradas = ref([])
const busquedaRealizada = ref(false)
const carrito = ref([])

const tipoResponsable = ref('incluido')
const responsableId = ref(null)
const terceroDni = ref('')
const terceroNombre = ref('')
const terceroApellido = ref('')
const mostrarConfirmacion = ref(false)

const modalActivo = ref(null)
const entregasTurno = ref([])
const resumenDia = ref([])

function detectarComidaPorHora() {
  const h = new Date().getHours()
  if (h < 10) return 'desayuno'
  if (h < 15) return 'almuerzo'
  if (h < 19) return 'merienda'
  return 'cena'
}

function agruparPorPersona(filas) {
  const mapa = new Map()
  for (const item of filas) {
    const p = item.persona
    if (!mapa.has(p.id)) {
      mapa.set(p.id, {
        persona: p,
        comidas: { desayuno: null, almuerzo: null, merienda: null, cena: null },
      })
    }
    const tipo = item.comida.tipo_comida?.toLowerCase()
    if (COMIDAS.includes(tipo)) {
      mapa.get(p.id).comidas[tipo] = {
        detalle_id: item.detalle_id,
        tipo_comida: tipo,
        tipo_menu: item.comida.tipo_menu,
        condicion: item.comida.condicion,
        entregado: item.entregado,
      }
    }
  }
  return Array.from(mapa.values())
}

const { run: ejecutarBusqueda, loading: buscando } = useAsyncAction(async () => {
  reiniciarInactividad()
  const params = { fecha: fechaHoy.value }

  if (modoBusqueda.value === 'dni') {
    if (!/^\d{7,8}$/.test(inputDni.value)) {
      avisos.advertencia('Ingresá un DNI válido de 7 u 8 dígitos.')
      return
    }
    params.dni = inputDni.value
  } else if (modoBusqueda.value === 'nombre') {
    if (inputNombre.value.trim().length < 2) {
      avisos.advertencia('Ingresá al menos 2 letras para buscar.')
      return
    }
    params.nombre = inputNombre.value.trim()
  } else if (modoBusqueda.value === 'sector') {
    if (!sectorSeleccionado.value) {
      avisos.advertencia('Seleccioná un sector.')
      return
    }
    params.sector = sectorSeleccionado.value
    params.solo_pendientes = true
  }

  try {
    const data = await entregaService.buscarComidasAutorizadas(params)
    personasEncontradas.value = agruparPorPersona(Array.isArray(data) ? data : [])
    busquedaRealizada.value = true
  } catch (e) {
    notifyApiError(e)
  }
})

function estaEnCarrito(detalleId) {
  return carrito.value.some((item) => item.detalle_id === detalleId)
}

const personasUnicasEnCarrito = computed(() => {
  const mapa = new Map()
  for (const item of carrito.value) {
    if (!mapa.has(item.persona_id)) {
      mapa.set(item.persona_id, {
        id: item.persona_id,
        nombre: item.persona_nombre,
        dni: item.persona_dni,
      })
    }
  }
  return Array.from(mapa.values())
})

const requiereResponsable = computed(() => personasUnicasEnCarrito.value.length > 1)

function toggleComidaCarrito(persona, comidaObj) {
  reiniciarInactividad()
  if (!comidaObj || comidaObj.entregado) return

  const idx = carrito.value.findIndex((i) => i.detalle_id === comidaObj.detalle_id)
  if (idx >= 0) {
    carrito.value.splice(idx, 1)
  } else {
    carrito.value.push({
      detalle_id: comidaObj.detalle_id,
      persona_id: persona.id,
      persona_nombre: persona.nombre_completo,
      persona_dni: persona.dni,
      tipo_comida: comidaObj.tipo_comida,
      tipo_menu: comidaObj.tipo_menu,
    })
  }

  const unicas = personasUnicasEnCarrito.value
  if (unicas.length === 1) {
    tipoResponsable.value = 'incluido'
    responsableId.value = unicas[0].id
  } else if (unicas.length > 1 && !unicas.some((u) => u.id === responsableId.value)) {
    responsableId.value = unicas[0].id
  }
}

function seleccionarTodasPendientesSector() {
  reiniciarInactividad()
  for (const grupo of personasEncontradas.value) {
    const c = grupo.comidas[comidaActual.value]
    if (c && !c.entregado && !estaEnCarrito(c.detalle_id)) {
      toggleComidaCarrito(grupo.persona, c)
    }
  }
}

function abrirResumenConfirmacion() {
  reiniciarInactividad()
  if (carrito.value.length === 0) {
    avisos.advertencia('Seleccioná al menos una comida pendiente para entregar.')
    return
  }
  if (requiereResponsable.value) {
    if (tipoResponsable.value === 'incluido' && !responsableId.value) {
      avisos.advertencia('Seleccioná quién retira las viandas.')
      return
    }
    if (tipoResponsable.value === 'tercero') {
      if (!/^\d{7,8}$/.test(terceroDni.value.trim())) {
        avisos.advertencia('El DNI del tercero debe tener 7 u 8 dígitos.')
        return
      }
      if (!terceroNombre.value.trim() || !terceroApellido.value.trim()) {
        avisos.advertencia('Completá nombre y apellido del responsable.')
        return
      }
    }
  }
  mostrarConfirmacion.value = true
}

const { run: confirmarEntrega, loading: confirmando } = useAsyncAction(async () => {
  const payload = {
    detalle_pedido_ids: carrito.value.map((i) => i.detalle_id),
  }

  if (tipoResponsable.value === 'incluido' && responsableId.value) {
    payload.responsable_id = responsableId.value
  } else if (tipoResponsable.value === 'tercero') {
    payload.responsable_tercero = {
      dni: terceroDni.value.trim(),
      nombre: terceroNombre.value.trim(),
      apellido: terceroApellido.value.trim(),
    }
  }

  try {
    await entregaService.registrarEntrega(payload)
    avisos.exito('Entrega registrada correctamente.')
    mostrarConfirmacion.value = false
    setTimeout(() => {
      limpiarPantalla()
    }, 1500)
  } catch (e) {
    notifyApiError(e, {
      onConflict: () => {
        mostrarConfirmacion.value = false
        ejecutarBusqueda()
      },
    })
  }
})

function limpiarPantalla() {
  inputDni.value = ''
  inputNombre.value = ''
  personasEncontradas.value = []
  busquedaRealizada.value = false
  carrito.value = []
  responsableId.value = null
  tipoResponsable.value = 'incluido'
  terceroDni.value = ''
  terceroNombre.value = ''
  terceroApellido.value = ''
  mostrarConfirmacion.value = false
}

const { run: abrirModalEntregas, loading: cargandoEntregas } = useAsyncAction(async () => {
  modalActivo.value = 'entregas'
  try {
    const res = await entregaService.listarEntregas({
      fecha: fechaHoy.value,
      tipo_comida: comidaActual.value,
    })
    entregasTurno.value = res?.data || []
  } catch (e) {
    notifyApiError(e)
  }
})

const { run: abrirModalResumen, loading: cargandoResumen } = useAsyncAction(async () => {
  modalActivo.value = 'resumen'
  try {
    const res = await entregaService.obtenerResumenDia(fechaHoy.value)
    resumenDia.value = res?.data?.reporte || []
  } catch (e) {
    notifyApiError(e)
  }
})

function cerrarSesion() {
  auth.clearSession()
  router.push({ name: 'login' })
}

async function chequearConexion() {
  try {
    await entregaService.verificarHealth()
    sinConexion.value = false
  } catch {
    sinConexion.value = true
  }
}

onMounted(async () => {
  comidaActual.value = detectarComidaPorHora()
  reiniciarInactividad()

  try {
    const resSectores = await entregaService.listarSectores()
    sectores.value = Array.isArray(resSectores) ? resSectores : resSectores?.data || []
  } catch {
    // Si falla sectores, no bloquea el kiosco por DNI
  }

  healthInterval = setInterval(chequearConexion, 30000)
})

onUnmounted(() => {
  clearTimeout(inactivityTimer)
  clearInterval(healthInterval)
})
</script>
<template>
  <div class="kiosco-layout" @click="reiniciarInactividad">
    <div v-if="sinConexion" class="banner-offline">
      ⚠️ Sin conexión con el servidor. Verificá la red antes de registrar entregas.
    </div>

    <header class="kiosco-header">
      <div class="header-izq">
        <span class="badge-fecha">📅 {{ formatDate(fechaHoy) }}</span>
        <div class="selector-turno">
          <label for="turno-select">Turno:</label>
          <select id="turno-select" v-model="comidaActual" class="select-turno">
            <option v-for="c in COMIDAS" :key="c" :value="c">
              {{ c.charAt(0).toUpperCase() + c.slice(1) }}
            </option>
          </select>
        </div>
      </div>

      <div class="header-der">
        <button type="button" class="btn-header" @click="abrirModalEntregas">
          📋 Entregas del turno
        </button>
        <button type="button" class="btn-header" @click="abrirModalResumen">
          📊 Totales del día
        </button>
        <button type="button" class="btn-header btn-salir" @click="cerrarSesion">
          Salir
        </button>
      </div>
    </header>

    <main class="kiosco-main">
      <section class="panel-busqueda">
        <div class="tabs-busqueda">
          <button
            type="button"
            :class="['tab-btn', { activo: modoBusqueda === 'dni' }]"
            @click="modoBusqueda = 'dni'; personasEncontradas = []; busquedaRealizada = false"
          >
            🔢 Por DNI
          </button>
          <button
            type="button"
            :class="['tab-btn', { activo: modoBusqueda === 'nombre' }]"
            @click="modoBusqueda = 'nombre'; personasEncontradas = []; busquedaRealizada = false"
          >
            👤 Nombre / Apellido
          </button>
          <button
            type="button"
            :class="['tab-btn', { activo: modoBusqueda === 'sector' }]"
            @click="modoBusqueda = 'sector'; personasEncontradas = []; busquedaRealizada = false"
          >
            🏥 Por Sector
          </button>
        </div>

        <div v-if="modoBusqueda === 'dni'" class="buscador-dni-box">
          <div class="display-dni">{{ inputDni || 'Ingresá DNI con el teclado' }}</div>
          <TecladoNumerico
            v-model="inputDni"
            :disabled="buscando"
            @buscar="ejecutarBusqueda"
          />
        </div>

        <div v-else-if="modoBusqueda === 'nombre'" class="buscador-inline">
          <input
            v-model="inputNombre"
            type="text"
            placeholder="Escribí nombre o apellido..."
            class="input-kiosco"
            @keyup.enter="ejecutarBusqueda"
          />
          <button type="button" class="btn-primario" :disabled="buscando" @click="ejecutarBusqueda">
            {{ buscando ? 'Buscando...' : 'Buscar' }}
          </button>
        </div>

        <div v-else-if="modoBusqueda === 'sector'" class="buscador-inline">
          <select v-model="sectorSeleccionado" class="input-kiosco">
            <option value="">-- Seleccioná un sector --</option>
            <option v-for="s in sectores" :key="s.id" :value="s.id">{{ s.nombre }}</option>
          </select>
          <button type="button" class="btn-primario" :disabled="buscando" @click="ejecutarBusqueda">
            {{ buscando ? 'Cargando...' : 'Listar pendientes' }}
          </button>
        </div>

        <div v-if="buscando" class="estado-vacio">Consultando autorizaciones...</div>

        <div v-else-if="busquedaRealizada && personasEncontradas.length === 0" class="estado-vacio">
          No se encontraron comidas autorizadas para esta búsqueda hoy.
        </div>

        <div v-else-if="personasEncontradas.length > 0" class="lista-resultados">
          <div v-if="modoBusqueda === 'sector'" class="barra-masiva">
            <span>{{ personasEncontradas.length }} persona(s) con viandas pendientes</span>
            <button type="button" class="btn-secundario-sm" @click="seleccionarTodasPendientesSector">
              Seleccionar todos ({{ comidaActual }})
            </button>
          </div>

          <article v-for="grupo in personasEncontradas" :key="grupo.persona.id" class="card-persona">
            <div class="persona-info">
              <strong>{{ grupo.persona.nombre_completo }}</strong>
              <span>DNI: {{ grupo.persona.dni }} · {{ grupo.persona.sector }}</span>
            </div>

            <div class="grid-comidas">
              <div
                v-for="c in COMIDAS"
                :key="c"
                :class="[
                  'chip-comida',
                  !grupo.comidas[c]
                    ? 'estado-no-autorizada'
                    : grupo.comidas[c].entregado
                      ? 'estado-entregada'
                      : estaEnCarrito(grupo.comidas[c].detalle_id)
                        ? 'estado-seleccionada'
                        : 'estado-pendiente',
                ]"
                @click="toggleComidaCarrito(grupo.persona, grupo.comidas[c])"
              >
                <div class="chip-titulo">
                  <span v-if="!grupo.comidas[c]">⛔</span>
                  <span v-else-if="grupo.comidas[c].entregado">✔️</span>
                  <span v-else-if="estaEnCarrito(grupo.comidas[c].detalle_id)">☑️</span>
                  <span v-else>🟢</span>
                  <strong>{{ c.toUpperCase() }}</strong>
                </div>

                <div v-if="!grupo.comidas[c]" class="chip-detalle">No autorizada</div>
                <template v-else>
                  <div class="chip-menu">Menú: {{ grupo.comidas[c].tipo_menu }}</div>
                  <div class="chip-detalle">
                    {{
                      grupo.comidas[c].entregado
                        ? 'Ya entregada'
                        : estaEnCarrito(grupo.comidas[c].detalle_id)
                          ? 'Seleccionada'
                          : 'Autorizada pendiente'
                    }}
                  </div>
                </template>
              </div>
            </div>
          </article>
        </div>
      </section>

      <aside class="panel-carrito">
        <div class="carrito-header">
          <h2>Retiro actual ({{ carrito.length }})</h2>
          <button v-if="carrito.length > 0" type="button" class="btn-link" @click="limpiarPantalla">
            Vaciar
          </button>
        </div>

        <div v-if="carrito.length === 0" class="carrito-vacio">
          Tocá las comidas en verde (<strong>Autorizada pendiente</strong>) para agregarlas al retiro.
        </div>

        <template v-else>
          <ul class="lista-carrito">
            <li v-for="item in carrito" :key="item.detalle_id" class="item-carrito">
              <div>
                <strong>{{ item.persona_nombre }}</strong>
                <div class="item-sub">
                  {{ item.tipo_comida.toUpperCase() }} · Menú {{ item.tipo_menu }}
                </div>
              </div>
              <button
                type="button"
                class="btn-quitar"
                @click="carrito = carrito.filter((x) => x.detalle_id !== item.detalle_id)"
              >
                ✕
              </button>
            </li>
          </ul>

          <div class="box-responsable">
            <h3>
              Responsable del retiro
              <span v-if="requiereResponsable" class="tag-obligatorio">Obligatorio</span>
            </h3>

            <div class="radio-grupo">
              <label>
                <input v-model="tipoResponsable" type="radio" value="incluido" />
                Persona incluida
              </label>
              <label>
                <input v-model="tipoResponsable" type="radio" value="tercero" />
                Otra persona (Tercero)
              </label>
            </div>

            <div v-if="tipoResponsable === 'incluido'">
              <select v-model="responsableId" class="input-kiosco">
                <option v-for="p in personasUnicasEnCarrito" :key="p.id" :value="p.id">
                  {{ p.nombre }} (DNI {{ p.dni }})
                </option>
              </select>
            </div>

            <div v-else class="form-tercero">
              <input v-model="terceroDni" type="text" maxlength="8" placeholder="DNI (7-8 números)" class="input-kiosco" />
              <input v-model="terceroNombre" type="text" placeholder="Nombre" class="input-kiosco" />
              <input v-model="terceroApellido" type="text" placeholder="Apellido" class="input-kiosco" />
            </div>
          </div>

          <button type="button" class="btn-confirmar-grande" @click="abrirResumenConfirmacion">
            Revisar y Confirmar Entrega
          </button>
        </template>
      </aside>
    </main>

    <div v-if="mostrarConfirmacion" class="modal-backdrop">
      <div class="modal-card">
        <h3>Confirmar entrega de viandas</h3>
        <p>Verificá el detalle antes de registrar:</p>
        <ul class="resumen-confirmacion">
          <li v-for="item in carrito" :key="item.detalle_id">
            <strong>{{ item.persona_nombre }}</strong> — {{ item.tipo_comida }} (Menú {{ item.tipo_menu }})
          </li>
        </ul>
        <p class="responsable-resumen">
          <strong>Retira:</strong>
          <span v-if="tipoResponsable === 'incluido'">
            {{ personasUnicasEnCarrito.find((p) => p.id === responsableId)?.nombre }}
          </span>
          <span v-else>
            {{ terceroNombre }} {{ terceroApellido }} (DNI {{ terceroDni }})
          </span>
        </p>

        <div class="modal-acciones">
          <button type="button" class="btn-secundario-sm" :disabled="confirmando" @click="mostrarConfirmacion = false">
            Volver
          </button>
          <button type="button" class="btn-primario" :disabled="confirmando" @click="confirmarEntrega">
            {{ confirmando ? 'Registrando...' : 'Confirmar entrega' }}
          </button>
        </div>
      </div>
    </div>

            
    <div v-if="modalActivo === 'entregas'" class="modal-backdrop">
      <div class="modal-card modal-ancho">
        <div class="modal-top">
          <h3>Entregas realizadas ({{ comidaActual }} - {{ formatDate(fechaHoy) }})</h3>
          <button type="button" class="btn-quitar" @click="modalActivo = null">✕</button>
        </div>
        <div v-if="cargandoEntregas">Cargando entregas...</div>
        <div v-else-if="entregasTurno.length === 0">No hay entregas registradas en este turno todavía.</div>
        <table v-else class="tabla-kiosco">
          <thead>
            <tr>
              <th>ID</th>
              <th>Hora</th>
              <th>Responsable</th>
              <th>Viandas entregadas</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="ent in entregasTurno" :key="ent.id">
              <td>#{{ ent.id }}</td>
              <td>{{ ent.entregado_en?.slice(11, 16) }} hs</td>
              <td>
                <span v-if="ent.responsable_tercero">
                  {{ ent.responsable_tercero.nombre }} {{ ent.responsable_tercero.apellido }} (DNI {{ ent.responsable_tercero.dni }})
                </span>
                <span v-else>Personal ID #{{ ent.responsable_id }}</span>
              </td>
              <td>{{ ent.detalles_pedido_ids?.length || 1 }} vianda(s)</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div v-if="modalActivo === 'resumen'" class="modal-backdrop">
      <div class="modal-card modal-ancho">
        <div class="modal-top">
          <h3>Totales del día ({{ formatDate(fechaHoy) }})</h3>
          <button type="button" class="btn-quitar" @click="modalActivo = null">✕</button>
        </div>
        <div v-if="cargandoResumen">Calculando totales...</div>
        <div v-else-if="resumenDia.length === 0">No hay datos autorizados para hoy.</div>
        <table v-else class="tabla-kiosco">
          <thead>
            <tr>
              <th>Comida</th>
              <th>Menú</th>
              <th>Autorizados</th>
              <th>Entregados</th>
              <th>Pendientes</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(fila, idx) in resumenDia" :key="idx">
              <td>{{ fila.comida }}</td>
              <td>{{ fila.menu }}</td>
              <td>{{ fila.total_autorizados }}</td>
              <td>{{ fila.total_entregados }}</td>
              <td>{{ fila.total_autorizados - fila.total_entregados }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<style scoped>
.kiosco-layout {
  min-height: 100vh;
  background: #f8fafc;
  color: #0f172a;
  display: flex;
  flex-direction: column;
}
.banner-offline {
  background: #dc2626;
  color: white;
  text-align: center;
  padding: 10px;
  font-weight: 600;
}
.kiosco-header {
  background: #0f766e;
  color: white;
  padding: 12px 20px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}
.header-izq,
.header-der {
  display: flex;
  align-items: center;
  gap: 12px;
}
.select-turno {
  padding: 6px 10px;
  border-radius: 6px;
  border: none;
  font-weight: 600;
}
.btn-header {
  background: #115e59;
  color: white;
  border: 1px solid #5eead4;
  padding: 8px 12px;
  border-radius: 8px;
  cursor: pointer;
  font-weight: 600;
}
.btn-salir {
  background: #991b1b;
  border-color: #991b1b;
}
.kiosco-main {
  display: grid;
  grid-template-columns: 1.4fr 1fr;
  gap: 20px;
  padding: 20px;
  flex: 1;
}
.panel-busqueda,
.panel-carrito {
  background: white;
  border-radius: 12px;
  padding: 18px;
  border: 1px solid #e2e8f0;
}
.tabs-busqueda {
  display: flex;
  gap: 8px;
  margin-bottom: 16px;
}
.tab-btn {
  flex: 1;
  padding: 12px;
  border: 1px solid #cbd5e1;
  background: #f1f5f9;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
}
.tab-btn.activo {
  background: #0f766e;
  color: white;
  border-color: #0f766e;
}
.buscador-dni-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}
.display-dni {
  width: 100%;
  max-width: 340px;
  padding: 14px;
  font-size: 1.4rem;
  font-weight: 700;
  text-align: center;
  background: #f1f5f9;
  border: 2px solid #cbd5e1;
  border-radius: 10px;
}
.buscador-inline {
  display: flex;
  gap: 10px;
}
.input-kiosco {
  flex: 1;
  padding: 12px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  font-size: 1rem;
  width: 100%;
}
.btn-primario {
  background: #0f766e;
  color: white;
  border: none;
  padding: 12px 18px;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
}
.btn-secundario-sm {
  background: #e2e8f0;
  color: #1e293b;
  border: none;
  padding: 8px 14px;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
}
.btn-link {
  background: transparent;
  border: none;
  color: #0f766e;
  font-weight: 600;
  cursor: pointer;
  text-decoration: underline;
}
.lista-resultados {
  margin-top: 18px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.barra-masiva {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #f0fdfa;
  padding: 10px 14px;
  border-radius: 8px;
}
.card-persona {
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 14px;
}
.persona-info {
  display: flex;
  justify-content: space-between;
  margin-bottom: 10px;
  flex-wrap: wrap;
}
.grid-comidas {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
}
.chip-comida {
  padding: 10px;
  border-radius: 8px;
  border: 2px solid transparent;
  font-size: 0.9rem;
}
.estado-pendiente {
  background: #dcfce7;
  border-color: #22c55e;
  color: #14532d;
  cursor: pointer;
}
.estado-seleccionada {
  background: #fef08a;
  border-color: #eab308;
  color: #713f12;
  cursor: pointer;
}
.estado-entregada {
  background: #e2e8f0;
  color: #475569;
  cursor: not-allowed;
}
.estado-no-autorizada {
  background: #fee2e2;
  color: #991b1b;
  opacity: 0.75;
  cursor: not-allowed;
}
.carrito-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #e2e8f0;
  padding-bottom: 10px;
  margin-bottom: 12px;
}
.lista-carrito {
  list-style: none;
  padding: 0;
  margin: 0 0 16px 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.item-carrito {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #f8fafc;
  padding: 10px;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
}
.box-responsable {
  background: #f1f5f9;
  padding: 12px;
  border-radius: 8px;
  margin-bottom: 14px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.tag-obligatorio {
  background: #fef08a;
  color: #854d0e;
  font-size: 0.75rem;
  padding: 2px 6px;
  border-radius: 4px;
  margin-left: 6px;
}
.radio-grupo {
  display: flex;
  gap: 16px;
}
.form-tercero {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.btn-confirmar-grande {
  width: 100%;
  padding: 16px;
  font-size: 1.15rem;
  font-weight: 700;
  background: #0f766e;
  color: white;
  border: none;
  border-radius: 10px;
  cursor: pointer;
}
.modal-backdrop {
  position: fixed;
  inset: 0;
  background: #0f172a99;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
  z-index: 50;
}
.modal-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  max-width: 480px;
  width: 100%;
}
.modal-ancho {
  max-width: 720px;
}
.modal-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}
.modal-acciones {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 16px;
}
.tabla-kiosco {
  width: 100%;
  border-collapse: collapse;
}
.tabla-kiosco th,
.tabla-kiosco td {
  border-bottom: 1px solid #e2e8f0;
  padding: 8px;
  text-align: left;
}
.btn-quitar {
  background: transparent;
  border: none;
  font-size: 1.1rem;
  cursor: pointer;
  color: #64748b;
}
.estado-vacio,
.carrito-vacio {
  text-align: center;
  color: #64748b;
  padding: 24px 12px;
}
</style>

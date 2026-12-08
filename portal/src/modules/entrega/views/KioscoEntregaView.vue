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
import { logout } from '../../../services/auth'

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
function obtenerHoraActual() {
  const d = new Date()
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  return `${hh}:${mm}`
}

const horaActual = ref(obtenerHoraActual())
let relojInterval = null

const COMIDAS = ['desayuno', 'almuerzo', 'merienda', 'cena']
const comidaActual = ref('almuerzo')
const turnoDelReloj = ref('almuerzo') // Para mostrar el turno según la hora actual, aunque no se use para filtrar

let configHorarios = null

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

function capitalizar(texto) {
  if (!texto) return ''
  return texto.charAt(0).toUpperCase() + texto.slice(1).toLowerCase()
}

const modoBusqueda = ref('dni')
const tipoRetiro = ref('individual') // 'individual' | 'grupal'

const erroresKiosco = ref({
  dni: '',
  nombre: '',
  sector: '',
  responsable: '',
  terceroDni: '',
  terceroNombre: '',
  terceroApellido: '',
})

function limpiarErrores() {
  erroresKiosco.value = {
    dni: '',
    nombre: '',
    sector: '',
    responsable: '',
    terceroDni: '',
    terceroNombre: '',
    terceroApellido: '',
  }
}

function cambiarTipoRetiro(nuevoTipo) {
  reiniciarInactividad()
  if (tipoRetiro.value === nuevoTipo) return
  limpiarPantalla()
  tipoRetiro.value = nuevoTipo
  modoBusqueda.value = nuevoTipo === 'grupal' ? 'sector' : 'dni'
}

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
const entregaIndividualPendiente = ref(null)

function abrirConfirmacionIndividual(persona, comidaObj) {
  reiniciarInactividad()
  if (!comidaObj || comidaObj.entregado) return
  if (comidaObj.tipo_comida !== turnoDelReloj.value) {
    avisos.advertencia(`Solo podés entregar viandas del turno actual (${capitalizar(turnoDelReloj.value)}).`)
    return
  }
  entregaIndividualPendiente.value = { persona, comida: comidaObj }
}

const modalActivo = ref(null)
const entregasTurno = ref([])
const resumenDia = ref([])
const filtroComidaResumen = ref('todas')
const filtroMenuResumen = ref('todos')

const menusDisponiblesResumen = computed(() => {
  const setMenus = new Set(resumenDia.value.map((f) => f.menu).filter(Boolean))
  return Array.from(setMenus)
})

const resumenDiaFiltrado = computed(() => {
  return resumenDia.value.filter((f) => {
    const okComida =
      filtroComidaResumen.value === 'todas' ||
      f.comida?.toLowerCase() === filtroComidaResumen.value
    const okMenu =
      filtroMenuResumen.value === 'todos' ||
      f.menu === filtroMenuResumen.value
    return okComida && okMenu
  })
})

function horaAMinutos(hhmm) {
  if (!hhmm || typeof hhmm !== 'string') return null
  const [h, m] = hhmm.split(':').map(Number)
  if (Number.isNaN(h) || Number.isNaN(m)) return null
  return h * 60 + m
}

function detectarComidaConConfig(configData) {
  const ahora = new Date()
  const minsActual = ahora.getHours() * 60 + ahora.getMinutes()
  const horarios = configData?.horarios_comidas || configData?.horarios || configData

  if (horarios && typeof horarios === 'object') {
    for (const comida of COMIDAS) {
      const rango = horarios[comida]
      if (!rango) continue
      const inicio = horaAMinutos(rango.inicio || rango.desde || horarios[`${comida}_inicio`])
      const fin = horaAMinutos(rango.fin || rango.hasta || horarios[`${comida}_fin`])

      if (inicio !== null && fin !== null) {
        if (inicio <= fin ? minsActual >= inicio && minsActual <= fin : minsActual >= inicio || minsActual <= fin) {
          return comida
        }
      }
    }
  }

  const h = ahora.getHours()
  if (h < 10) return 'desayuno'
  if (h < 15) return 'almuerzo'
  if (h < 19) return 'merienda'
  return 'cena'
}

function cambiarTurno(nuevoTurno) {
  reiniciarInactividad()
  if (comidaActual.value === nuevoTurno) return
  if (carrito.value.length > 0) {
    carrito.value = []
    responsableId.value = null
    avisos.info(`Se vació el retiro actual al cambiar al turno ${nuevoTurno}.`)
  }
  comidaActual.value = nuevoTurno
  if (busquedaRealizada.value) ejecutarBusqueda()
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
        sector_pedido: item.sector_pedido,
      }
    }
  }
  return Array.from(mapa.values())
}

const { run: ejecutarBusqueda, loading: buscando } = useAsyncAction(async () => {
  reiniciarInactividad()
  limpiarErrores()
  const params = {
    fecha: fechaHoy.value,
  }

  if (modoBusqueda.value === 'dni') {
    if (!/^\d{7,8}$/.test(inputDni.value)) {
      erroresKiosco.value.dni = 'Ingresá un DNI válido de 7 u 8 dígitos.'
      return
    }
    params.dni = inputDni.value
  } else if (modoBusqueda.value === 'nombre') {
    if (inputNombre.value.trim().length < 2) {
      erroresKiosco.value.nombre = 'Ingresá al menos 2 letras para buscar.'
      return
    }
    params.nombre = inputNombre.value.trim()
  } else if (modoBusqueda.value === 'sector') {
    if (!sectorSeleccionado.value) {
      erroresKiosco.value.sector = 'Seleccioná un sector de la lista.'
      return
    }
    params.sector = sectorSeleccionado.value
    params.tipo_comida = comidaActual.value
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
  
  if (comidaObj.tipo_comida !== turnoDelReloj.value) {
    avisos.advertencia(`Solo podés entregar viandas del turno actual (${capitalizar(turnoDelReloj.value)}).`)
    return
  }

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
  limpiarErrores()
  if (carrito.value.length === 0) {
    avisos.advertencia('Seleccioná al menos una comida pendiente para entregar.')
    return
  }
  if (requiereResponsable.value) {
    if (tipoResponsable.value === 'incluido' && !responsableId.value) {
      erroresKiosco.value.responsable = 'Seleccioná quién retira las viandas.'
      return
    }
    if (tipoResponsable.value === 'tercero') {
      let hayError = false
      if (!/^\d{7,8}$/.test(terceroDni.value.trim())) {
        erroresKiosco.value.terceroDni = 'El DNI debe tener 7 u 8 dígitos numéricos.'
        hayError = true
      }
      if (!terceroNombre.value.trim()) {
        erroresKiosco.value.terceroNombre = 'Ingresá el nombre del responsable.'
        hayError = true
      }
      if (!terceroApellido.value.trim()) {
        erroresKiosco.value.terceroApellido = 'Ingresá el apellido del responsable.'
        hayError = true
      }
      if (hayError) return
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
    if (e?.status === 409) {
      avisos.error(e.message || 'Una de las comidas seleccionadas ya fue entregada.')
      mostrarConfirmacion.value = false
      ejecutarBusqueda()
    } else {
      notifyApiError(e)
    }
  }
})

const { run: entregarIndividualDirecto, loading: entregandoDirecto } = useAsyncAction(async (persona, comidaObj) => {
  reiniciarInactividad()
  if (!comidaObj || comidaObj.entregado) return

  const payload = {
    detalle_pedido_ids: [comidaObj.detalle_id],
    responsable_id: persona.id,
  }

  try {
    await entregaService.registrarEntrega(payload)
    entregaIndividualPendiente.value = null
    avisos.exito(`Vianda entregada a ${persona.nombre_completo}.`)
    setTimeout(() => {
      limpiarPantalla()
    }, 1500)
  } catch (e) {
    entregaIndividualPendiente.value = null
    notifyApiError(e, {
      onConflict: () => ejecutarBusqueda(),
    })
  }
})

function pasarIndividualATercero() {
  if (!entregaIndividualPendiente.value) return
  const { persona, comida } = entregaIndividualPendiente.value
  entregaIndividualPendiente.value = null
  tipoRetiro.value = 'grupal'
  carrito.value = [{
    detalle_id: comida.detalle_id,
    persona_id: persona.id,
    persona_nombre: persona.nombre_completo,
    persona_dni: persona.dni,
    tipo_comida: comida.tipo_comida,
    tipo_menu: comida.tipo_menu,
  }]
  tipoResponsable.value = 'tercero'
  responsableId.value = null
}

function limpiarPantalla() {
  tipoRetiro.value = 'individual'
  inputDni.value = ''
  inputNombre.value = ''
  sectorSeleccionado.value = ''
  personasEncontradas.value = []
  busquedaRealizada.value = false
  carrito.value = []
  responsableId.value = null
  tipoResponsable.value = 'incluido'
  terceroDni.value = ''
  terceroNombre.value = ''
  terceroApellido.value = ''
  mostrarConfirmacion.value = false
  entregaIndividualPendiente.value = null
  limpiarErrores()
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
  filtroComidaResumen.value = 'todas'
  filtroMenuResumen.value = 'todos'
  try {
    const res = await entregaService.obtenerResumenDia(fechaHoy.value)
    resumenDia.value = res?.data?.reporte || []
  } catch (e) {
    notifyApiError(e)
  }
})

const nombreSectorBuscado = computed(() => {
  if (modoBusqueda.value !== 'sector' || !sectorSeleccionado.value) return null
  const encontrado = sectores.value.find(
    (s) => String(s.id) === String(sectorSeleccionado.value)
  )
  return encontrado ? encontrado.nombre : null
})

async function cerrarSesion() {
  await logout()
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
  reiniciarInactividad()

  try {
    const resConfig = await entregaService.obtenerConfiguracion()
    configHorarios = resConfig?.data || resConfig
  } catch {
    configHorarios = null
  }

  turnoDelReloj.value = detectarComidaConConfig(configHorarios)
  comidaActual.value = turnoDelReloj.value

  try {
    const resSectores = await entregaService.listarSectores()
    sectores.value = Array.isArray(resSectores) ? resSectores : resSectores?.data || []
  } catch {}

  healthInterval = setInterval(chequearConexion, 30000)

  relojInterval = setInterval(() => {
    horaActual.value = obtenerHoraActual()
    fechaHoy.value = obtenerHoyIso()
    turnoDelReloj.value = detectarComidaConConfig(configHorarios) // <-- Mantiene el turno real actualizado
  }, 1000)
})


onUnmounted(() => {
  clearTimeout(inactivityTimer)
  clearInterval(healthInterval)
  clearInterval(relojInterval)
})
</script>

<template>
  <div class="kiosco-layout" @click="reiniciarInactividad">
    <div v-if="sinConexion" class="banner-offline">
      ⚠️ Sin conexión con el servidor. Verificá la red antes de registrar entregas.
    </div>

    <header class="kiosco-header">
      <div class="header-izq">
        <div class="kiosco-brand">
          <strong>Sector Comedor</strong>
          <span>Entrega de Pedidos</span>
        </div>
        <div class="pills-turno">
          <button
            v-for="c in COMIDAS"
            :key="c"
            type="button"
            :class="['pill-turno', { activo: comidaActual === c }]"
            @click="cambiarTurno(c)"
          >
            {{ capitalizar(c) }}
          </button>
        </div>
      </div>

      <div class="header-der">
        <span class="badge-fecha">📅 {{ formatDate(fechaHoy) }} · 🕒 {{ horaActual }} hs</span>
        <button type="button" class="btn-header" @click="abrirModalEntregas">📋 Entregas del turno</button>
        <button type="button" class="btn-header" @click="abrirModalResumen">📊 Totales del día</button>
        <button type="button" class="btn-header btn-salir" @click="cerrarSesion">Salir</button>
      </div>
    </header>

    <main class="kiosco-main">
      <section class="panel-busqueda">
        <div class="selector-modo-retiro">
          <button
            type="button"
            :class="['btn-modo', { activo: tipoRetiro === 'individual' }]"
            @click="cambiarTipoRetiro('individual')"
          >
            👤 Persona individual
          </button>
          <button
            type="button"
            :class="['btn-modo', { activo: tipoRetiro === 'grupal' }]"
            @click="cambiarTipoRetiro('grupal')"
          >
            👥 Retiro múltiple / Grupo
          </button>
        </div>

        <div class="tabs-busqueda">
          <button
            type="button"
            :class="['tab-btn', { activo: modoBusqueda === 'dni' }]"
            @click="modoBusqueda = 'dni'; personasEncontradas = []; busquedaRealizada = false; limpiarErrores()"
          >
            🔢 Por DNI
          </button>
          <button
            type="button"
            :class="['tab-btn', { activo: modoBusqueda === 'nombre' }]"
            @click="modoBusqueda = 'nombre'; personasEncontradas = []; busquedaRealizada = false; limpiarErrores()"
          >
            👤 Nombre / Apellido
          </button>
          <button
            type="button"
            :class="['tab-btn', { activo: modoBusqueda === 'sector' }]"
            @click="modoBusqueda = 'sector'; personasEncontradas = []; busquedaRealizada = false; limpiarErrores()"
          >
            🏥 Por Sector
          </button>
        </div>

        <div v-if="modoBusqueda === 'dni'" class="buscador-dni-box">
          <div class="display-dni" :class="{ 'input-invalido': erroresKiosco.dni }">
            {{ inputDni || 'Ingresá DNI con el teclado' }}
          </div>
          <p v-if="erroresKiosco.dni" class="error-campo-kiosco" role="alert">{{ erroresKiosco.dni }}</p>
          <TecladoNumerico
            v-model="inputDni"
            :disabled="buscando"
            @update:model-value="erroresKiosco.dni = ''"
            @buscar="ejecutarBusqueda"
          />
        </div>

        <div v-else-if="modoBusqueda === 'nombre'" style="width: 100%;">
          <div class="buscador-inline">
            <input
              v-model="inputNombre"
              type="text"
              placeholder="Escribí nombre o apellido..."
              aria-label="Campo de búsqueda por nombre o apellido"
              class="input-kiosco"
              :class="{ 'input-invalido': erroresKiosco.nombre }"
              @input="erroresKiosco.nombre = ''"
              @keyup.enter="ejecutarBusqueda"
            />
            <button type="button" class="btn-primario" :disabled="buscando" @click="ejecutarBusqueda">
              {{ buscando ? 'Buscando...' : 'Buscar' }}
            </button>
          </div>
          <p v-if="erroresKiosco.nombre" class="error-campo-kiosco" role="alert">{{ erroresKiosco.nombre }}</p>
        </div>

        <div v-else-if="modoBusqueda === 'sector'" style="display: flex; flex-direction: column; gap: 10px;">
          <div class="grid-opciones-tactiles" role="group" aria-label="Seleccionar sector">
            <button
              v-for="s in sectores"
              :key="s.id"
              type="button"
              class="btn-opcion-tactil"
              :class="{ activo: sectorSeleccionado === s.id }"
              @click="sectorSeleccionado = s.id; erroresKiosco.sector = ''; ejecutarBusqueda()"
            >
              <span>{{ s.nombre }}</span>
              <span v-if="sectorSeleccionado === s.id">✓</span>
            </button>
          </div>
          <p v-if="erroresKiosco.sector" class="error-campo-kiosco" role="alert">{{ erroresKiosco.sector }}</p>
        </div>

        <div v-if="buscando" class="estado-vacio">Consultando autorizaciones...</div>

        <div v-else-if="busquedaRealizada && personasEncontradas.length === 0" class="estado-vacio">
          No se encontraron comidas autorizadas para la búsqueda ingresada en el turno <strong>{{ capitalizar(comidaActual) }}</strong>.
        </div>

        <div v-else-if="personasEncontradas.length > 0" class="lista-resultados">
          <div v-if="modoBusqueda === 'sector'" class="barra-masiva">
            <span>{{ personasEncontradas.length }} persona(s) con viandas pendientes</span>
            <button
              v-if="comidaActual === turnoDelReloj"
              type="button"
              class="btn-secundario-sm"
              @click="seleccionarTodasPendientesSector"
            >
              Seleccionar todos ({{ capitalizar(comidaActual) }})
            </button>
          </div>

          <article
            v-for="grupo in personasEncontradas"
            :key="grupo.persona.id"
            :class="[
              'card-persona-unica',
              !grupo.comidas[comidaActual]
                ? 'borde-no-autorizada'
                : grupo.comidas[comidaActual].entregado
                  ? 'borde-entregada'
                  : estaEnCarrito(grupo.comidas[comidaActual].detalle_id)
                    ? 'borde-seleccionada'
                    : 'borde-pendiente',
            ]"
            @click="tipoRetiro === 'grupal' ? toggleComidaCarrito(grupo.persona, grupo.comidas[comidaActual]) : abrirConfirmacionIndividual(grupo.persona, grupo.comidas[comidaActual])"
          >
            <div class="persona-datos">
              <strong>{{ grupo.persona.nombre_completo }}</strong>
              <span>
                <template v-if="grupo.comidas[comidaActual]?.sector_pedido || nombreSectorBuscado">
                  {{ grupo.comidas[comidaActual]?.sector_pedido || nombreSectorBuscado }}
                  <span
                    v-if="grupo.persona.sector !== (grupo.comidas[comidaActual]?.sector_pedido || nombreSectorBuscado)"
                    style="color: #64748b; font-size: 0.9em;"
                  >
                    (Origen: {{ grupo.persona.sector }})
                  </span>
                </template>
                <template v-else>
                  {{ grupo.persona.sector }}
                </template>
                · DNI {{ grupo.persona.dni }}
                <strong
                  v-if="['excepcion', 'excepción'].includes(grupo.comidas[comidaActual]?.condicion?.toLowerCase())"
                  style="color: #b45309; background: #fef3c7; padding: 2px 6px; border-radius: 4px; margin-left: 6px; font-size: 0.8em;"
                >
                  ⚠️ Excepción
                </strong>
              </span>
            </div>

            <div class="persona-badges">
              <span v-if="!grupo.comidas[comidaActual]" class="badge-estado estado-no-autorizada">
                ⛔ No autorizada
              </span>
              <template v-else>
                <span v-if="grupo.comidas[comidaActual].entregado" class="badge-estado estado-entregada">
                  ✔️ Ya entregada
                </span>
                <span v-else-if="estaEnCarrito(grupo.comidas[comidaActual].detalle_id)" class="badge-estado estado-seleccionada">
                  ☑️ Agregada al retiro
                </span>
                <span v-else class="badge-estado estado-pendiente">
                  ✓ Autorizado
                </span>
                <span class="badge-menu">{{ grupo.comidas[comidaActual].tipo_menu }}</span>
                <button
                  v-if="tipoRetiro === 'individual' && grupo.comidas[comidaActual] && !grupo.comidas[comidaActual].entregado && comidaActual === turnoDelReloj"
                  type="button"
                  class="btn-entregar-directo"
                  :disabled="entregandoDirecto"
                  @click.stop="abrirConfirmacionIndividual(grupo.persona, grupo.comidas[comidaActual])"
                >
                  ✓ Entregar vianda
                </button>
              </template>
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
          Tocá las comidas en verde (<strong>Autorizado</strong>) para agregarlas al retiro.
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
                <input v-model="tipoResponsable" type="radio" value="incluido" aria-label="Persona incluida" @change="limpiarErrores" />
                Persona incluida
              </label>
              <label>
                <input v-model="tipoResponsable" type="radio" value="tercero" aria-label="Otra persona (Tercero)" @change="limpiarErrores" />
                Otra persona (Tercero)
              </label>
            </div>

            <div v-if="tipoResponsable === 'incluido'">
              <div class="grid-opciones-tactiles" role="group" aria-label="Seleccionar responsable incluido">
                <button
                  v-for="p in personasUnicasEnCarrito"
                  :key="p.id"
                  type="button"
                  class="btn-opcion-tactil"
                  :class="{ activo: responsableId === p.id }"
                  @click="responsableId = p.id; erroresKiosco.responsable = ''"
                >
                  <span>{{ p.nombre }} (DNI {{ p.dni }})</span>
                  <span v-if="responsableId === p.id">✓</span>
                </button>
              </div>
              <p v-if="erroresKiosco.responsable" class="error-campo-kiosco" role="alert">{{ erroresKiosco.responsable }}</p>
            </div>

            <div v-else class="form-tercero">
              <div>
                <input
                  v-model="terceroDni"
                  type="text"
                  maxlength="8"
                  inputmode="numeric"
                  placeholder="DNI (7-8 números)"
                  aria-label="DNI del tercero"
                  class="input-kiosco"
                  :class="{ 'input-invalido': erroresKiosco.terceroDni }"
                  @input="erroresKiosco.terceroDni = ''"
                />
                <p v-if="erroresKiosco.terceroDni" class="error-campo-kiosco" role="alert">{{ erroresKiosco.terceroDni }}</p>
              </div>
              <div>
                <input
                  v-model="terceroNombre"
                  type="text"
                  placeholder="Nombre"
                  aria-label="Nombre del tercero"
                  class="input-kiosco"
                  :class="{ 'input-invalido': erroresKiosco.terceroNombre }"
                  @input="erroresKiosco.terceroNombre = ''"
                />
                <p v-if="erroresKiosco.terceroNombre" class="error-campo-kiosco" role="alert">{{ erroresKiosco.terceroNombre }}</p>
              </div>
              <div>
                <input
                  v-model="terceroApellido"
                  type="text"
                  placeholder="Apellido"
                  aria-label="Apellido del tercero"
                  class="input-kiosco"
                  :class="{ 'input-invalido': erroresKiosco.terceroApellido }"
                  @input="erroresKiosco.terceroApellido = ''"
                />
                <p v-if="erroresKiosco.terceroApellido" class="error-campo-kiosco" role="alert">{{ erroresKiosco.terceroApellido }}</p>
              </div>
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
            <strong>{{ item.persona_nombre }}</strong> — {{ capitalizar(item.tipo_comida) }} (Menú {{ item.tipo_menu }})
          </li>
        </ul>
        <p class="responsable-resumen">
          <strong>Retira: </strong>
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

    <div v-if="entregaIndividualPendiente" class="modal-backdrop">
      <div class="modal-card">
        <h3>Confirmar retiro individual</h3>
        <p>
          ¿Confirmás que <strong>{{ entregaIndividualPendiente.persona.nombre_completo }}</strong>
          (DNI {{ entregaIndividualPendiente.persona.dni }}) retira personalmente su
          <strong>{{ capitalizar(entregaIndividualPendiente.comida.tipo_comida) }}</strong>
          (Menú {{ entregaIndividualPendiente.comida.tipo_menu }})?
        </p>

        <div class="modal-acciones" style="flex-wrap: wrap;">
          <button
            type="button"
            class="btn-secundario-sm"
            :disabled="entregandoDirecto"
            @click="entregaIndividualPendiente = null"
          >
            Cancelar
          </button>
          <button
            type="button"
            class="btn-secundario-sm"
            :disabled="entregandoDirecto"
            @click="pasarIndividualATercero"
          >
            👤 Retira un tercero
          </button>
          <button
            type="button"
            class="btn-primario"
            :disabled="entregandoDirecto"
            @click="entregarIndividualDirecto(entregaIndividualPendiente.persona, entregaIndividualPendiente.comida)"
          >
            {{ entregandoDirecto ? 'Registrando...' : '✓ Sí, confirmar' }}
          </button>
        </div>
      </div>
    </div>

    <div v-if="modalActivo === 'entregas'" class="modal-backdrop">
      <div class="modal-card modal-ancho">
        <div class="modal-top">
          <h3>Entregas realizadas ({{ capitalizar(comidaActual) }} - {{ formatDate(fechaHoy) }})</h3>
          <button type="button" class="btn-quitar" @click="modalActivo = null">✕</button>
        </div>
        <div v-if="cargandoEntregas">Cargando entregas...</div>
        <div v-else-if="entregasTurno.length === 0">No hay entregas registradas en este turno todavía.</div>
        <table v-else class="tabla-kiosco">
          <thead>
            <tr>
              <th>ID</th>
              <th>Hora</th>
              <th>Responsable del retiro</th>
              <th>Personas / Viandas</th>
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
                <span v-else>
                  {{ ent.responsable_nombre_completo || `Personal ID #${ent.responsable_id}` }}
                </span>
              </td>
              <td>
                <span v-if="ent.personas && ent.personas.length > 0">
                  {{ ent.personas.join(', ') }} ({{ ent.personas.length }})
                </span>
                <span v-else>{{ ent.detalles_pedido_ids?.length || 1 }} vianda(s)</span>
              </td>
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

        <div class="filtros-resumen" style="flex-direction: column; gap: 10px;">
          <div class="pills-filtro-kiosco" role="group" aria-label="Filtrar por comida">
            <button
              type="button"
              class="btn-filtro-sm"
              :class="{ activo: filtroComidaResumen === 'todas' }"
              @click="filtroComidaResumen = 'todas'"
            >
              Todas las comidas
            </button>
            <button
              v-for="c in COMIDAS"
              :key="c"
              type="button"
              class="btn-filtro-sm"
              :class="{ activo: filtroComidaResumen === c }"
              @click="filtroComidaResumen = c"
            >
              {{ capitalizar(c) }}
            </button>
          </div>

          <div class="pills-filtro-kiosco" role="group" aria-label="Filtrar por menú">
            <button
              type="button"
              class="btn-filtro-sm"
              :class="{ activo: filtroMenuResumen === 'todos' }"
              @click="filtroMenuResumen = 'todos'"
            >
              Todos los menús
            </button>
            <button
              v-for="m in menusDisponiblesResumen"
              :key="m"
              type="button"
              class="btn-filtro-sm"
              :class="{ activo: filtroMenuResumen === m }"
              @click="filtroMenuResumen = m"
            >
              {{ m }}
            </button>
          </div>
        </div>

        <div v-if="cargandoResumen">Calculando totales...</div>
        <div v-else-if="resumenDiaFiltrado.length === 0">No hay datos autorizados para este filtro.</div>
        <div v-else class="tabla-scroll">
          <table class="tabla-kiosco">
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
              <tr v-for="(fila, idx) in resumenDiaFiltrado" :key="idx">
                <td>{{ capitalizar(fila.comida) }}</td>
                <td>{{ fila.menu }}</td>
                <td><strong>{{ fila.total_autorizados }}</strong></td>
                <td>{{ fila.total_entregados }}</td>
                <td>{{ fila.total_autorizados - fila.total_entregados }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped src="@/assets/kiosco.css"></style>

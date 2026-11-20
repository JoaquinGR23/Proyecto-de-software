/**
 * Exportación a CSV del módulo de Autorización.
 *
 * Servicio aparte (como reportesService): la respuesta no es JSON, así que el archivo se descarga
 * con un fetch propio en vez de apiFetch.
 */
import { useAuthStore } from '@/stores/auth'

/**
 * Descarga el CSV de personas autorizadas (GET /authorized-meals?formato=csv): una fila por persona
 * con apellido y nombre, DNI, sector, desayuno, almuerzo, merienda, cena y tipo de menú.
 * `filtros`: { fechaDesde, fechaHasta, sectorId, comida, menuId, condicion } (los vacíos no se envían).
 * Si la API responde un error lanza un Error con `status` y `message` (el formato de notifyApiError).
 *
 * Siempre trae comidas autorizadas, por eso no se manda `estado`. Filtros: rango (obligatorio), sector,
 * tipo de comida, tipo de menú y condición.
 */
export async function descargarComidasAutorizadasCsv(filtros) {
  const params = {
    formato: 'csv',
    fecha_desde: filtros.fechaDesde,
    fecha_hasta: filtros.fechaHasta,
    sector: filtros.sectorId,
    tipo_comida: filtros.comida,
    tipo_menu_id: filtros.menuId,
    condicion: filtros.condicion,
  }
  await descargarCsv('/authorized-meals', params, `personas_autorizadas_${filtros.fechaDesde}_a_${filtros.fechaHasta}.csv`)
}

/** Agrupamiento de la vista -> valor de `agrupar_por` del backend. */
const AGRUPAR_POR = { sector: 'sector', fecha: 'dia', comida: 'comida', menu: 'tipo_menu' }

/**
 * Descarga el CSV de totales (GET /summaries/authorizations?formato=csv): pedidas vs. autorizadas,
 * con diferencia y desglose regulares / excepciones / residentes, agrupado según la tabla de totales.
 * `filtros`: { fechaDesde, fechaHasta, sectorId, comida, menuId, condicion, estado } (los vacíos no se envían).
 * `agruparPor`: 'sector' | 'fecha' | 'comida' | 'menu' (los de la vista).
 * Solo lo pueden pedir el Servicio de Alimentación y el Administrador (403 para el resto).
 */
export async function descargarTotalesCsv(filtros, agruparPor) {
  const params = {
    formato: 'csv',
    fecha_desde: filtros.fechaDesde,
    fecha_hasta: filtros.fechaHasta,
    sector_id: filtros.sectorId,
    tipo_comida: filtros.comida,
    tipo_menu_id: filtros.menuId,
    condicion: filtros.condicion,
    estado: filtros.estado,
    agrupar_por: AGRUPAR_POR[agruparPor] ?? '',
    medidas: 'pedidas,autorizadas', // solo lo que muestra la tabla (sin diferencia ni desglose)
  }
  await descargarCsv('/summaries/authorizations', params, `totales_por_${agruparPor}_${filtros.fechaDesde}_a_${filtros.fechaHasta}.csv`)
}

/** GET `path` con los parámetros dados (los vacíos no se envían) y descarga la respuesta como archivo. */
async function descargarCsv(path, params, nombreArchivo) {
  const qs = new URLSearchParams()
  Object.entries(params).forEach(([clave, valor]) => {
    if (valor !== '' && valor !== null && valor !== undefined) qs.set(clave, String(valor))
  })

  const auth = useAuthStore()
  const base = String(import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '')

  let resp
  try {
    resp = await fetch(`${base}${path}?${qs}`, { headers: { Authorization: `Bearer ${auth.token}` } })
  } catch {
    throw Object.assign(new Error('No se pudo conectar con la API.'), { status: 0 })
  }
  if (resp.status === 401) auth.clearSession()
  if (!resp.ok) {
    let mensaje = 'No se pudo descargar el archivo CSV.'
    try {
      mensaje = (await resp.json())?.message || mensaje
    } catch {
      /* la respuesta de error no era JSON: se deja el mensaje general */
    }
    throw Object.assign(new Error(mensaje), { status: resp.status })
  }

  const blob = await resp.blob()
  const enlace = document.createElement('a')
  enlace.href = URL.createObjectURL(blob)
  enlace.download = nombreArchivo
  document.body.appendChild(enlace)
  enlace.click()
  enlace.remove()
  URL.revokeObjectURL(enlace.href)
}
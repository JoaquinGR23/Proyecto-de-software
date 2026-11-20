/**
 * Servicio de API del módulo de Reportes y estadísticas.
 *
 * Todos los totales los calcula el backend (GET /summaries/*): el portal no descarga el
 * detalle de un período para sumarlo. Usa apiFetch (@/services/api) para los JSON; el CSV
 * se descarga con un fetch propio porque la respuesta no es JSON.
 */
import { apiFetch } from '@/services/api'
import { useAuthStore } from '@/stores/auth'

/** Resúmenes disponibles (path bajo /summaries). */
export const RESUMEN_AUTORIZACIONES = 'authorizations' // pedidas vs. autorizadas
export const RESUMEN_ENTREGAS = 'deliveries' // autorizadas vs. entregadas

/**
 * Arma el query string de un resumen. Los filtros vacíos no se envían.
 * `filtros`: { fechaDesde, fechaHasta, sectorId, tipoComida, tipoMenuId, estado, condicion }
 * `agrupar`: criterio de agrupamiento (dia | semana | mes | sector | comida | tipo_menu) o ''.
 */
export function armarQuery(filtros, agrupar = '', extra = {}) {
  const params = {
    fecha_desde: filtros.fechaDesde,
    fecha_hasta: filtros.fechaHasta,
    sector_id: filtros.sectorId,
    tipo_comida: filtros.tipoComida,
    tipo_menu_id: filtros.tipoMenuId,
    estado: filtros.estado,
    condicion: filtros.condicion,
    agrupar_por: agrupar,
    ...extra,
  }
  const qs = new URLSearchParams()
  Object.entries(params).forEach(([clave, valor]) => {
    if (valor !== '' && valor !== null && valor !== undefined) qs.set(clave, String(valor))
  })
  return qs.toString()
}

/**
 * GET /summaries/{tipo}: devuelve { filtros, agrupar_por, data: [...], total_general: {...} }.
 * Cada fila de `data` trae las claves del agrupamiento (periodo, sector, tipo_comida,
 * tipo_menu) y las medidas (pedidas, autorizadas, entregadas, diferencia, regulares,
 * excepciones, residentes).
 */
export function obtenerResumen(tipo, filtros, agrupar = '') {
  return apiFetch(`/summaries/${tipo}?${armarQuery(filtros, agrupar)}`)
}

/** Máximo de registros por página que acepta la API. */
const POR_PAGINA = 25

/**
 * GET /sectors (todos, activos e inactivos: hay pedidos históricos de sectores dados de baja).
 * Recorre todas las páginas, porque la API limita cada una a 25 registros.
 */
export async function listarSectores() {
  const sectores = []
  let pagina = 1
  let totalPaginas = 1
  do {
    const resp = await apiFetch(`/sectors?estado=todos&per_page=${POR_PAGINA}&page=${pagina}`)
    sectores.push(...(resp?.data ?? []))
    totalPaginas = resp?.pagination?.total_pages ?? 1
    pagina++
  } while (pagina <= totalPaginas)
  return sectores.map((s) => ({ id: s.id, nombre: s.nombre }))
}

/** GET /menu-types: [{ id, nombre }] */
export async function listarTiposMenu() {
  const resp = await apiFetch('/menu-types')
  const lista = Array.isArray(resp) ? resp : (resp?.data ?? [])
  return lista.map((m) => ({ id: m.id, nombre: m.nombre }))
}

/**
 * Descarga el CSV de un resumen con los mismos filtros y agrupamiento que se ven en pantalla
 * (GET /summaries/{tipo}?formato=csv). Si la API responde un error lanza un Error con
 * `status` y `message` (el mismo formato que usa notifyApiError).
 */
export async function descargarCsv(tipo, filtros, agrupar = '') {
  const base = String(import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '')
  const token = useAuthStore().token
  const url = `${base}/summaries/${tipo}?${armarQuery(filtros, agrupar, { formato: 'csv' })}`

  let resp
  try {
    resp = await fetch(url, { headers: { Authorization: `Bearer ${token}` } })
  } catch {
    // Sin red o servidor caído: status 0 para que notifyApiError muestre el aviso de conexión
    throw Object.assign(new Error('No se pudo conectar con el servidor.'), { status: 0 })
  }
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
  const nombre = `resumen_${tipo === RESUMEN_ENTREGAS ? 'entregas' : 'autorizaciones'}_${filtros.fechaDesde}_a_${filtros.fechaHasta}.csv`
  const enlace = document.createElement('a')
  enlace.href = URL.createObjectURL(blob)
  enlace.download = nombre
  document.body.appendChild(enlace)
  enlace.click()
  enlace.remove()
  URL.revokeObjectURL(enlace.href)
}
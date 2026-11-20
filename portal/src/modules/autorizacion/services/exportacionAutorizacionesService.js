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
 * Parámetros confirmados: fecha_desde y fecha_hasta (obligatorios para el CSV), sector (id) y tipo_comida.
 * Siempre trae comidas autorizadas, por eso no se manda `estado`.
 * TODO: tipo_menu_id y condicion NO están confirmados; si el CSV no los soporta se ignoran
 * sin avisar (ver exportar_comidas_autorizadas_csv en exportacion_csv.py).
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
  const qs = new URLSearchParams()
  Object.entries(params).forEach(([clave, valor]) => {
    if (valor !== '' && valor !== null && valor !== undefined) qs.set(clave, String(valor))
  })

  const auth = useAuthStore()
  const base = String(import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '')

  let resp
  try {
    resp = await fetch(`${base}/authorized-meals?${qs}`, { headers: { Authorization: `Bearer ${auth.token}` } })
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
  enlace.download = `personas_autorizadas_${filtros.fechaDesde}_a_${filtros.fechaHasta}.csv`
  document.body.appendChild(enlace)
  enlace.click()
  enlace.remove()
  URL.revokeObjectURL(enlace.href)
}
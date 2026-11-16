/**
 * Servicio de API de los almuerzos de residentes.
 *
 * Usa apiFetch (@/services/api): agrega el token, arma la URL con VITE_API_URL y lanza
 * ApiError con `status`, `message` y, en los 400 de validación, `errors` (un objeto
 * campo -> mensaje). Los paths son relativos a VITE_API_URL (ya incluye /api/v1).
 */
import { apiFetch } from '@/services/api'

/**
 * POST /resident-lunches: genera el almuerzo de los residentes activos en el pedido del
 * sector "Residentes" de cada fecha del rango (queda autorizado, sin cupo).
 *
 * @param {Object} datos
 * @param {string} datos.fechaDesde  Primer día (YYYY-MM-DD), obligatorio.
 * @param {string} [datos.fechaHasta] Último día (YYYY-MM-DD). Si falta, se genera un solo día.
 * @param {number[]} [datos.excluirIds] Ids de residentes que NO deben recibir almuerzo.
 * @returns {Promise<{sector_id:number, fecha_desde:string, fecha_hasta:string, generados:number,
 *   omitidos:Array<{person_id:number, apellido:string, nombre:string, fecha:string, motivo:string}>}>}
 */
export async function generarAlmuerzosResidentes({ fechaDesde, fechaHasta, excluirIds = [] }) {
  const body = { fecha_desde: fechaDesde }
  if (fechaHasta) body.fecha_hasta = fechaHasta
  if (excluirIds.length) body.excluir_person_ids = excluirIds
  // La API responde { status: 'success', data: { ... } }: se devuelve solo el contenido de `data`
  const respuesta = await apiFetch('/resident-lunches', { method: 'POST', body })
  return respuesta?.data ?? respuesta
}
import { apiFetch } from '@/services/api'

export function listarPedidos({ fechaDesde, fechaHasta, tipoComida, estado, tipoMenuId, page } = {}) {
  const params = new URLSearchParams()
  if (fechaDesde) params.set('fecha_desde', fechaDesde)
  if (fechaHasta) params.set('fecha_hasta', fechaHasta)
  if (tipoComida) params.set('tipo_comida', tipoComida)
  if (estado) params.set('estado', estado)
  if (tipoMenuId) params.set('tipo_menu_id', tipoMenuId)
  if (page) params.set('page', page)
  const consulta = params.toString()
  return apiFetch(`/requests${consulta ? `?${consulta}` : ''}`)
}

export function obtenerPedido(id) {
  return apiFetch(`/requests/${id}`)
}


export function crearPedido(datos) {
  return apiFetch('/requests', { method: 'POST', body: datos })
}

// Residentes que ya tienen esas comidas en otro sector en las fechas de la carga
export function validarPedido(datos) {
  return apiFetch('/requests/validation', { method: 'POST', body: datos })
}

export function editarPedido(id, datos) {
  return apiFetch(`/requests/${id}`, { method: 'PUT', body: datos })
}

// Pedidos del sector dentro del rango, de cualquier estado: [{ fecha, id, estado }] por fecha
export async function pedidosDelRango(fechaDesde, fechaHasta) {
  const pedidos = []
  let page = 1
  let totalPaginas = 1
  do {
    const r = await listarPedidos({ fechaDesde, fechaHasta, page })
    r.data.forEach((p) => pedidos.push({ fecha: p.fecha, id: p.id, estado: p.estado }))
    totalPaginas = r.pagination.total_pages
    page++
  } while (page <= totalPaginas)
  return pedidos.sort((a, b) => a.fecha.localeCompare(b.fecha))
}

export function eliminarPedido(id) {
  return apiFetch(`/requests/${id}`, { method: 'DELETE' })
}

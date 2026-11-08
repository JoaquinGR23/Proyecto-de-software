import { apiFetch } from './api'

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


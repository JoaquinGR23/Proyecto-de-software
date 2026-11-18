import { apiFetch } from '@/services/api'

export function listarCupos({ page = 1, sectorId, tipoComida, sort = 'sector', order = 'asc' } = {}) {
  const params = new URLSearchParams()
  if (page) params.set('page', page)
  if (sectorId) params.set('sector_id', sectorId)
  if (tipoComida) params.set('tipo_comida', tipoComida)
  if (sort) params.set('sort', sort)
  if (order) params.set('order', order)
  const consulta = params.toString()
  return apiFetch(`/quotas${consulta ? `?${consulta}` : ''}`)
}

export function obtenerCupo(id) {
  return apiFetch(`/quotas/${id}`)
}

export function crearCupo(datos) {
  return apiFetch('/quotas', {
    method: 'POST',
    body: datos,
  })
}

export function editarCupo(id, datos) {
  return apiFetch(`/quotas/${id}`, {
    method: 'PUT',
    body: datos,
  })
}

export function listarSectores({ estado = 'activo' } = {}) {
  const params = new URLSearchParams({
    estado,
    per_page: '100',
  })
  return apiFetch(`/sectors?${params.toString()}`)
}

export function eliminarCupo(id) {
  return apiFetch(`/quotas/${id}`, {
    method: 'DELETE',
  })
}

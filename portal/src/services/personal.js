import { apiFetch } from './api'

export function listarPersonal({ nombre, dni, activo, tipoPersonal, page } = {}) {
  const params = new URLSearchParams()
  if (nombre) params.set('nombre', nombre)
  if (dni) params.set('dni', dni)
  if (activo) params.set('activo', activo)
  if (tipoPersonal) params.set('tipo_personal', tipoPersonal)
  if (page) params.set('page', page)
  const consulta = params.toString()
  return apiFetch(`/personal${consulta ? `?${consulta}` : ''}`)
}

export function listarTiposPersonal() {
  return apiFetch('/personal-types')
}

export function listarTiposMenu() {
  return apiFetch('/menu-types')
}

export function crearPersonal(datos) {
  return apiFetch('/personal', { method: 'POST', body: datos })
}

export function editarPersonal(id, datos) {
  return apiFetch(`/personal/${id}`, { method: 'PUT', body: datos })
}

export function eliminarPersonal(id) {
  return apiFetch(`/personal/${id}`, { method: 'DELETE' })
}

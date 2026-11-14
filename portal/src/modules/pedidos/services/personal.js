import { apiFetch } from '@/services/api'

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

// Id del tipo "Personal Fijo"
export async function idTipoPersonalFijo() {
  const tipos = await listarTiposPersonal()
  return tipos.find((t) => t.nombre === 'Personal Fijo')?.id ?? null
}

// Todo el personal activo de ese tipo (recorre las páginas). Devuelve también la cantidad por página configurada
export async function listarPersonalActivo(tipoPersonal) {
  const todos = []
  let porPagina = 10
  let page = 1
  let totalPaginas = 1
  do {
    const r = await listarPersonal({ activo: 'true', tipoPersonal, page })
    todos.push(...r.data)
    totalPaginas = r.pagination.total_pages
    porPagina = r.pagination.per_page
    page++
  } while (page <= totalPaginas)
  return { personas: todos, porPagina }
}

// Id del tipo "Residente"
export async function idTipoResidente() {
  const tipos = await listarTiposPersonal()
  return tipos.find((t) => t.nombre.toLowerCase().startsWith('residente'))?.id ?? null
}

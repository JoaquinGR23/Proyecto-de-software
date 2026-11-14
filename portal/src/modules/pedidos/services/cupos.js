import { apiFetch } from '@/services/api'

// Cupos del sector como { almuerzo: 5, cena: 4 }
export async function cuposDelSector() {
  const cupos = {}
  let page = 1
  let totalPaginas = 1
  do {
    const r = await apiFetch(`/quotas?page=${page}`)
    r.data.forEach((c) => {
      cupos[c.tipo_comida] = c.cantidad
    })
    totalPaginas = r.pagination.total_pages
    page++
  } while (page <= totalPaginas)
  return cupos
}

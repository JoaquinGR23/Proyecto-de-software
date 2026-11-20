import { apiFetch } from '@/services/api'

const MAX_PAGINAS = 100 

const lista = (data) => (Array.isArray(data) ? data : (data?.data ?? []))


async function traerTodas(path, query = {}) {
  const todas = []
  let pagina = 1
  let totalPaginas = 1
  let perPage = 10
  do {
    const qs = new URLSearchParams({ ...query, page: pagina }).toString()
    const resp = await apiFetch(`${path}?${qs}`)
    todas.push(...lista(resp))
    if (resp?.pagination?.per_page) perPage = resp.pagination.per_page
    totalPaginas = resp?.pagination?.total_pages ?? 1
    pagina++
  } while (pagina <= totalPaginas && pagina <= MAX_PAGINAS)
  return { items: todas, perPage }
}


const adaptarPedidoResumen = (raw) => ({
  id: raw.id,
  fecha: raw.fecha,
  estado: raw.estado,
  sectorId: raw.sector_id,
  totalesPedidos: raw.totales_pedidos ?? {},
  totalesAutorizados: raw.totales_autorizados ?? {},
})


function adaptarDetalle(raw) {
  const solicitudes = Object.entries(raw.comidas ?? {})
    .flatMap(([comida, detalles]) =>
      detalles.map((d) => ({
        id: d.detalle_id,
        personaId: d.persona_id,
        persona: `${d.apellido}, ${d.nombre}`,
        dni: d.dni,
        comida,
        menuId: d.tipo_menu_id,
        condicion: d.condicion,
        autorizada: Boolean(d.autorizado),
        entregada: Boolean(d.entregada),
      })),
    )
    .sort((a, b) => a.persona.localeCompare(b.persona))
  return {
    id: raw.id,
    fecha: raw.fecha,
    estado: raw.estado,
    sectorId: raw.sector_id,
    version: raw.updated_at, // marca de la última modificación: la API la pide de vuelta para detectar cambios (409)
    motivo: raw.motivo_rechazo ?? raw.motivo ?? '',
    solicitudes,
  }
}

/** Sector: la API devuelve { id, nombre, descripcion, estado }; la vista solo necesita id y nombre. */
const adaptarSector = (raw) => ({ id: raw.id, nombre: raw.nombre })

/** Tipo de menú: { id, nombre }. TODO: confirmar los campos de GET /menu-types. */
const adaptarTipoMenu = (raw) => ({ id: raw.id, nombre: raw.nombre })

/**
 * GET /authorization-dates devuelve las fechas del rango que tienen pedidos, con la cantidad por estado.
 * Se adapta a: { fecha, pendientes, autorizados, rechazados }
 */
const adaptarFecha = (raw) => ({
  fecha: raw.fecha,
  pendientes: raw.pendientes ?? 0,
  autorizados: raw.autorizados ?? 0,
  rechazados: raw.rechazados ?? 0,
})

export const api = {

  // GET /authorizations/{id}
  async obtenerPedido(id) {
    return adaptarDetalle(await apiFetch(`/authorizations/${id}`))
  },

  // PUT /authorizations/{id}: autorizar, o corregir una autorización ya hecha. La API responde 409 si cambió.
  // Espera `solicitudes`: una lista con TODAS las comidas del pedido ({ id, autorizado: true | false }).
  // Las que no se eligieron van con autorizado: false.
  async autorizar(id, { version, decisiones }) {
    await apiFetch(`/authorizations/${id}`, {
      method: 'PUT',
      body: { updated_at: version, solicitudes: decisiones.map((d) => ({ id: d.id, autorizado: d.autorizada })) },
    })
  },

  // POST /authorizations/{id}/reject: el motivo es obligatorio.
  async rechazar(id, { version, motivo }) {
    await apiFetch(`/authorizations/${id}/reject`, { 
      method: 'POST', 
      body: { updated_at: version, motivo_rechazo: motivo } 
    })
  },
  // GET /authorizations (todas las páginas del resultado). Los filtros los aplica el servidor,
  // así que solo se descargan los pedidos que hacen falta (por ejemplo, los del día o la semana elegidos).
  // Filtros: { fechaDesde, fechaHasta, sectorId, estado, comida, menuId, condicion } (todos opcionales).
  // Los totales de cada pedido (totales_pedidos / totales_autorizados) ya vienen filtrados
  // por comida, menú y condición.
  async listarPedidos(filtros = {}) {
    const query = {}
    if (filtros.fechaDesde) query.fecha_desde = filtros.fechaDesde
    if (filtros.fechaHasta) query.fecha_hasta = filtros.fechaHasta
    if (filtros.sectorId) query.sector_id = filtros.sectorId
    if (filtros.estado) query.estado = filtros.estado
    if (filtros.comida) query.tipo_comida = filtros.comida
    if (filtros.menuId) query.tipo_menu_id = filtros.menuId
    if (filtros.condicion) query.condicion = filtros.condicion
    const { items, perPage } = await traerTodas('/authorizations', query)
    return { items: items.map(adaptarPedidoResumen), perPage }
  },

  async listarTiposMenu() {
    const { items } = await traerTodas('/menu-types')
    return items.map(adaptarTipoMenu)
  },

  async listarSectores() {
    const { items } = await traerTodas('/sectors', { estado: 'activo' })
    return items.map(adaptarSector)
  },

  // GET /authorization-dates: días con pedidos (y cuántos hay pendientes, autorizados y rechazados),
  // para marcarlos en el calendario y navegar solo entre ellos.
  // `desde` y `hasta` (YYYY-MM-DD) son obligatorios: la API responde 400 si faltan o son inválidos.
  // `sectorId` y `estado` son opcionales.
  async listarFechas({ desde, hasta, sectorId, estado } = {}) {
    const query = { fecha_desde: desde, fecha_hasta: hasta }
    if (sectorId) query.sector_id = sectorId
    if (estado) query.estado = estado
    const qs = new URLSearchParams(query).toString()
    return lista(await apiFetch(`/authorization-dates?${qs}`)).map(adaptarFecha)
  },
async descargarComidasAutorizadasCsv({ desde, hasta, sectorId, comida, menuId, condicion, estado }) {
    const params = {
      formato: 'csv',
      fecha_desde: desde,
      fecha_hasta: hasta,
      sector: sectorId,
      tipo_comida: comida,
      tipo_menu_id: menuId,
      condicion,
      estado,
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
    enlace.download = `personas_autorizadas_${desde}_a_${hasta}.csv`
    document.body.appendChild(enlace)
    enlace.click()
    enlace.remove()
    URL.revokeObjectURL(enlace.href)
  },
}
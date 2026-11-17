/**
 * Servicio de API del módulo de Autorización.
 *
 * Usa apiFetch (./api): agrega el token, arma la URL con VITE_API_URL y lanza ApiError
 * con `status` (la vista busca `status === 409` para avisar que el pedido cambió).
 * Los paths son relativos a VITE_API_URL (sin el prefijo /api si ya está en esa variable).
 *
 * Los almuerzos de residentes (POST /resident-lunches) los implementa otra persona:
 * la vista solo tiene un botón sin acción.
 */
import { apiFetch } from '@/services/api'

const MAX_PAGINAS = 100 // tope de seguridad para no quedar en un bucle infinito

const lista = (data) => (Array.isArray(data) ? data : (data?.data ?? []))

/**
 * Los listados de la API vienen paginados: { data: [...], pagination: { page, total_pages, ... } }
 * (con un tamaño de página máximo de 25). Esta función recorre todas las páginas y devuelve
 * todos los elementos juntos.
 */
async function traerTodas(path, query = {}) {
  const todas = []
  let pagina = 1
  let totalPaginas = 1
  do {
    const qs = new URLSearchParams({ ...query, page: pagina }).toString()
    const resp = await apiFetch(`${path}?${qs}`)
    todas.push(...lista(resp))
    totalPaginas = resp?.pagination?.total_pages ?? 1
    pagina++
  } while (pagina <= totalPaginas && pagina <= MAX_PAGINAS)
  return todas
}

/**
 * GET /authorizations devuelve un RESUMEN por pedido (sin personas):
 *   { id, fecha, estado, sector_id, totales_pedidos: { comida: { menuId: cant } }, totales_autorizados: {...} }
 * Se adapta a: { id, fecha, estado, sectorId, totalesPedidos, totalesAutorizados }
 */
const adaptarPedidoResumen = (raw) => ({
  id: raw.id,
  fecha: raw.fecha,
  estado: raw.estado,
  sectorId: raw.sector_id,
  totalesPedidos: raw.totales_pedidos ?? {},
  totalesAutorizados: raw.totales_autorizados ?? {},
})

/**
 * GET /authorizations/{id} devuelve el detalle con las personas agrupadas por comida:
 *   { id, fecha, estado, sector_id, comidas: { comida: [{ detalle_id, persona_id, nombre, apellido, dni,
 *     tipo_menu_id, condicion, autorizado }] }, totales_pedidos, totales_autorizados }
 * Se adapta a una lista plana de solicitudes (una por persona y comida).
 *
 * Supuestos (confirmar con la API):
 *  - Cada solicitud solo puede estar autorizada (true) o no (false); lo que no se elige queda en false.
 *  - La versión del pedido es su `updated_at`: se manda de vuelta al autorizar o rechazar.
 *  - El detalle no trae `motivo` de rechazo, historial de correcciones ni si una comida
 *    ya se entregó: quedan vacíos / en false hasta que la API los incluya.
 */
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
    correcciones: raw.correcciones ?? [],
    solicitudes,
  }
}

/** Sector: la API devuelve { id, nombre, descripcion, estado }; la vista solo necesita id y nombre. */
const adaptarSector = (raw) => ({ id: raw.id, nombre: raw.nombre })

/** Tipo de menú: { id, nombre }. TODO: confirmar los campos de GET /menu-types. */
const adaptarTipoMenu = (raw) => ({ id: raw.id, nombre: raw.nombre })

/**
 * GET /authorization-dates devuelve las fechas del rango que tienen pedidos, con la cantidad por estado.
 * TODO: confirmar los nombres de los campos de la respuesta.
 * Se adapta a: { fecha, pendientes, autorizados, rechazados }
 */
const adaptarFecha = (raw) => ({
  fecha: raw.fecha,
  pendientes: raw.pendientes ?? 0,
  autorizados: raw.autorizados ?? 0,
  rechazados: raw.rechazados ?? 0,
})

export const api = {
  // GET /authorizations (todas las páginas). `filtros` se manda como query al servidor.
  // Solo se manda `condicion` (la API no la puede resolver con los totales). Los demás filtros
  // se aplican en la vista. TODO: confirmar el nombre y los valores del parámetro `condicion`,
  // y si se puede filtrar por fechas para no traer todos los pedidos.
  async listarPedidos(filtros = {}) {
    const query = {}
    if (filtros.condicion) query.condicion = filtros.condicion
    return (await traerTodas('/authorizations', query)).map(adaptarPedidoResumen)
  },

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

  // GET /menu-types (todas las páginas)
  async listarTiposMenu() {
    return (await traerTodas('/menu-types')).map(adaptarTipoMenu)
  },

  // GET /sectors?estado=activo (todas las páginas)
  async listarSectores() {
    return (await traerTodas('/sectors', { estado: 'activo' })).map(adaptarSector)
  },

  // GET /authorization-dates: días con pedidos (y cuántos hay pendientes, autorizados y rechazados),
  // para marcarlos en el calendario y navegar solo entre ellos.
  // `desde` y `hasta` (YYYY-MM-DD) son obligatorios: la API responde 400 si faltan o son inválidos.
  // `sectorId` y `estado` son opcionales.
  // TODO: confirmar el nombre de los parámetros (desde/hasta, sector_id, estado) y los valores de `estado`.
  async listarFechas({ desde, hasta, sectorId, estado } = {}) {
    const query = { fecha_desde: desde, fecha_hasta: hasta }
    if (sectorId) query.sector_id = sectorId
    if (estado) query.estado = estado
    const qs = new URLSearchParams(query).toString()
    return lista(await apiFetch(`/authorization-dates?${qs}`)).map(adaptarFecha)
  },
}
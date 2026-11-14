import { apiFetch } from '../../../services/api'

export const entregaService = {
  // Busca comidas autorizadas por fecha, dni, nombre o sector
  buscarComidasAutorizadas(params = {}) {
    const query = new URLSearchParams()
    if (params.fecha) query.append('fecha', params.fecha)
    if (params.dni) query.append('dni', params.dni)
    if (params.nombre) query.append('nombre', params.nombre)
    if (params.sector) query.append('sector', params.sector)
    if (params.tipo_comida) query.append('tipo_comida', params.tipo_comida)
    if (params.solo_pendientes) query.append('solo_pendientes', 'true')

    return apiFetch(`/authorized-meals?${query.toString()}`)
  },

  // Consulta las comidas de una persona puntual en una fecha
  obtenerComidasPersona(personId, fecha) {
    const query = fecha ? `?fecha=${fecha}` : ''
    return apiFetch(`/authorized-meals/${personId}${query}`)
  },

  // Registra una entrega simple o múltiple
  registrarEntrega(payload) {
    return apiFetch('/deliveries', {
      method: 'POST',
      body: payload,
    })
  },

  // Lista las entregas realizadas en el turno/día
  listarEntregas(params = {}) {
    const query = new URLSearchParams()
    if (params.fecha) query.append('fecha', params.fecha)
    if (params.tipo_comida) query.append('tipo_comida', params.tipo_comida)
    if (params.page) query.append('page', params.page)
    return apiFetch(`/deliveries?${query.toString()}`)
  },

  // Obtiene totales autorizados vs entregados por comida y menú
  obtenerResumenDia(fecha, tipoComida = '') {
    const query = new URLSearchParams()
    if (fecha) query.append('fecha', fecha)
    if (tipoComida) query.append('tipo_comida', tipoComida)
    return apiFetch(`/deliveries/summary?${query.toString()}`)
  },

  // Lista sectores activos para el filtro de retiro por sector
  listarSectores() {
    return apiFetch('/sectors')
  },

  // Obtiene horarios de comidas configurados
  obtenerConfiguracion() {
    return apiFetch('/configuration')
  },

  // Verifica estado de conexión con la API (con fallback si /health aún no existe)
  async verificarHealth() {
    try {
      return await apiFetch('/health')
    } catch {
      return await apiFetch('/sectors')
    }
  },

}

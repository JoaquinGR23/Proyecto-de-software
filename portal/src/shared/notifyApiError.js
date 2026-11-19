import { useAvisosStore } from '../stores/avisos'
import { useConfigStore } from '../stores/config'

const ID_SIN_CONEXION = 'error-sin-conexion'
const DURACION_REINTENTO = 15000
let conReintento = 0 // cuándo se mostró por última vez el aviso con botón "Reintentar"

export function notifyApiError(err, opciones = {}) {
  const avisos = useAvisosStore()
  const config = useConfigStore()
  const status = err?.status

  // 400 con errors por campo se maneja en el formulario, si no hay errors se toast
  if (status === 400) {
    if (!err?.errors) {
      avisos.error(err?.message || 'Solicitud inválida')
    }
    return
  }

  if (status === 401) {
    // ya manejado en apiFetch
    return
  }

  if (status === 403) {
    avisos.error('No tiene permisos para realizar esta operación.')
    return
  }

  if (status === 404) {
    avisos.error('El recurso no existe o fue eliminado.')
    return
  }

  if (status === 409) {
    avisos.error(err?.message || 'Conflicto al procesar la solicitud.')
    if (typeof opciones.onConflict === 'function') {
      opciones.onConflict()
    }
    return
  }

  if (status === 503) {
    if (err?.maintenance || config.mantenimientoActiva) {
      return
    }
    avisos.advertencia(err?.message || 'Servicio en mantenimiento.')
    return
  }

  if (status === 0 || status >= 500) {
    const mensaje = err?.message || 'Error del servidor. Intente nuevamente.'
    // Un solo aviso aunque fallen varios pedidos a la vez (mismo id). El reintento lo decide
    // la persona con el botón: nunca se repite solo.
    if (typeof opciones.onRetry === 'function') {
      conReintento = Date.now()
      avisos.error(mensaje, {
        id: ID_SIN_CONEXION,
        duration: DURACION_REINTENTO,
        action: { label: 'Reintentar', onClick: () => opciones.onRetry() },
      })
    } else if (Date.now() - conReintento > DURACION_REINTENTO) {
      // Si ya se muestra el aviso con botón, uno sin botón no lo reemplaza
      avisos.error(mensaje, { id: ID_SIN_CONEXION })
    }
    return
  }
}

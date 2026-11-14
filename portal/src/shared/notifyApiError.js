import { useAvisosStore } from '../stores/avisos'
import { useConfigStore } from '../stores/config'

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
    avisos.error(err?.message || 'Error del servidor. Intente nuevamente.')
    if (typeof opciones.onRetry === 'function') {
      avisos.info('Reintentar...')
      opciones.onRetry()
    }
    return
  }
}

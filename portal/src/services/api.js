import { useAuthStore } from "../stores/auth"
import { useConfigStore } from "../stores/config"

const API_URL = import.meta.env.VITE_API_URL?.replace(/\/+$/, '')

if (!API_URL) {
    throw new Error ('Falta definir VITE_API_URL en el .env del portal')
}

export class ApiError extends Error {
    constructor(status, message, errors) {
        super(message)
        this.status = status
        this.errors = errors // detalle por campo que informa la API, si lo hay
    }
}

/**
 * @param {string} path
 * @param {{ method?: string, body?: any, token?: string | null, handle401?: boolean }} [opciones]
 */
export async function apiFetch(path, {method = 'GET', body, token, handle401 = true } = {}) {
    const auth = useAuthStore()
    const config = useConfigStore()

    const options = {method, headers: {}}
    const useToken = token ?? auth.token
    if (useToken) options.headers.Authorization = `Bearer ${useToken}`
    
    if (body !== undefined) {
       options.headers['Content-Type'] = 'application/json'
       options.body = JSON.stringify(body) 
    }

    let response
    try {
        response = await fetch(`${API_URL}${path}`, options)
    } catch {
        throw new ApiError(0, 'No se pudo conectar con la API.')
    }

    if (response.status == 401) {
        if (handle401) {
            auth.clearSession()
            import('../router').then(({ default: router }) => {
              const current = router.currentRoute.value
              if (current.name !== 'login') {
                const redirectPath = window.location.pathname + window.location.search
                router.replace({ name: 'login', query: { redirect: redirectPath } })
              }
            })
        }
    }

    if (!response.ok) {
        const data = await response.json().catch(() => ({}))
        if (response.status === 503 && path !== '/configuration') {
          if (config.mantenimientoActiva) {
            throw new ApiError(503, data.message ?? 'Servicio en mantenimiento.', data.errors)
          }
          try {
            const cfgResp = await fetch(`${API_URL}/configuration`)
            if (cfgResp.ok) {
              const cfg = await cfgResp.json()
              config.set(cfg)
              if (cfg.sitio_deshabilitado) {
                config.mantenimientoActiva = true
                throw Object.assign(new ApiError(503, data.message ?? 'Servicio en mantenimiento.', data.errors), { maintenance: true })
              }
            }
          } catch {}
        }
        throw new ApiError(response.status, data.message ?? 'Error inesperado', data.errors)
    }

    return response.status == 204 ? null : response.json()
}



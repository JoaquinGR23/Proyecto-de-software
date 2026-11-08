import { useAuthStore } from "../stores/auth"


const API_URL = import.meta.env.VITE_API_URL?.replace(/\/+$/, '')

if (!API_URL) {
    throw new Error ('Falta definir VITE_API_URL en el .env del portal')
}

export class ApiError extends Error {
    constructor(status, message) {
        super(message)
        this.status = status
    }
}

export async function apiFetch(path, {method = 'GET', body } = {}) {
    const auth = useAuthStore()

    const options = {method, headers: {}}
    if (auth.token) options.headers.Authorization = `Bearer ${auth.token}`
    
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
        auth.clearSession()
        // Redirigir al login sin importación estática para evitar ciclo
        import('../router').then(({ default: router }) => {
          router.replace({ name: 'login', query: { redirect: window.location.pathname } })
        })
    }

    if (!response.ok) {
        const data = await response.json().catch(() => ({}))
        throw new ApiError(response.status, data.message ?? 'Error inesperado')
    }

    return response.status == 204 ? null : response.json()
}
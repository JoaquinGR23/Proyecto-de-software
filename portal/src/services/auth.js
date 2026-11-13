import { useAuthStore } from "../stores/auth";
import { apiFetch, ApiError } from "./api";

export async function login(email, password) {
    const data = await apiFetch('/auth/login', {
        method: 'POST',
        body: {email, password},
        handle401: false
    })

    const auth = useAuthStore()
    // Obtener usuario antes de persistir la sesión
    const user = await apiFetch('/auth/me', {
        method: 'GET',
        token: data.token,
        handle401: false
    })
    const rol = user?.rol
    const rolesPermitidos = ['Jefe de Servicio', 'Servicio de Alimentación', 'Sector Comedor']
    if (!rol || !rolesPermitidos.includes(rol)) {
        throw new ApiError(403, 'Los administradores deben ingresar desde la aplicación de administración.')
    }

    auth.setSession(data.token, user)
}

export async function logout() {
    const auth = useAuthStore()
    try {
        await apiFetch('/auth/logout', { method: 'POST' })
    } catch {
        // aunque la API falle, cerramos la sesión local
    }
    auth.clearSession()
}

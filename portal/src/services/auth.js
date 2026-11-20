import { useAuthStore } from "../stores/auth";
import { apiFetch, ApiError } from "./api";

export async function login(email, password) {
    const data = await apiFetch('/auth/login', {
        method: 'POST',
        body: {email, password},
        handle401: false
    })
    await completarLogin(data.token)
}

export async function loginConGoogle(idToken) {
    const data = await apiFetch('/auth/google', {
        method: 'POST',
        body: { id_token: idToken },
        handle401: false
    })
    await completarLogin(data.token)
}

export async function completarLogin(token) {
    const auth = useAuthStore()
    const user = await apiFetch('/auth/me', {
        method: 'GET',
        token,
        handle401: false
    })
    const rol = user?.rol
    const rolesPermitidos = ['Jefe de Servicio', 'Servicio de Alimentación', 'Sector Comedor']
    if (!rol || !rolesPermitidos.includes(rol)) {
        throw new ApiError(403, 'Los administradores deben ingresar desde la aplicación de administración.')
    }

    auth.setSession(token, user)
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

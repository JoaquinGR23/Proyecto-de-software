import { useAuthStore } from "../stores/auth";
import { apiFetch } from "./api";

export async function login(email, password) {
    const data = await apiFetch('/auth/login', {
        method: 'POST',
        body: {email, password}
    })

    const auth =useAuthStore()
    auth.setSession(data.token,null)
    auth.setSession(data.token, await apiFetch('/auth/me'))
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

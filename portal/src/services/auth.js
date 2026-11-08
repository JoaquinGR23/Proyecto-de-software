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

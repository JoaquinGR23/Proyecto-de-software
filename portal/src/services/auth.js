import { useAuthStore } from "../stores/auth";
import { apiFetch } from "./api";

export async function login(email, password) {
    const data = await apiFetch('/auth/login', {
        method: 'POST',
        body: {email, password}
    })

    useAuthStore().setSession(data.access_token, data.user)
}
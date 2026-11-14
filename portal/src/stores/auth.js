import { computed, ref} from 'vue'
import { defineStore } from 'pinia'
import { readToken, writeToken, clearToken } from './storage'

// Mapa de ruta inicial por rol (home como respaldo hasta que existan pantallas específicas)
export const initialRouteByRole = {
  'Jefe de Servicio': 'home',
  'Servicio de Alimentación': 'home',
  'Sector Comedor': 'kiosco',
}

export const useAuthStore = defineStore('auth', () => {
    const token = ref(readToken())
    const user = ref(null)

    const isAuthenticated = computed(() => !!token.value)

    function setSession(newToken, newUser = null) {
        token.value = newToken
        user.value = newUser
        if (newToken) {
            writeToken(newToken)
        } else {
            clearToken()
        }
    }

    function clearSession() {
        token.value = null
        user.value = null
        clearToken()
    }

    return { token, user, isAuthenticated, setSession, clearSession}
})

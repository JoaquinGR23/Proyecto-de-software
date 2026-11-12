import { computed, ref} from 'vue'
import { defineStore } from 'pinia'
import { readToken, writeToken, clearToken } from './storage'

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

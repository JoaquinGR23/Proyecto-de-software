import { computed, ref} from 'vue'
import { defineStore } from 'pinia'

export const useAuthStore = defineStore('auth', () => {
    const token = ref(null)
    const user = ref(null)

    const isAuthenticated = computed(() => token.value !== null)

    function setSession(newToken, newUSer) {
        token.value= newToken
        user.value=newUSer
    }

    function clearSession() {
        token.value = null
        user.value = null
    }

    return { token, user, isAuthenticated, setSession, clearSession}
})
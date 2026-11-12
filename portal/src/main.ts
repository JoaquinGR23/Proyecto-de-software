import './assets/styles.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'
import { useAuthStore } from './stores/auth'
import { apiFetch } from './services/api'

async function hydrate() {
  const pinia = createPinia()
  const app = createApp(App)
  app.use(pinia)

  const auth = useAuthStore(pinia)
  if (auth.token) {
    try {
      const user = await apiFetch('/auth/me', { handle401: false })
      auth.setSession(auth.token, user)
    } catch (e) {
      const err = e as any
      if (err?.status === 401 || err?.status === 403) {
        auth.clearSession()
      }
      // 503 o red: mantener token
    }
  }

  app.use(router)
  app.mount('#app')
}

hydrate()

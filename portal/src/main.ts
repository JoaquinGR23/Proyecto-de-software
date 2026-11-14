import './assets/styles.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'
import { useAuthStore } from './stores/auth'
import { useConfigStore } from './stores/config'
import { apiFetch } from './services/api'

async function hydrate() {
  const pinia = createPinia()
  const app = createApp(App)
  app.use(pinia)

  const config = useConfigStore(pinia)
  const auth = useAuthStore(pinia)

  try {
    const cfg = await apiFetch('/configuration', { token: null, handle401: false })
    config.set(cfg)
    if (cfg.sitio_deshabilitado) {
      config.mantenimientoActiva = true
    } else {
      config.mantenimientoActiva = false
      if (auth.token) {
        try {
          const user = await apiFetch('/auth/me', { handle401: false })
          auth.setSession(auth.token, user)
        } catch (e) {
          const err = e as any
          if (err?.status === 401 || err?.status === 403) {
            auth.clearSession()
          }
        }
      }
    }
  } catch {
    // configuración no disponible: dejar estado por defecto y continuar
    // el layout mostrará error de carga si hace falta
  }

  app.use(router)
  app.mount('#app')
}

hydrate()

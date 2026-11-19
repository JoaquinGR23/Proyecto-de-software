<script setup lang="ts">
import { RouterView } from 'vue-router'
import { Toaster } from 'vue-sonner'
import 'vue-sonner/style.css'
import { useConfigStore } from './stores/config'
import { useAuthStore } from './stores/auth'
import { watch, onUnmounted, onMounted } from 'vue'
import { apiFetch } from './services/api'
import MantenimientoView from './views/MantenimientoView.vue'

const config = useConfigStore()
const auth = useAuthStore()
let pollTimer: ReturnType<typeof setInterval> | null = null

async function cargarConfiguracionInicial() {
  try {
    const cfg = await apiFetch('/configuration', { token: null, handle401: false })
    config.set(cfg)
    config.mantenimientoActiva = !!cfg?.sitio_deshabilitado
  } catch {}
}

onMounted(() => {
  cargarConfiguracionInicial()
})

async function rehidratarUsuario() {
  if (!auth.token || auth.user) return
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

watch(() => config.mantenimientoActiva, (active) => {
  if (active) {
    pollTimer = setInterval(async () => {
      try {
        const cfg = await apiFetch('/configuration', { token: null, handle401: false })
        config.set(cfg)
        if (!cfg.sitio_deshabilitado) {
          config.mantenimientoActiva = false
          await rehidratarUsuario()
        }
      } catch {}
    }, 30_000)
  } else {
    if (pollTimer) { clearInterval(pollTimer); pollTimer = null }
    // si el mantenimiento acaba fuera del intervalo, rehidratar
    if (auth.token && !auth.user) {
      rehidratarUsuario()
    }
  }
}, { immediate: true })

onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
})
</script>

<template>
  <MantenimientoView v-if="config.mantenimientoActiva" />
  <RouterView />
  <Toaster position="bottom-right" rich-colors close-button />
</template>

<style scoped>
/* Estilos base limpios */
</style>

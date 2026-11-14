import { ref } from 'vue'
import { defineStore } from 'pinia'

export const useConfigStore = defineStore('config', () => {
  const sitio_deshabilitado = ref(false)
  const mensaje_mantenimiento = ref('')
  const mantenimientoActiva = ref(false)
  let pollTimer = null

  function set(cfg) {
    sitio_deshabilitado.value = !!cfg?.sitio_deshabilitado
    mensaje_mantenimiento.value = cfg?.mensaje_mantenimiento || ''
  }

  function startPolling(fetchFn) {
    stopPolling()
    pollTimer = setInterval(async () => {
      try {
        const cfg = await fetchFn()
        set(cfg)
        if (!sitio_deshabilitado.value) {
          mantenimientoActiva.value = false
          stopPolling()
        } else {
          mantenimientoActiva.value = true
        }
      } catch {}
    }, 30_000)
  }

  function stopPolling() {
    if (pollTimer) { clearInterval(pollTimer); pollTimer = null }
  }

  return { sitio_deshabilitado, mensaje_mantenimiento, mantenimientoActiva, set, startPolling, stopPolling }
})

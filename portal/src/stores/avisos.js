import { defineStore } from 'pinia'
import { toast } from 'vue-sonner'

// API de avisos de la app. Por dentro usa vue-sonner, así que cambiar de librería se hace acá
export const useAvisosStore = defineStore('avisos', () => {
  const info = (texto) => toast.info(texto)
  const exito = (texto) => toast.success(texto)
  const advertencia = (texto) => toast.warning(texto)
  const error = (texto) => toast.error(texto, { duration: 8000 })

  return { info, exito, advertencia, error }
})

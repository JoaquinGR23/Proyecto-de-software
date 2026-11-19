import { defineStore } from 'pinia'
import { toast } from 'vue-sonner'

// API de avisos de la app. Por dentro usa vue-sonner, así que cambiar de librería se hace acá
export const useAvisosStore = defineStore('avisos', () => {
  const info = (texto) => toast.info(texto)
  const exito = (texto) => toast.success(texto)
  const advertencia = (texto) => toast.warning(texto)
  // opciones: lo que acepta vue-sonner, por ejemplo { action: { label, onClick } } para un botón en el aviso
  const error = (texto, opciones = {}) => toast.error(texto, { duration: 8000, ...opciones })

  return { info, exito, advertencia, error }
})

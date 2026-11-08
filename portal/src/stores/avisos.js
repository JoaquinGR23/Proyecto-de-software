import { ref } from 'vue'
import { defineStore } from 'pinia'

let contador = 0

export const useAvisosStore = defineStore('avisos', () => {
  const avisos = ref([])

  function quitar(id) {
    avisos.value = avisos.value.filter((a) => a.id !== id)
  }

  // tipo: 'info' | 'exito' | 'advertencia' | 'error'
  function mostrar(tipo, texto) {
    const id = ++contador
    avisos.value.push({ id, tipo, texto })
    setTimeout(() => quitar(id), tipo === 'error' ? 8000 : 4000)
  }

  const info = (texto) => mostrar('info', texto)
  const exito = (texto) => mostrar('exito', texto)
  const advertencia = (texto) => mostrar('advertencia', texto)
  const error = (texto) => mostrar('error', texto)

  return { avisos, quitar, info, exito, advertencia, error }
})

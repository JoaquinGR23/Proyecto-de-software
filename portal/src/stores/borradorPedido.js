import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

const COMIDAS = ['desayuno', 'almuerzo', 'merienda', 'cena']
const seleccionVacia = () => ({ desayuno: [], almuerzo: [], merienda: [], cena: [] })

// Pedido "en construcción": lo comparten la pantalla de armado y la del resumen
export const useBorradorPedidoStore = defineStore('borradorPedido', () => {
  const fecha = ref('')
  const periodicidad = ref('diaria')
  // ids tildados por comida, en el orden en que se marcaron
  const seleccion = ref(seleccionVacia())
  // datos para mostrar en el resumen: { id: { nombre, apellido, tipo_menu } }
  const personas = ref({})

  const hayPersonas = computed(() => COMIDAS.some((c) => seleccion.value[c].length > 0))

  function registrarPersonas(lista) {
    lista.forEach((p) => {
      personas.value[p.id] = p
    })
  }

  function limpiar() {
    fecha.value = ''
    periodicidad.value = 'diaria'
    seleccion.value = seleccionVacia()
    personas.value = {}
  }

  return { fecha, periodicidad, seleccion, personas, hayPersonas, registrarPersonas, limpiar }
})

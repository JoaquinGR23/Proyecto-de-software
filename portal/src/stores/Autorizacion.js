import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '../services/Autorizacionapi'

/**
 * Store del módulo de Autorización.
 * `pedidos` es el listado resumido (con totales pedidos y autorizados por comida y menú).
 * El detalle con las personas se pide aparte (obtenerPedido) al abrir un pedido.
 * Los errores (incluido el 409) se propagan a la vista, que decide qué mostrar.
 */
export const useAutorizacionStore = defineStore('autorizacion', () => {
  const pedidos = ref([])
  const sectores = ref([]) // [{ id, nombre }]
  const tiposMenu = ref([]) // [{ id, nombre }]
  const cargando = ref(true)
  let filtrosServidor = {} // filtros que se mandan a la API (hoy: condicion)

  async function cargarPedidos(filtros = filtrosServidor) {
    filtrosServidor = filtros
    pedidos.value = await api.listarPedidos(filtros)
  }
  async function cargarTodo(filtros = {}) {
    cargando.value = true
    try {
      ;[, sectores.value, tiposMenu.value] = await Promise.all([
        cargarPedidos(filtros),
        api.listarSectores(),
        api.listarTiposMenu(),
      ])
    } finally {
      cargando.value = false
    }
  }
  const obtenerPedido = (id) => api.obtenerPedido(id)

  // Después de autorizar o rechazar se vuelve a pedir el listado: los totales los calcula el servidor.
  async function autorizar(id, payload) {
    await api.autorizar(id, payload)
    await cargarPedidos()
  }
  async function rechazar(id, payload) {
    await api.rechazar(id, payload)
    await cargarPedidos()
  }

  return { pedidos, sectores, tiposMenu, cargando, cargarPedidos, cargarTodo, obtenerPedido, autorizar, rechazar }
})
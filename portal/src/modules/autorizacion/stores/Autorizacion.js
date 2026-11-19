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
  const perPage = ref(10)
  const sectores = ref([])
  const tiposMenu = ref([])
  const cargando = ref(true)
  let filtrosServidor = {}

  async function cargarPedidos(filtros = filtrosServidor) {
    filtrosServidor = filtros
    const res = await api.listarPedidos(filtros)
    pedidos.value = res.items
    perPage.value = res.perPage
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
  return { pedidos, perPage, sectores, tiposMenu, cargando, cargarPedidos, cargarTodo, obtenerPedido, autorizar, rechazar }
})
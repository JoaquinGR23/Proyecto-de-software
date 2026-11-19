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
  const pedidos = ref([]) // pedidos de la tabla y las tarjetas (con todos los filtros)
  const pedidosGrupos = ref([]) // pedidos de los totales agrupados (sin el filtro de la dimensión agrupada)
  const perPage = ref(10)
  const sectores = ref([])
  const tiposMenu = ref([])
  const cargando = ref(true)
  let ultimosFiltros = { tabla: {}, grupos: {} } // se recuerdan para recargar después de autorizar o rechazar
  let ultimaPeticion = 0

  /**
   * Pide al servidor los pedidos con los filtros dados: { tabla, grupos }.
   * Si los dos conjuntos de filtros son iguales se hace una sola consulta y se reutiliza.
   */
  async function cargarPedidos(filtros = ultimosFiltros) {
    ultimosFiltros = filtros
    const peticion = ++ultimaPeticion
    const iguales = JSON.stringify(filtros.tabla) === JSON.stringify(filtros.grupos)
    const [resTabla, resGrupos] = await Promise.all([
      api.listarPedidos(filtros.tabla),
      iguales ? null : api.listarPedidos(filtros.grupos),
    ])
    if (peticion !== ultimaPeticion) return // llegó una respuesta vieja: se ignora
    pedidos.value = resTabla.items
    perPage.value = resTabla.perPage
    pedidosGrupos.value = resGrupos ? resGrupos.items : resTabla.items
  }
  async function cargarTodo(filtros = ultimosFiltros) {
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
  return { pedidos, pedidosGrupos, perPage, sectores, tiposMenu, cargando, cargarPedidos, cargarTodo, obtenerPedido, autorizar, rechazar }
})
// Rutas del módulo pedidos (Jefe de Servicio)
import PersonalView from './views/PersonalView.vue'
import PedidosView from './views/PedidosView.vue'
import NuevoPedidoView from './views/NuevoPedidoView.vue'
import ResumenPedidoView from './views/ResumenPedidoView.vue'
import PedidoConfirmadoView from './views/PedidoConfirmadoView.vue'

export const pedidosRoutes = [
  {
    path: 'personal',
    name: 'personal',
    component: PersonalView,
    meta: { title: 'Personal', menu: 'Personal', roles: ['Jefe de Servicio'] },
  },
  {
    path: 'pedidos',
    name: 'pedidos',
    component: PedidosView,
    meta: { title: 'Mis pedidos', menu: 'Pedidos', roles: ['Jefe de Servicio'] },
  },
  {
    path: 'pedidos/nuevo',
    name: 'pedido-nuevo',
    component: NuevoPedidoView,
    meta: { title: 'Nuevo pedido', roles: ['Jefe de Servicio'] },
  },
  {
    path: 'pedidos/:id/editar',
    name: 'pedido-editar',
    component: NuevoPedidoView,
    meta: { title: 'Editar pedido', roles: ['Jefe de Servicio'] },
  },
  {
    path: 'pedidos/nuevo/resumen',
    name: 'pedido-resumen',
    component: ResumenPedidoView,
    meta: { title: 'Resumen del pedido', roles: ['Jefe de Servicio'] },
  },
  {
    path: 'pedidos/:id/confirmado',
    name: 'pedido-confirmado',
    component: PedidoConfirmadoView,
    meta: { title: 'Pedido confirmado', roles: ['Jefe de Servicio'] },
  },
]

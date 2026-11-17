// Rutas del módulo autorizacion
import AutorizacionView from './views/AutorizacionView.vue'
import AutorizacionDetallaView from './views/AutorizacionDetalleView.vue'
import AlmuerzosResidentesView from './views/AlmuerzosResidentesView.vue'

export const autorizacionRoutes = [
  {
    path: 'autorizaciones',
    name: 'autorizaciones',
    component: AutorizacionView,
    meta: { title: 'Autorización de Pedidos', menu: 'Autorizaciones', roles: ['Servicio de Alimentación'] },
  },
  {
    path: 'autorizaciones/:id',
    name: 'autorizacion-detalle',
    component: AutorizacionDetallaView,
    meta: { title: 'Detalle de Autorización', roles: ['Servicio de Alimentación'] },
  },
  // Generación de almuerzos de residentes (POST /resident-lunches)
  {
    path: 'almuerzos-residentes',
    name: 'almuerzos-residentes',
    component: AlmuerzosResidentesView,
    meta: {
      title: 'Almuerzos de residentes',
      menu: 'Almuerzos de residentes',
      roles: ['Servicio de Alimentación'],
    },
  },
]
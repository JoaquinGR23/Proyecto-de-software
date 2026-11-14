// Rutas del módulo entrega
import KioscoEntregaView from './views/KioscoEntregaView.vue'

export const entregaRoutes = [
  {
    path: '/kiosco',
    name: 'kiosco',
    component: KioscoEntregaView,
    meta: { title: 'Comedor', roles: ['Sector Comedor'] },
  },
]


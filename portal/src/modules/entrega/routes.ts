// Rutas del módulo entrega
import KioscoEntregaView from './views/KioscoEntregaView.vue'

export const entregaRoutes = [
  {
    path: '/kiosco',
    name: 'kiosco',
    component: KioscoEntregaView,
    meta: { title: 'Modo Kiosco - Comedor', roles: ['Sector Comedor'] },
  },
]


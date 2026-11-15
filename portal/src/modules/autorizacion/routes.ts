// Rutas del módulo autorizacion
import AutorizacionView from './views/AutorizacionView.vue'
import AutorizacionDetallaView from './views/AutorizacionDetalleView.vue'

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
              meta: { roles: ['Servicio de Alimentación'] },
            },
]


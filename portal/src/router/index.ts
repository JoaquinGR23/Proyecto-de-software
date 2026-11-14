import { createRouter, createWebHistory } from 'vue-router'
import AppLayout from '../components/AppLayout.vue'
import HomeView from '../views/HomeView.vue'
import LoginView from '../views/LoginView.vue'
import AutorizacionView from '../views/AutorizacionView.vue'
import AutorizacionDetallaView from '../views/AutorizacionDetalleView.vue'
import AccessDenied from '../views/AccessDenied.vue'
import PersonalView from '../views/PersonalView.vue'
import PedidosView from '../views/PedidosView.vue'
import NuevoPedidoView from '../views/NuevoPedidoView.vue'
import ResumenPedidoView from '../views/ResumenPedidoView.vue'
import { useAuthStore } from '../stores/auth'
import { pedidosRoutes } from '../modules/pedidos/routes.ts'
import { autorizacionRoutes } from '../modules/autorizacion/routes.ts'
import { entregaRoutes } from '../modules/entrega/routes.ts'
import { reportesRoutes } from '../modules/reportes/routes.ts'

const TODOS = ['Jefe de Servicio', 'Servicio de Alimentación', 'Sector Comedor']

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/login', name: 'login', component: LoginView },
    { path: '/acceso-denegado', name: 'acceso-denegado', component: AccessDenied },
    ...entregaRoutes,
    {
      path: '/',
      component: AppLayout,
      children: [
        {
          path: '',
          name: 'home',
          component: HomeView,
          meta: { title: 'Inicio', menu: 'Inicio', roles: TODOS },
        },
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
        ...pedidosRoutes,
        ...autorizacionRoutes,
        ...reportesRoutes,
      ],
    },
  ],
})

function isInternalPath(path: string) {
  return typeof path === 'string' && path.startsWith('/') && !path.startsWith('//')
}

router.beforeEach((to) => {
  const auth = useAuthStore()
  const isAuth = !!auth.token
  const userRole = (auth.user as any)?.rol

  if (!isAuth && to.name !== 'login') {
    const redirect = isInternalPath(to.fullPath) ? to.fullPath : undefined
    return { name: 'login', query: redirect ? { redirect } : {} }
  }

  // Si ya está logueado e intenta ir a /login o cae en /home siendo Sector Comedor, lo mandamos directo al kiosco
  if (isAuth && (to.name === 'login' || (to.name === 'home' && userRole === 'Sector Comedor'))) {
    if (userRole === 'Sector Comedor') {
      // Asegurate de que este 'path' o 'name' coincida con tu src/modules/entrega/routes.ts
      return { path: entregaRoutes[0]?.path || '/kiosco' }
    }
    return { name: 'home' }
  }

  const requiredRoles = to.meta?.roles as string[] | undefined
  if (requiredRoles && userRole && !requiredRoles.includes(userRole)) {
    return { name: 'acceso-denegado' }
  }

  return true
})

export default router

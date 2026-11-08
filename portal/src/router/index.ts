import { createRouter, createWebHistory } from 'vue-router'
import AppLayout from '../components/AppLayout.vue'
import HomeView from '../views/HomeView.vue'
import LoginView from '../views/LoginView.vue'
import PersonalView from '../views/PersonalView.vue'
import PedidosView from '../views/PedidosView.vue'
import NuevoPedidoView from '../views/NuevoPedidoView.vue'
import ResumenPedidoView from '../views/ResumenPedidoView.vue'
import { useAuthStore } from '../stores/auth'

const TODOS = ['Jefe de Servicio', 'Servicio de Alimentación', 'Sector Comedor']

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/login', name: 'login', component: LoginView },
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
          path: 'pedidos/nuevo/resumen',
          name: 'pedido-resumen',
          component: ResumenPedidoView,
          meta: { title: 'Resumen del pedido', roles: ['Jefe de Servicio'] },
        },
      ],
    },
  ],
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.name !== 'login' && !auth.isAuthenticated) return { name: 'login' }
  if (to.name === 'login' && auth.isAuthenticated) return { name: 'home' }
})

export default router

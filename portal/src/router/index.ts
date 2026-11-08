import { createRouter, createWebHistory } from 'vue-router'
import AppLayout from '../components/AppLayout.vue'
import HomeView from '../views/HomeView.vue'
import LoginView from '../views/LoginView.vue'
import AutorizacionView from '../views/AutorizacionView.vue'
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
          path: 'autorizaciones',
          name: 'autorizaciones',
          component: AutorizacionView,
          meta: { title: 'Autorización de Pedidos', menu: 'Autorizaciones', roles: TODOS },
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

import { createRouter, createWebHistory } from 'vue-router'
import AppLayout from '../components/AppLayout.vue'
import HomeView from '../views/HomeView.vue'
import LoginView from '../views/LoginView.vue'
import AccessDenied from '../views/AccessDenied.vue'
import { useAuthStore } from '../stores/auth'

const TODOS = ['Jefe de Servicio', 'Servicio de Alimentación', 'Sector Comedor']

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/login', name: 'login', component: LoginView },
    { path: '/acceso-denegado', name: 'acceso-denegado', component: AccessDenied },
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

  if (isAuth && to.name === 'login') {
    return { name: 'home' }
  }

  const requiredRoles = to.meta?.roles as string[] | undefined
  if (requiredRoles && userRole && !requiredRoles.includes(userRole)) {
    return { name: 'acceso-denegado' }
  }

  return true
})

export default router

import type { RouteRecordRaw } from 'vue-router'

export const cuposRoutes: RouteRecordRaw[] = [
  {
    path: '/cupos',
    name: 'cupos',
    component: () => import('./views/ListadoCuposView.vue'),
    meta: {
        title: 'Cupos',
        roles: ['Servicio de Alimentación'],
        menu: 'Cupos',
    },
  },
  {
    path: '/cupos/nuevo',
    name: 'cupo-nuevo',
    component: () => import('./views/FormularioCupoView.vue'),
    meta: {
        title: 'Cupos',
        roles: ['Servicio de Alimentación'],
    },
  },
  {
    path: '/cupos/:id/editar',
    name: 'cupo-editar',
    component: () => import('./views/FormularioCupoView.vue'),
    meta: {
        title: 'Cupos',
        roles: ['Servicio de Alimentación'],
    },
  },
]

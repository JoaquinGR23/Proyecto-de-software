import ReportesView from './views/ReportesView.vue'

/**
 * Rutas del módulo de Reportes y estadísticas (cuelgan del AppLayout en router/index.ts).
 * Solo el Servicio de Alimentación puede acceder.
 */
export const reportesRoutes = [
  {
    path: 'reportes',
    name: 'reportes',
    component: ReportesView,
    meta: {
      title: 'Reportes y estadísticas',
      menu: 'Reportes',
      roles: ['Servicio de Alimentación'],
    },
  },
]
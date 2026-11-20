import { apiFetch } from '@/services/api'

// Horario de corte que informa GET /configuration, en formato "HH:MM"
export async function obtenerHorarioCorte() {
  const cfg = await apiFetch('/configuration', { token: null, handle401: false })
  return cfg.horario_corte
}

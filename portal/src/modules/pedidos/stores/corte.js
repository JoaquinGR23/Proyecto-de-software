import { ref } from 'vue'
import { defineStore } from 'pinia'
import { corteVencido } from '@/utils/fechas'
import { obtenerHorarioCorte } from '../services/configuracion'

// Horario de corte ("HH:MM") y las reglas que dependen de él, compartidas por las vistas de pedidos
export const useCorteStore = defineStore('corte', () => {
  const corte = ref(null)

  // Si falla la consulta se mantiene el valor anterior: el backend valida igual
  async function cargar() {
    try {
      corte.value = await obtenerHorarioCorte()
    } catch {
      /* sin corte, las pantallas siguen funcionando */
    }
  }

  const vencido = (p) => !!corte.value && corteVencido(p.fecha, corte.value)
  // Se modifica o elimina solo un pedido Confirmado y antes de su corte
  const puedeModificar = (p) => p.estado === 'confirmado' && !vencido(p)

  // accion: 'modificarse' o 'eliminarse'
  function motivoBloqueo(p, accion) {
    return p.estado !== 'confirmado'
      ? `Sólo pueden ${accion} pedidos Confirmados.`
      : `Ya pasó el horario de corte (${corte.value} hs del día anterior).`
  }

  return { corte, cargar, puedeModificar, motivoBloqueo }
})

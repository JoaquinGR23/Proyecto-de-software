export function aIso(d) {
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const dd = String(d.getDate()).padStart(2, '0')
  return `${d.getFullYear()}-${mm}-${dd}`
}

// Mismo cálculo que el backend: diaria 1 día, semanal 7, mensual hasta el día anterior del mes siguiente
function fechaFin(desde, tipo) {
  const fin = new Date(desde)
  if (tipo === 'semanal') fin.setDate(fin.getDate() + 6)
  if (tipo === 'mensual') {
    const dia = desde.getDate()
    const ultimo = new Date(desde.getFullYear(), desde.getMonth() + 2, 0).getDate()
    fin.setMonth(desde.getMonth() + 1, Math.min(dia, ultimo))
    fin.setDate(fin.getDate() - 1)
  }
  return fin
}

const DIAS_SEMANA = ['dom', 'lun', 'mar', 'mié', 'jue', 'vie', 'sáb']

// Los días de un rango, de desde a hasta inclusive. Cada uno trae su fecha ISO, el número del día,
// el día de la semana (0 = domingo), una etiqueta corta ('mar 17/11'), el nombre completo
// y el mes con su año ('noviembre 2026'), para armar un calendario por mes
export function diasDelRango(desdeIso, hastaIso) {
  const [a, m, d] = desdeIso.split('-').map(Number)
  const dias = []
  for (let f = new Date(a, m - 1, d); aIso(f) <= hastaIso; f.setDate(f.getDate() + 1)) {
    const dd = String(f.getDate()).padStart(2, '0')
    const mm = String(f.getMonth() + 1).padStart(2, '0')
    dias.push({
      iso: aIso(f),
      dia: f.getDate(),
      semana: f.getDay(),
      etiqueta: `${DIAS_SEMANA[f.getDay()]} ${dd}/${mm}`,
      nombre: f.toLocaleDateString('es-AR', { weekday: 'long', day: 'numeric', month: 'long' }),
      mesAnio: `${f.toLocaleDateString('es-AR', { month: 'long' })} ${f.getFullYear()}`,
    })
  }
  return dias
}

export function calcularRango(fechaIso, periodicidad) {
  if (!fechaIso) return null
  const [a, m, d] = fechaIso.split('-').map(Number)
  const desde = new Date(a, m - 1, d)
  const hasta = fechaFin(desde, periodicidad)
  const dias = Math.round((hasta - desde) / 86400000) + 1
  const f = (x) =>
    x.toLocaleDateString('es-AR', { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' })
  return { desde: f(desde), hasta: f(hasta), dias, desdeIso: aIso(desde), hastaIso: aIso(hasta) }
}

// '2026-11-20' -> '20/11/2026'
export function formatearFecha(iso) {
  const [a, m, d] = iso.split('-')
  return `${d}/${m}/${a}`
}

// Un pedido para una fecha se cierra a la hora de corte ("HH:MM") del día anterior
export function corteVencido(fechaIso, corte) {
  const [a, m, d] = fechaIso.split('-').map(Number)
  const [h, min] = corte.split(':').map(Number)
  return new Date() >= new Date(a, m - 1, d - 1, h, min)
}

// Primera fecha que todavía se puede pedir: mañana, o pasado mañana si el corte de hoy ya pasó
export function primeraFechaPedible(corte) {
  const f = new Date()
  do {
    f.setDate(f.getDate() + 1)
  } while (corte && corteVencido(aIso(f), corte))
  return aIso(f)
}

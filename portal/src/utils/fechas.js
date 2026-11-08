/** Utilidades de fechas (formato interno ISO aaaa-mm-dd; se muestra dd/mm/aaaa). */
export const pad = (n) => String(n).padStart(2, '0')
export const toISO = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
export const fromISO = (s) => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d) }
export const fmt = (s) => { const [y, m, d] = s.split('-'); return `${d}/${m}/${y}` } // dd/mm/aaaa
export const addDays = (s, n) => { const d = fromISO(s); d.setDate(d.getDate() + n); return toISO(d) }
export const lunes = (s) => addDays(s, -((fromISO(s).getDay() + 6) % 7))
export const hoy = toISO(new Date())
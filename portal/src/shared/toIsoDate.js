/**
 * Convierte una fecha a ISO YYYY-MM-DD interpretando las partes a mano.
 * Acepta string DD/MM/YYYY o YYYY-MM-DD.
 * @param {string} value
 * @returns {string}
 */
export function toIsoDate(value) {
  if (!value) return ''
  const str = String(value).trim()

  // Ya está en ISO
  if (/^\d{4}-\d{2}-\d{2}$/.test(str)) return str

  // Formato DD/MM/YYYY
  const dmY = str.split('/')
  if (dmY.length === 3) {
    const [day, month, year] = dmY
    if (year.length === 4 && month.length === 2 && day.length === 2) {
      return `${year}-${month}-${day}`
    }
  }

  return ''
}

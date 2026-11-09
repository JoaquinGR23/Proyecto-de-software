/**
 * Formatea una fecha ISO YYYY-MM-DD a DD/MM/YYYY sin usar new Date para evitar desfase por zona horaria.
 * @param {string} iso - Fecha en formato YYYY-MM-DD
 * @returns {string}
 */
export function formatDate(iso) {
  if (!iso) return ''
  const parts = String(iso).split('-')
  if (parts.length !== 3) return iso
  const [year, month, day] = parts
  return `${day}/${month}/${year}`
}

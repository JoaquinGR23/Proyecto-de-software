// Validaciones comunes de la interfaz: mismas reglas y mensajes que
// admin/src/core/services/validaciones.py. Cada función devuelve el mensaje
// de error, o '' si el valor es válido. El backend vuelve a validar siempre.

export const PATRON_EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/
export const PATRON_DNI = /^\d{7,8}$/
export const PATRON_FECHA_ISO = /^\d{4}-\d{2}-\d{2}$/
export const PATRON_NOMBRE_PERSONA = /^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?:[ '-][A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)*$/
export const NOMBRE_MAX = 100
export const EMAIL_MAX = 100

const limpiar = (valor) => String(valor ?? '').trim()

// 'El nombre es obligatorio.' / 'La fecha es obligatoria.'
const obligatorio = (etiqueta) => `${etiqueta} es obligatori${etiqueta.toLowerCase().startsWith('la ') ? 'a' : 'o'}.`

// `etiqueta` lleva el artículo: 'El nombre', 'La descripción'
export function validarTexto(valor, etiqueta, { maximo, patron, msgPatron, requerido = true } = {}) {
  const texto = limpiar(valor)
  if (!texto) return requerido ? obligatorio(etiqueta) : ''
  if (maximo && texto.length > maximo) return `${etiqueta} no puede superar los ${maximo} caracteres.`
  if (patron && !patron.test(texto)) return msgPatron ?? `${etiqueta} no tiene un formato válido.`
  return ''
}

// 7 u 8 dígitos; se ignoran puntos y espacios
export function validarDni(valor, etiqueta = 'El DNI') {
  return validarTexto(limpiar(valor).replace(/[.\s]/g, ''), etiqueta, {
    patron: PATRON_DNI,
    msgPatron: `${etiqueta} debe tener 7 u 8 dígitos.`,
  })
}

export function validarEmail(valor, etiqueta = 'El email') {
  return validarTexto(valor, etiqueta, { maximo: EMAIL_MAX, patron: PATRON_EMAIL })
}

// Fecha ISO (AAAA-MM-DD) real, con límites opcionales `min` y `max` también en ISO
export function validarFecha(valor, etiqueta = 'La fecha', { min, max } = {}) {
  const error = validarTexto(valor, etiqueta, { patron: PATRON_FECHA_ISO })
  if (error) return error
  const [a, m, d] = valor.split('-').map(Number)
  const fecha = new Date(a, m - 1, d)
  if (fecha.getFullYear() !== a || fecha.getMonth() !== m - 1 || fecha.getDate() !== d) {
    return `${etiqueta} no es una fecha válida.`
  }
  if (min && valor < min) return `${etiqueta} no puede ser anterior al ${min.split('-').reverse().join('/')}.`
  if (max && valor > max) return `${etiqueta} no puede ser posterior al ${max.split('-').reverse().join('/')}.`
  return ''
}

export function validarEntero(valor, etiqueta, { minimo, maximo, requerido = true } = {}) {
  const texto = limpiar(valor)
  if (!texto) return requerido ? obligatorio(etiqueta) : ''
  if (!/^-?\d+$/.test(texto)) return `${etiqueta} debe ser un número entero.`
  const numero = Number(texto)
  if (minimo !== undefined && numero < minimo) return `${etiqueta} debe ser mayor o igual a ${minimo}.`
  if (maximo !== undefined && numero > maximo) return `${etiqueta} no puede ser mayor a ${maximo}.`
  return ''
}

// Opción elegida de una lista: validarSeleccion(valor, 'un tipo de menú')
export function validarSeleccion(valor, que) {
  return valor === '' || valor === null || valor === undefined ? `Debe seleccionar ${que}.` : ''
}

export const hayErrores = (errores) => Object.values(errores).some(Boolean)

// Errores por campo de la API ({campo: [mensajes]}) -> {campo: 'mensaje'}
export function erroresDeApi(errors) {
  return Object.fromEntries(Object.entries(errors ?? {}).map(([campo, msgs]) => [campo, [].concat(msgs).join(' ')]))
}

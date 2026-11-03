"""Validaciones generales de los datos de entrada."""
import math
import re
from datetime import date

PATRON_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PATRON_DNI = re.compile(r"^\d{7,8}$")
PATRON_FECHA_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PATRON_NOMBRE_PERSONA = re.compile(
    r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?:[ '\-][A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)*$"
)
PATRON_NOMBRE_ALFANUMERICO = re.compile(
    r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9][A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9 \-]*$"
)

EMAIL_MAX = 100

VALORES_TRUE = {"true", "1", "si", "sí", "yes", "on"}
VALORES_FALSE = {"false", "0", "no", "off"}


# ---------------------------------------------------------------------------
# Conversiones (no registran errores)
# ---------------------------------------------------------------------------
def limpiar_texto(valor) -> str:
    """Devuelve el valor como texto sin espacios en los bordes.

    Si el valor es None devuelve una cadena vacía.
    """
    return "" if valor is None else str(valor).strip()


def a_entero(valor) -> int | None:
    """Convierte un número o un texto numérico a entero.

    Devuelve None si el valor no se puede convertir (los booleanos y los
    tipos que no son int ni str tampoco se aceptan).
    """
    if isinstance(valor, bool) or not isinstance(valor, (int, str)):
        return None
    try:
        return int(valor)
    except ValueError:
        return None


def parsear_bool(valor, default: bool = False) -> bool:
    """Interpreta un booleano que puede llegar como bool, número o texto.

    Si el valor es None o no se reconoce, devuelve ``default``.
    """
    if isinstance(valor, bool):
        return valor
    if valor is None:
        return default
    if isinstance(valor, (int, float)):
        return bool(valor)
    texto = limpiar_texto(valor).lower()
    if texto in VALORES_TRUE:
        return True
    if texto in VALORES_FALSE:
        return False
    return default


def calcular_total_paginas(total: int, por_pagina: int) -> int:
    """Devuelve la cantidad de páginas necesarias (mínimo 1)."""
    return max(1, math.ceil(total / por_pagina))


def leer_pagina(valor) -> int:
    """Devuelve el número de página (mínimo 1); si no es válido, devuelve 1."""
    return max(1, a_entero(valor) or 1)


# ---------------------------------------------------------------------------
# Validaciones (registran el error en el diccionario ``errores``)
# ---------------------------------------------------------------------------
def _registrar(errores: dict, campo: str, mensaje: str) -> None:
    """Guarda el mensaje de error del campo si todavía no tiene uno."""
    errores.setdefault(campo, mensaje)


def _mensaje_obligatorio(etiqueta: str) -> str:
    """Arma '<etiqueta> es obligatorio/a.' concordando con el artículo."""
    final = "a" if etiqueta.lower().startswith("la ") else "o"
    return f"{etiqueta} es obligatori{final}."


def validar_texto(errores: dict, campo: str, valor, etiqueta: str,
                  maximo: int | None = None, patron=None,
                  msg_patron: str | None = None,
                  obligatorio: bool = True) -> str | None:
    """Valida un texto: obligatorio, longitud máxima y formato.

    ``etiqueta`` lleva el artículo, por ejemplo "El nombre" o "La
    descripción". Si el campo es opcional y viene vacío devuelve None sin
    registrar error.
    """
    texto = limpiar_texto(valor)
    if not texto:
        if obligatorio:
            _registrar(errores, campo, _mensaje_obligatorio(etiqueta))
        return None
    if maximo is not None and len(texto) > maximo:
        _registrar(
            errores, campo,
            f"{etiqueta} no puede superar los {maximo} caracteres.")
        return None
    if patron is not None and not patron.match(texto):
        _registrar(
            errores, campo,
            msg_patron or f"{etiqueta} no tiene un formato válido.")
        return None
    return texto


def validar_email(errores: dict, campo: str, valor,
                  etiqueta: str = "El email") -> str | None:
    """Valida un email: obligatorio, hasta EMAIL_MAX caracteres y formato."""
    return validar_texto(
        errores, campo, valor, etiqueta, maximo=EMAIL_MAX,
        patron=PATRON_EMAIL,
        msg_patron=f"{etiqueta} no tiene un formato válido.")


def validar_dni(errores: dict, campo: str, valor,
                etiqueta: str = "El DNI") -> str | None:
    """Valida un DNI de 7 u 8 dígitos; ignora puntos y espacios."""
    sin_separadores = re.sub(r"[.\s]", "", limpiar_texto(valor))
    return validar_texto(
        errores, campo, sin_separadores, etiqueta, patron=PATRON_DNI,
        msg_patron=f"{etiqueta} debe tener 7 u 8 dígitos.")


def validar_entero(errores: dict, campo: str, valor, etiqueta: str,
                   minimo: int | None = None, maximo: int | None = None,
                   obligatorio: bool = True) -> int | None:
    """Valida un entero obligatorio u opcional, con rango opcional."""
    if valor is None or limpiar_texto(valor) == "":
        if obligatorio:
            _registrar(errores, campo, _mensaje_obligatorio(etiqueta))
        return None
    numero = a_entero(valor)
    if numero is None:
        _registrar(errores, campo, f"{etiqueta} debe ser un número entero.")
        return None
    if minimo is not None and numero < minimo:
        _registrar(
            errores, campo,
            f"{etiqueta} debe ser mayor o igual a {minimo}.")
        return None
    if maximo is not None and numero > maximo:
        _registrar(
            errores, campo, f"{etiqueta} no puede ser mayor a {maximo}.")
        return None
    return numero


def validar_pagina(errores: dict, valor, campo: str = "page") -> int | None:
    """Valida el número de página (entero mayor o igual a 1).

    Si no viene informado devuelve 1.
    """
    if valor is None or limpiar_texto(valor) == "":
        return 1
    return validar_entero(
        errores, campo, valor, f"El parámetro {campo}", minimo=1)


def validar_fecha_iso(errores: dict, campo: str, valor,
                      etiqueta: str = "La fecha",
                      obligatorio: bool = True) -> date | None:
    """Valida una fecha con formato AAAA-MM-DD y la devuelve como date."""
    texto = limpiar_texto(valor)
    if not texto:
        if obligatorio:
            _registrar(errores, campo, _mensaje_obligatorio(etiqueta))
        return None
    try:
        if not PATRON_FECHA_ISO.match(texto):
            raise ValueError
        return date.fromisoformat(texto)
    except ValueError:
        _registrar(
            errores, campo, f"{etiqueta} debe tener formato AAAA-MM-DD.")
        return None


def validar_opcion(errores: dict, campo: str, valor, permitidos,
                   etiqueta: str, obligatorio: bool = False) -> str | None:
    """Valida que el valor pertenezca al conjunto de opciones permitidas.

    Por defecto el campo es opcional: si viene vacío devuelve None sin error.
    """
    texto = limpiar_texto(valor)
    if not texto:
        if obligatorio:
            _registrar(errores, campo, _mensaje_obligatorio(etiqueta))
        return None
    if texto not in permitidos:
        opciones = ", ".join(sorted(permitidos))
        _registrar(
            errores, campo,
            f"{etiqueta} inválido: {texto}. "
            f"Valores permitidos: {opciones}.")
        return None
    return texto



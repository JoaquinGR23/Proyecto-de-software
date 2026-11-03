from sqlalchemy.exc import IntegrityError
from src.core.models.tipo_menu import TipoMenu
from src.core.Repository import menu_repository as repo
from src.core.services.validaciones import (
    PATRON_NOMBRE_ALFANUMERICO,
    leer_pagina,
    limpiar_texto,
    validar_texto,
    
)


NOMBRE_MAX = 50
ERROR_GUARDADO = {"general": "No se pudo guardar el tipo de menú. Intentá nuevamente."}
ERROR_NOMBRE_DUPLICADO = {"nombre": "Ya existe un tipo de menú con ese nombre."}


# ---------------------------------------------------------------------------
# Validaciones y reglas de negocio
# ---------------------------------------------------------------------------
def validar_datos_tipo_menu(datos, tipo_id=None):
    """Valida los datos del formulario. Devuelve un dict {campo: mensaje} (vacío si es válido)."""
    errores = {}
    nombre = validar_texto(
        errores, "nombre", datos.get("nombre"), "El nombre", maximo=NOMBRE_MAX,
        patron=PATRON_NOMBRE_ALFANUMERICO,
        msg_patron="El nombre solo puede contener letras, números, espacios y guiones.",
    )
    if nombre and repo.nombre_en_uso_por_otro(nombre, tipo_id):
        errores["nombre"] = ERROR_NOMBRE_DUPLICADO["nombre"]

    return errores


def validar_eliminacion(tipo):
    """Devuelve un mensaje de error si el tipo está en uso, o None si se puede eliminar."""
    personal, detalles = repo.contar_usos(tipo.id)
    if personal:
        return (
            f"No se puede eliminar \"{tipo.nombre}\": está asignado a {personal} "
            f"persona(s) del personal."
        )
    if detalles:
        return (
            f"No se puede eliminar \"{tipo.nombre}\": figura en {detalles} "
            f"solicitud(es) de pedidos y se conserva por trazabilidad histórica."
        )
    return None


def normalizar_filtros(args):
    """Sanea los parámetros de búsqueda y paginación recibidos por query string."""
    return {
        "nombre": limpiar_texto(args.get("nombre"))[:NOMBRE_MAX] or None,
        "pagina": leer_pagina(args.get("page")),
    }


# ---------------------------------------------------------------------------
# Operaciones del servicio
# ---------------------------------------------------------------------------
def registrar_tipo_menu(datos):
    """Crea un tipo de menú. Devuelve (tipo, errores); tipo es None si hubo errores."""
    errores = validar_datos_tipo_menu(datos)
    if errores:
        return None, errores
    try:
        tipo = repo.crear_tipo_menu(TipoMenu(nombre=datos["nombre"].strip()))
    except IntegrityError:
        return None, ERROR_NOMBRE_DUPLICADO
    return tipo, {}


def editar_tipo_menu(tipo, datos):
    """Actualiza el nombre de un tipo de menú. Devuelve (tipo, errores)."""
    errores = validar_datos_tipo_menu(datos, tipo_id=tipo.id)
    if errores:
        return None, errores
    try:
        actualizado = repo.actualizar_tipo_menu(tipo.id, nombre=datos["nombre"].strip())
    except IntegrityError:
        return None, ERROR_NOMBRE_DUPLICADO
    if actualizado is None:
        return None, ERROR_GUARDADO
    return actualizado, {}


def eliminar_tipo_menu(tipo):
    """Elimina un tipo de menú si no está en uso. Devuelve (ok, mensaje)."""
    error = validar_eliminacion(tipo)
    if error:
        return False, error
    nombre = tipo.nombre
    try:
        repo.eliminar_tipo_menu(tipo)
    except IntegrityError:
        return False, "No se pudo eliminar el tipo de menú porque está en uso."
    return True, f"Tipo de menú \"{nombre}\" eliminado correctamente."
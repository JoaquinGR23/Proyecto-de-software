from sqlalchemy.exc import IntegrityError
from src.core.database import db
from src.core.models.tipo_menu import TipoMenu
from src.core.Repository import menu_repository as repo
from src.core.validations import tipo_menu_validations as validaciones

ERROR_GUARDADO = {"general": "No se pudo guardar el tipo de menú. Intentá nuevamente."}
ERROR_NOMBRE_DUPLICADO = {"nombre": "Ya existe un tipo de menú con ese nombre."}


def registrar_tipo_menu(datos):
    """Crea un tipo de menú. Devuelve (tipo, errores); tipo es None si hubo errores."""
    errores = validaciones.validar_datos_tipo_menu(datos)
    if errores:
        return None, errores
    try:
        tipo = repo.crear_tipo_menu(TipoMenu(nombre=datos["nombre"].strip()))
    except IntegrityError:
        db.session.rollback()
        return None, ERROR_NOMBRE_DUPLICADO
    return tipo, {}


def editar_tipo_menu(tipo, datos):
    """Actualiza el nombre de un tipo de menú. Devuelve (tipo, errores)."""
    errores = validaciones.validar_datos_tipo_menu(datos, tipo_id=tipo.id)
    if errores:
        return None, errores
    try:
        actualizado = repo.actualizar_tipo_menu(tipo.id, nombre=datos["nombre"].strip())
    except IntegrityError:
        db.session.rollback()
        return None, ERROR_NOMBRE_DUPLICADO
    if actualizado is None:
        return None, ERROR_GUARDADO
    return actualizado, {}


def eliminar_tipo_menu(tipo):
    """Elimina un tipo de menú si no está en uso. Devuelve (ok, mensaje)."""
    error = validaciones.validar_eliminacion(tipo)
    if error:
        return False, error
    nombre = tipo.nombre
    try:
        repo.eliminar_tipo_menu(tipo)
    except IntegrityError:
        db.session.rollback()
        return False, "No se pudo eliminar el tipo de menú porque está en uso."
    return True, f"Tipo de menú \"{nombre}\" eliminado correctamente."
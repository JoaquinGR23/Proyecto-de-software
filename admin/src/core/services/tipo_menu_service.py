import re
from sqlalchemy.exc import IntegrityError
from src.core.database import db
from src.core.models.tipo_menu import TipoMenu
from src.core.Repository import menu_repository as repo

NOMBRE_MAX = 50
POR_PAGINA_MAX = 25
PATRON_NOMBRE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9][A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9 \-]*$")

ERROR_GUARDADO = {"general": "No se pudo guardar el tipo de menú. Intentá nuevamente."}
ERROR_NOMBRE_DUPLICADO = {"nombre": "Ya existe un tipo de menú con ese nombre."}


# ---------------------------------------------------------------------------
# Validaciones y reglas de negocio
# ---------------------------------------------------------------------------
def validar_datos_tipo_menu(datos, tipo_id=None):
    """Valida los datos del formulario. Devuelve un dict {campo: mensaje} (vacío si es válido)."""
    errores = {}
    nombre = (datos.get("nombre") or "").strip()

    if not nombre:
        errores["nombre"] = "El nombre es obligatorio."
    elif len(nombre) > NOMBRE_MAX:
        errores["nombre"] = f"El nombre no puede superar los {NOMBRE_MAX} caracteres."
    elif not PATRON_NOMBRE.match(nombre):
        errores["nombre"] = "El nombre solo puede contener letras, números, espacios y guiones."
    elif repo.nombre_en_uso_por_otro(nombre, tipo_id):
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
    pagina = args.get("page", 1, type=int)
    return {
        "nombre": (args.get("nombre") or "").strip()[:NOMBRE_MAX] or None,
        "pagina": max(pagina or 1, 1),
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
        db.session.rollback()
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
        db.session.rollback()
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
        db.session.rollback()
        return False, "No se pudo eliminar el tipo de menú porque está en uso."
    return True, f"Tipo de menú \"{nombre}\" eliminado correctamente."
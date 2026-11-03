import re
from sqlalchemy.exc import SQLAlchemyError

from src.core.services.validaciones import (
    PATRON_NOMBRE_PERSONA,
    a_entero,
    validar_dni,
    validar_email,
    validar_texto,
)
from src.core.Repository import usuarios_repository as repo
from src.core.Repository.roles_repository import obtener_rol_por_id
from src.core.Repository.sectores_repository import obtener_sector_por_id
from src.core.models.usuarios import Usuarios

ROL_JEFE = "Jefe de Servicio"
ROL_ADMIN_ID = 1
NOMBRE_MAX = 50
EMAIL_MAX = 100
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_BYTES = 72  # bcrypt solo considera los primeros 72 bytes



def validar_datos_usuario(datos: dict, usuario_id: int | None = None) -> tuple[dict, dict]:
    """Valida y normaliza los datos de un usuario (alta si usuario_id es None, edición si no).

    Comprueba campos requeridos, formato y longitud, unicidad del email, rol
    existente, sector activo (solo se conserva para Jefe de Servicio) y
    contraseña: obligatoria en el alta; en la edición, vacía conserva la actual.
    Si se envía, debe venir con su confirmación.

    Devuelve (errores, datos_limpios).
    """
    errores, limpio = {}, {}

    for campo, etiqueta in (("nombre", "El nombre"), ("apellido", "El apellido")):
        valor = validar_texto(
            errores, campo, datos.get(campo), etiqueta, maximo=NOMBRE_MAX,
            patron=PATRON_NOMBRE_PERSONA,
            msg_patron=f"{etiqueta} solo puede contener letras, espacios, guiones y apóstrofes.",
        )
        if valor:
            limpio[campo] = valor

    email = validar_email(errores, "email", datos.get("email"))
    if email and repo.email_en_uso_por_otro(email, usuario_id or 0):
        errores["email"] = "El email ya está en uso por otro usuario."
    elif email:
        limpio["email"] = email
   
    dni = validar_dni(errores, "dni", datos.get("dni"))
    if dni:
        limpio["dni"] = dni

    rol = None
    rol_id = a_entero(datos.get("rol_id"))
    if rol_id is None:
        errores["rol_id"] = "El rol es obligatorio."
    else:
        rol = obtener_rol_por_id(rol_id)
        if rol is None:
            errores["rol_id"] = "El rol seleccionado no existe."
        else:
            limpio["rol_id"] = rol_id

    # El sector solo aplica a Jefe de Servicio y es opcional; para el resto se descarta
    limpio["sector_id"] = None
    sector_raw = datos.get("sector_id")
    if rol and rol.nombre == ROL_JEFE and sector_raw not in (None, ""):
        sector_id = a_entero(sector_raw)
        sector = obtener_sector_por_id(sector_id) if sector_id is not None else None
        if sector is None:
            errores["sector_id"] = "El sector seleccionado no existe."
        elif not sector.activo:
            errores["sector_id"] = "No se puede asociar un usuario a un sector inactivo."
        else:
            limpio["sector_id"] = sector_id

    contrasena = datos.get("contrasena")
    if contrasena in (None, ""):
        if usuario_id is None:
            errores["contrasena"] = "La contraseña es obligatoria."
    elif not isinstance(contrasena, str):
        errores["contrasena"] = "La contraseña debe ser texto."
    elif len(contrasena) < MIN_PASSWORD_LENGTH:
        errores["contrasena"] = f"La contraseña debe tener al menos {MIN_PASSWORD_LENGTH} caracteres."
    elif len(contrasena.encode("utf-8")) > MAX_PASSWORD_BYTES:
        errores["contrasena"] = "La contraseña es demasiado larga."
    elif contrasena != datos.get("confirmar_contrasena"):
        errores["contrasena"] = "Las contraseñas no coinciden."
    else:
        limpio["contrasena"] = contrasena

    return errores, limpio


def editar_usuario(usuario_id: int, datos: dict) -> tuple[Usuarios | None, dict]:
    """Edita un usuario existente con los datos proporcionados. Valida los datos antes de actualizar.

    Devuelve (usuario_actualizado, errores).
    """
    usuario = repo.obtener_usuario_por_id(usuario_id)
    if usuario is None:
        return None, {"usuario": "Usuario no encontrado."}

    errores, limpio = validar_datos_usuario(datos, usuario_id)
    if errores:
        return usuario, errores

    return repo.editar_usuario(usuario_id, **limpio), {}


def crear_usuario(datos: dict) -> tuple[Usuarios | None, dict]:
    """Crea un usuario nuevo con los datos proporcionados. Valida los datos antes de guardar.

    Devuelve (usuario_creado, errores).
    """
    errores, limpio = validar_datos_usuario(datos)
    if errores:
        return None, errores

    contrasena = limpio.pop("contrasena")
    return repo.crear_usuario(Usuarios(**limpio, contrasena_hash=contrasena, activo=True)), {}



def cambiar_estado(usuario_id: int) -> tuple[Usuarios | None, str | None]:
    """Bloquea o desbloquea un usuario según su estado actual.

    Un Administrador activo no se puede bloquear.

    Devuelve (usuario, error). Si hay error, el usuario no se modificó.
    """
    usuario = repo.obtener_usuario_por_id(usuario_id)
    if usuario is None:
        return None, "El usuario no existe."

    if usuario.rol_id == ROL_ADMIN_ID and usuario.activo:
        return usuario, "Por cuestiones de seguridad, los usuarios con rol Administrador no pueden ser bloqueados."

    return repo.cambiar_estado_usuario(usuario_id, not usuario.activo), None


def eliminar_usuario(usuario_id: int) -> str | None:
    """Elimina un usuario. Devuelve el mensaje de error, o None si se eliminó."""
    try:
        existia = repo.eliminar_usuario(usuario_id)
    except SQLAlchemyError:
        return "No se puede eliminar el usuario porque tiene registros asociados."

    return None if existia else "El usuario no existe."
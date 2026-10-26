import re

from src.core.Repository.usuarios_repository import (
    obtener_usuario_por_id,
    email_en_uso_por_otro,
    crear_usuario as repo_crear_usuario,
    editar_usuario as repo_editar_usuario
)
from src.core.Repository.roles_repository import obtener_rol_por_id
from src.core.Repository.sectores_repository import obtener_sector_por_id
from src.core.models.usuarios import Usuarios

ROL_JEFE = "Jefe de Servicio"
NOMBRE_MAX = 50
EMAIL_MAX = 100
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_BYTES = 72  # bcrypt solo considera los primeros 72 bytes

PATRON_NOMBRE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?:[ '\-][A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)*$")
PATRON_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PATRON_DNI = re.compile(r"^\d{7,8}$")


def _texto(valor) -> str:
    """Devuelve el valor sin espacios en los bordes si es texto; si no, cadena vacía."""
    return valor.strip() if isinstance(valor, str) else ""


def _entero(valor) -> int | None:
    """Convierte a entero un número o un texto numérico; devuelve None si no se puede."""
    if isinstance(valor, bool) or not isinstance(valor, (int, str)):
        return None
    try:
        return int(valor)
    except ValueError:
        return None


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
        valor = _texto(datos.get(campo))
        if not valor:
            errores[campo] = f"{etiqueta} es obligatorio."
        elif len(valor) > NOMBRE_MAX:
            errores[campo] = f"{etiqueta} no puede superar los {NOMBRE_MAX} caracteres."
        elif not PATRON_NOMBRE.match(valor):
            errores[campo] = f"{etiqueta} solo puede contener letras, espacios, guiones y apóstrofes."
        else:
            limpio[campo] = valor

    email = _texto(datos.get("email"))
    if not email:
        errores["email"] = "El email es obligatorio."
    elif len(email) > EMAIL_MAX or not PATRON_EMAIL.match(email):
        errores["email"] = "El email no tiene un formato válido."
    elif email_en_uso_por_otro(email, usuario_id or 0):
        errores["email"] = "El email ya está en uso por otro usuario."
    else:
        limpio["email"] = email

    dni = _texto(datos.get("dni"))
    if not dni:
        errores["dni"] = "El DNI es obligatorio."
    elif not PATRON_DNI.match(dni):
        errores["dni"] = "El DNI debe tener 7 u 8 dígitos."
    else:
        limpio["dni"] = dni

    rol = None
    rol_id = _entero(datos.get("rol_id"))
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
        sector_id = _entero(sector_raw)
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
    usuario = obtener_usuario_por_id(usuario_id)
    if usuario is None:
        return None, {"usuario": "Usuario no encontrado."}

    errores, limpio = validar_datos_usuario(datos, usuario_id)
    if errores:
        return usuario, errores

    return repo_editar_usuario(usuario_id, **limpio), {}

def crear_usuario(datos: dict) -> tuple[Usuarios | None, dict]:
    """Crea un usuario nuevo con los datos proporcionados. Valida los datos antes de guardar.

    Devuelve (usuario_creado, errores).
    """
    errores, limpio = validar_datos_usuario(datos)
    if errores:
        return None, errores

    contrasena = limpio.pop("contrasena")
    return repo_crear_usuario(Usuarios(**limpio, contrasena_hash=contrasena, activo=True)), {}
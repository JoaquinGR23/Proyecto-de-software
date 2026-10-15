from src.core.Repository.usuarios_repository import (
    obtener_usuario_por_id,
    email_en_uso_por_otro,
    editar_usuario as repo_editar_usuario,
)
from src.core.Repository.roles_repository import listar_roles, obtener_rol_por_id
from src.core.Repository.sectores_repository import listar_sectores
from src.core.models.usuarios import Usuarios

ROL_JEFE = "Jefe de Servicio"
MIN_PASSWORD_LENGTH = 8
CAMPOS_EDITABLES = {"nombre", "apellido", "email", "dni", "rol_id", "sector_id"}


def _existe_sector(sector_id: int) -> bool:
    """Verifica si un sector con el ID proporcionado existe en la base de datos. Devuelve True si existe, False en caso contrario."""
    return any(s.id == sector_id for s in listar_sectores())


def _validar_datos_edicion(usuario: Usuarios, datos: dict) -> list[str]:
    """Valida los datos proporcionados para la edición de un usuario. Devuelve una lista de errores encontrados."""
    errores = []

    nombre = datos.get("nombre", "").strip()
    apellido = datos.get("apellido", "").strip()
    email = datos.get("email", "").strip()
    dni = datos.get("dni", "").strip()
    rol_id_raw = datos.get("rol_id")
    sector_id_raw = datos.get("sector_id")
    contrasena = datos.get("contrasena", "")

    if not nombre:
        errores.append("El nombre es obligatorio.")
    if not apellido:
        errores.append("El apellido es obligatorio.")
    if not email:
        errores.append("El email es obligatorio.")
    elif "@" not in email or "." not in email.split("@")[-1]:
        errores.append("El email no tiene un formato válido.")
    elif email_en_uso_por_otro(email, usuario.id):
        errores.append("El email ya está en uso por otro usuario.")

    if not dni:
        errores.append("El DNI es obligatorio.")
    elif not dni.isdigit() or not (7 <= len(dni) <= 8):
        errores.append("El DNI debe tener 7 u 8 dígitos.")

    try:
        rol_id = int(rol_id_raw) if rol_id_raw is not None else None
    except (TypeError, ValueError):
        rol_id = None
    if rol_id is None:
        errores.append("El rol es obligatorio.")
    elif obtener_rol_por_id(rol_id) is None:
        errores.append("El rol seleccionado no existe.")

    rol_obj = obtener_rol_por_id(rol_id) if rol_id else None
    if rol_obj and rol_obj.nombre == ROL_JEFE:
        try:
            #si el usuario deja el sector vacío, lo interpretamos como None (opcional)
            sector_id = int(sector_id_raw) if (sector_id_raw is not None and sector_id_raw != "") else None
        except (TypeError, ValueError):
            sector_id = None
            
        #se eligio un sector, pero no existe en la base de datos
        if sector_id is not None and not _existe_sector(sector_id):
            errores.append("El sector seleccionado no existe.")
    else:
        pass

    if contrasena:
        if len(contrasena) < MIN_PASSWORD_LENGTH:
            errores.append(f"La contraseña debe tener al menos {MIN_PASSWORD_LENGTH} caracteres.")
        confirmar = datos.get("confirmar_contrasena", "")
        if contrasena != confirmar:
            errores.append("Las contraseñas no coinciden.")

    return errores


def editar_usuario(usuario_id: int, datos: dict) -> tuple[Usuarios | None, list[str]]:
    """Edita un usuario existente con los datos proporcionados. Valida los datos antes de actualizar. 
    Devuelve (usuario_actualizado, errores)."""
    usuario = obtener_usuario_por_id(usuario_id)
    if usuario is None:
        return None, ["Usuario no encontrado."]

    errores = _validar_datos_edicion(usuario, datos)
    if errores:
        return usuario, errores

    rol_id = int(datos["rol_id"])
    rol_obj = obtener_rol_por_id(rol_id)
    
    #si el rol es Jefe de Servicio, se permite asignar un sector (o dejarlo vacío). Para cualquier otro rol, se limpia el sector.
    if rol_obj and rol_obj.nombre == ROL_JEFE:
        sector_id = int(datos["sector_id"]) if (datos.get("sector_id") and datos["sector_id"] != "") else None
    else:
        sector_id = None

    campos = {k: datos[k] for k in CAMPOS_EDITABLES if k in datos and k != "sector_id"}
    campos["rol_id"] = rol_id
    
    campos["sector_id"] = sector_id

    contrasena = datos.get("contrasena", "").strip()
    
    if contrasena:
        campos["contrasena"] = contrasena

    actualizado = repo_editar_usuario(usuario_id, **campos)
    return actualizado, []

from sqlalchemy.exc import IntegrityError

from src.core.models.sectores import Sectores
from src.core.Repository import sectores_repository as repo
from src.core.services.ajuste_service import obtener_items_por_pagina

NOMBRE_MAX = 100
DESCRIPCION_MAX = 255
POR_PAGINA_MAX = 25
ESTADOS_API = ("activo", "todos")

ERROR_GUARDADO = {
    "nombre": "No se pudo guardar el sector. Verificá que el nombre no esté repetido."
}


# ---------------------------------------------------------------------------
# Validaciones y reglas de negocio
# ---------------------------------------------------------------------------
def validar_datos_sector(datos: dict, sector_id: int | None = None) -> tuple[dict, dict]:
    """Valida y normaliza nombre, descripción y estado de un sector.

    Comprueba campos requeridos, longitudes máximas y unicidad del nombre
    (ignorando al propio sector cuando se edita). Si 'activo' viene en los
    datos, debe ser un booleano real (el controller convierte el checkbox).

    Devuelve (errores, datos_limpios).
    """
    errores, limpio = {}, {}

    nombre = (datos.get("nombre") or "").strip()
    if not nombre:
        errores["nombre"] = "El nombre es obligatorio."
    elif len(nombre) > NOMBRE_MAX:
        errores["nombre"] = f"El nombre no puede superar los {NOMBRE_MAX} caracteres."
    elif repo.nombre_en_uso_por_otro(nombre, sector_id):
        errores["nombre"] = "Ya existe un sector con ese nombre."
    else:
        limpio["nombre"] = nombre

    descripcion = (datos.get("descripcion") or "").strip()
    if not descripcion:
        errores["descripcion"] = "La descripción es obligatoria."
    elif len(descripcion) > DESCRIPCION_MAX:
        errores["descripcion"] = f"La descripción no puede superar los {DESCRIPCION_MAX} caracteres."
    else:
        limpio["descripcion"] = descripcion

    if "activo" in datos:
        limpio["activo"] = bool(datos["activo"])

    return errores, limpio


def validar_jefes(jefe_ids: list[int], sector_id: int | None, activo: bool) -> list[str]:
    """Valida los Jefes de Servicio seleccionados para un sector.

    Comprueba que el sector no esté inactivo, que cada usuario exista, que tenga
    rol Jefe de Servicio y que no esté asociado a otro sector.

    Devuelve la lista de mensajes de error (vacía si todo está bien).
    """
    errores = []
    if not jefe_ids:
        return errores
    if not activo:
        errores.append("No se pueden asociar Jefes de Servicio a un sector inactivo.")
        return errores
    usuarios = {u.id: u for u in repo.obtener_usuarios_por_ids(jefe_ids)}
    for uid in jefe_ids:
        u = usuarios.get(uid)
        if u is None:
            errores.append(f"El usuario {uid} no existe.")
        elif u.rol.nombre != repo.ROL_JEFE:
            errores.append(f"{u.nombre} {u.apellido} no tiene rol Jefe de Servicio.")
        elif u.sector_id is not None and u.sector_id != sector_id:
            errores.append(f"{u.nombre} {u.apellido} ya está asignado a otro sector.")
    return errores


def validar_desactivacion(sector: Sectores, activo_nuevo: bool) -> str | None:
    """Impide desactivar un sector que tiene usuarios activos asociados.

    Devuelve el mensaje de error, o None si la operación está permitida.
    """
    if sector.activo and not activo_nuevo:
        cantidad = repo.contar_usuarios_activos(sector.id)
        if cantidad:
            return (f"No se puede desactivar el sector: tiene {cantidad} "
                    "usuario(s) activo(s) asociado(s). Desvinculalos primero.")
    return None


def validar_alta_sector(datos: dict) -> tuple[dict, dict]:
    """Valida todos los datos para registrar un sector (datos propios y Jefes).

    Devuelve (errores, datos_limpios); errores vacío significa que se puede guardar.
    """
    errores, limpio = validar_datos_sector(datos)
    errores_jefes = validar_jefes(datos.get("jefes", []), None, limpio.get("activo", True))
    if errores_jefes:
        errores["jefes"] = " ".join(errores_jefes)
    return errores, limpio


def validar_edicion_sector(sector: Sectores, datos: dict) -> tuple[dict, dict]:
    """Valida todos los datos para editar un sector (datos propios, estado y Jefes).

    Devuelve (errores, datos_limpios); errores vacío significa que se puede guardar.
    """
    errores, limpio = validar_datos_sector(datos, sector.id)
    activo = limpio.get("activo", sector.activo)
    motivo = validar_desactivacion(sector, activo)
    if motivo:
        errores["activo"] = motivo
    errores_jefes = validar_jefes(datos.get("jefes", []), sector.id, activo)
    if errores_jefes:
        errores["jefes"] = " ".join(errores_jefes)
    return errores, limpio


def validar_eliminacion(sector: Sectores) -> str | None:
    """Comprueba que el sector no tenga registros asociados antes de eliminarlo.

    Devuelve el mensaje de rechazo (que depende del estado del sector), o None si
    se puede eliminar:
    - ya inactivo: se conserva solo como historial;
    - con usuarios activos: hay que desvincularlos antes de poder desactivarlo;
    - activo y sin usuarios activos: se puede desactivar en su lugar.
    """
    asociaciones = {k: v for k, v in repo.contar_asociaciones(sector.id).items() if v}
    if not asociaciones:
        return None
    detalle = ", ".join(f"{cantidad} {tipo}" for tipo, cantidad in asociaciones.items())
    mensaje = f"No se puede eliminar el sector porque tiene registros asociados ({detalle})."
    if not sector.activo:
        mensaje += " Como ya está desactivado, se conserva para mantener el historial."
    elif repo.contar_usuarios_activos(sector.id):
        mensaje += " Para desactivarlo, primero desvinculá a sus usuarios activos."
    else:
        mensaje += " Podés desactivarlo en su lugar."
    return mensaje


def normalizar_filtros(args):
    """Sanea los parámetros de búsqueda/orden/paginación recibidos por query string."""
    estado = (args.get("estado") or "").lower()
    activo = True if estado == "activo" else False if estado == "inactivo" else None

    orden = args.get("orden", "nombre")
    if orden not in ("nombre", "fecha"):
        orden = "nombre"

    direccion = args.get("dir", "asc")
    if direccion not in ("asc", "desc"):
        direccion = "asc"

    pagina = args.get("page", 1, type=int)
    return {
        "nombre": (args.get("nombre") or "").strip()[:NOMBRE_MAX] or None,
        "activo": activo,
        "jefe_id": args.get("jefe", type=int),
        "orden": orden,
        "direccion": direccion,
        "pagina": max(pagina or 1, 1),
    }


def validar_estado_api(valor):
    """Valida el parámetro 'estado' de la API. Devuelve (estado, errores)."""
    estado = (valor or "activo").strip().lower()
    if estado not in ESTADOS_API:
        return None, {"estado": "El parámetro 'estado' debe ser 'activo' o 'todos'."}
    return estado, {}


def listar_sectores_paginado(estado: str, pagina: int) -> tuple[list[Sectores], dict]:
    """Lista sectores para la API, paginados según el ajuste del sistema (máx. 25).

    'estado' es 'activo' o 'todos' (ya validado). Devuelve (sectores, paginacion).
    """
    por_pagina = min(obtener_items_por_pagina(), POR_PAGINA_MAX)
    sectores, total = repo.buscar_sectores(
        nombre=None,
        activo=True if estado == "activo" else None,
        jefe_id=None,
        orden="nombre",
        direccion="asc",
        pagina=pagina,
        por_pagina=por_pagina,
    )
    paginacion = {
        "page": pagina,
        "per_page": por_pagina,
        "total": total,
        "total_pages": max(-(-total // por_pagina), 1),
    }
    return sectores, paginacion

# ---------------------------------------------------------------------------
# Operaciones del servicio
# ---------------------------------------------------------------------------
def registrar_sector(datos: dict) -> tuple[bool, Sectores | None, dict]:
    """Valida y crea un sector junto con sus Jefes de Servicio asociados.

    Devuelve (ok, sector, errores).
    """
    errores, limpio = validar_alta_sector(datos)
    if errores:
        return False, None, errores
    try:
        sector = repo.guardar_sector_con_jefes(Sectores(**limpio), datos.get("jefes", []))
    except IntegrityError:
        return False, None, ERROR_GUARDADO
    return True, sector, {}


def editar_sector(sector: Sectores, datos: dict) -> tuple[bool, Sectores | None, dict]:
    """Valida y actualiza un sector y sus Jefes de Servicio.

    Devuelve (ok, sector, errores).
    """
    errores, limpio = validar_edicion_sector(sector, datos)
    if errores:
        return False, None, errores
    for campo, valor in limpio.items():
        setattr(sector, campo, valor)
    try:
        repo.guardar_sector_con_jefes(sector, datos.get("jefes", []))
    except IntegrityError:
        return False, None, ERROR_GUARDADO
    return True, sector, {}


def eliminar_sector(sector: Sectores) -> tuple[bool, str]:
    """Elimina el sector solo si no tiene registros asociados.

    Devuelve (ok, mensaje).
    """
    motivo = validar_eliminacion(sector)
    if motivo:
        return False, motivo
    try:
        repo.eliminar_sector(sector)
    except IntegrityError:
        return False, (
            "No se pudo eliminar el sector. Es posible que tenga registros "
            "asociados; probá desactivarlo en su lugar."
        )
    return True, "Sector eliminado correctamente."
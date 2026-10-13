from sqlalchemy.exc import IntegrityError
from src.core.Repository import sectores_repository as repo
from src.core.models.sectores import Sectores
from src.core.validations import validaciones_sectores  as validaciones

ERROR_GUARDADO = {
    "nombre": "No se pudo guardar el sector. Verificá que el nombre no esté repetido."
}


def registrar_sector(datos: dict) -> tuple[bool, Sectores | None, dict]:
    """Valida y crea un sector junto con sus Jefes de Servicio asociados.

    Devuelve (ok, sector, errores).
    """
    errores, limpio = validaciones.validar_alta_sector(datos)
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
    errores, limpio = validaciones.validar_edicion_sector(sector, datos)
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
    motivo = validaciones.validar_eliminacion(sector)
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
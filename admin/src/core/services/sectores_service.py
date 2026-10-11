from sqlalchemy.exc import IntegrityError
from src.core.Repository import sectores_repository as repo
from src.core.models.sectores import Sectores

NOMBRE_MAX = 100
DESCRIPCION_MAX = 255

ERROR_GUARDADO = {
    "nombre": "No se pudo guardar el sector. Verificá que el nombre no esté repetido."
}


def _validar_datos(datos: dict, sector_id: int | None = None) -> tuple[dict, dict]:
    """Valida y normaliza los datos de un sector.

    Devuelve (errores, datos_limpios). Si 'activo' viene en los datos, debe
    ser un booleano real (el controller convierte el checkbox).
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


def registrar_sector(datos: dict) -> tuple[bool, Sectores | None, dict]:
    """Valida y crea un sector. Devuelve (ok, sector, errores)."""
    errores, limpio = _validar_datos(datos)
    if errores:
        return False, None, errores
    try:
        sector = repo.crear_sector(
            Sectores(nombre=limpio["nombre"], descripcion=limpio["descripcion"], activo=True)
        )
    except IntegrityError:
        return False, None, ERROR_GUARDADO
    return True, sector, {}


def editar_sector(sector: Sectores, datos: dict) -> tuple[bool, Sectores | None, dict]:
    """Valida y actualiza un sector. Devuelve (ok, sector, errores)."""
    errores, limpio = _validar_datos(datos, sector_id=sector.id)
    if errores:
        return False, None, errores

    # Regla del enunciado: no se puede desactivar un sector con usuarios activos.
    if limpio.get("activo") is False and sector.activo:
        activos = repo.contar_usuarios_activos(sector.id)
        if activos:
            return False, None, {
                "activo": (
                    f"No se puede desactivar el sector: tiene {activos} usuario(s) "
                    "activo(s) asociado(s). Desvinculalos primero."
                )
            }

    try:
        actualizado = repo.actualizar_sector(sector.id, **limpio)
    except IntegrityError:
        return False, None, ERROR_GUARDADO
    return True, actualizado, {}


def eliminar_sector(sector: Sectores) -> tuple[bool, str]:
    """Elimina el sector solo si no tiene registros asociados.

    Devuelve (ok, mensaje). El mensaje de rechazo depende del estado del sector:
    - con usuarios activos: hay que desvincularlos antes de poder desactivarlo;
    - activo y sin usuarios activos: se puede desactivar en su lugar;
    - ya inactivo: se conserva solo como historial.
    """
    asociaciones = {k: v for k, v in repo.contar_asociaciones(sector.id).items() if v}
    if asociaciones:
        detalle = ", ".join(f"{cantidad} {tipo}" for tipo, cantidad in asociaciones.items())
        mensaje = f"No se puede eliminar el sector porque tiene registros asociados ({detalle})."
        if not sector.activo:
            mensaje += " Como ya está desactivado, se conserva para mantener el historial."
        elif repo.contar_usuarios_activos(sector.id):
            mensaje += " Para desactivarlo, primero desvinculá a sus usuarios activos."
        else:
            mensaje += " Podés desactivarlo en su lugar."
        return False, mensaje
    try:
        repo.eliminar_sector(sector)
    except IntegrityError:
        return False, (
            "No se pudo eliminar el sector. Es posible que tenga registros "
            "asociados; probá desactivarlo en su lugar."
        )
    return True, "Sector eliminado correctamente."
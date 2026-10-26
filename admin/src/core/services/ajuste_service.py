from src.core.Repository.ajuste_repository import obtener_ajustes, actualizar_ajustes
from src.core.models.ajuste import Ajustes


def obtener_items_por_pagina() -> int:
    """Devuelve el tamaño de página efectivo: min(ajustes.items_por_pagina, 25).

    Si no existe fila de ajustes, devuelve 25 (default seguro).
    """
    ajustes = obtener_ajustes()
    if ajustes:
        return min(ajustes.items_por_pagina, 25)
    return 25


def editar_ajustes(datos: dict) -> Ajustes:
    """Edita los ajustes de la aplicación con los datos proporcionados. Valida los datos antes de actualizar."""
    errores = []

    if "items_por_pagina" in datos:
        try:
            ipp = int(datos["items_por_pagina"])
            if ipp <= 0:
                errores.append("items_por_pagina debe ser mayor a 0")
            elif ipp > 25:
                errores.append("items_por_pagina no puede ser mayor a 25")
        except (ValueError, TypeError):
            errores.append("items_por_pagina debe ser un número entero")

    if "sitio_deshabilitado" in datos:
        val = datos["sitio_deshabilitado"]
        if isinstance(val, str):
            val = val.lower() in ("true", "1", "on", "yes")
        if not isinstance(val, bool):
            errores.append("sitio_deshabilitado debe ser un valor booleano")
        else:
            datos["sitio_deshabilitado"] = val

    if "mensaje_mantenimiento" in datos:
        msg = datos["mensaje_mantenimiento"]
        if msg is None or str(msg).strip() == "":
            errores.append("mensaje_mantenimiento no puede estar vacío")

    # Validación cruzada: si sitio_deshabilitado=True, mensaje_mantenimiento es obligatorio
    sitio_deshabilitado = datos.get("sitio_deshabilitado")
    if sitio_deshabilitado is True:
        msg = datos.get("mensaje_mantenimiento", "").strip()
        if not msg:
            errores.append("mensaje_mantenimiento es obligatorio cuando el sitio está deshabilitado")

    if errores:
        raise ValueError("; ".join(errores))

    ajustes = actualizar_ajustes(**datos)
    if ajustes is None:
        raise RuntimeError("No existe la fila de ajustes en la base de datos")

    return ajustes

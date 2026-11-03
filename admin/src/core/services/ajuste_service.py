from src.core.Repository.ajuste_repository import obtener_ajustes, actualizar_ajustes
from src.core.models.ajuste import Ajustes
from src.core.services.validaciones import parsear_bool, validar_entero, validar_texto

ITEMS_POR_PAGINA_MAX = 25

def obtener_items_por_pagina() -> int:
    """Devuelve el tamaño de página efectivo: min(ajustes.items_por_pagina, 25).

    Si no existe fila de ajustes, devuelve 25 (default seguro).
    """
    ajustes = obtener_ajustes()
    if ajustes:
        return min(ajustes.items_por_pagina, ITEMS_POR_PAGINA_MAX)
    return ITEMS_POR_PAGINA_MAX


def editar_ajustes(datos: dict) -> Ajustes:
    """Edita los ajustes de la aplicación con los datos proporcionados. Valida los datos antes de actualizar."""
    errores = {}

    if "items_por_pagina" in datos:
        ipp = validar_entero(
            errores, "items_por_pagina", datos["items_por_pagina"],
            "La cantidad de ítems por página", minimo=1, maximo=ITEMS_POR_PAGINA_MAX,
        )
        if ipp is not None:
            datos["items_por_pagina"] = ipp

    if "sitio_deshabilitado" in datos:
        datos["sitio_deshabilitado"] = parsear_bool(datos["sitio_deshabilitado"])

    if "mensaje_mantenimiento" in datos:
        mensaje = validar_texto(
            errores, "mensaje_mantenimiento", datos["mensaje_mantenimiento"],
            "El mensaje de mantenimiento",
        )
        if mensaje:
            datos["mensaje_mantenimiento"] = mensaje

    # Validación cruzada: si sitio_deshabilitado=True, mensaje_mantenimiento es obligatorio
    if datos.get("sitio_deshabilitado") is True and not datos.get("mensaje_mantenimiento"):
        errores["mensaje_mantenimiento"] = (
            "El mensaje de mantenimiento es obligatorio cuando el sitio está deshabilitado."
        )

    if errores:
        raise ValueError("; ".join(errores.values()))

    ajustes = actualizar_ajustes(**datos)
    if ajustes is None:
        raise RuntimeError("No existe la fila de ajustes en la base de datos")

    return ajustes

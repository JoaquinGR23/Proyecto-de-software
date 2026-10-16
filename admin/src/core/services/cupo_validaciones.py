"""Módulo de validaciones para cupos y listados paginados.

Centraliza las reglas de validación de datos de cupos y parámetros de listado
para ser reutilizadas por el service y los endpoints de la API.
"""
from collections import namedtuple

from src.core.Repository.sectores_repository import obtener_sector_por_id
from src.core.Repository.cupo_repository import obtener_cupo
from src.core.models.enums import TipoComida

ErrorDetalle = namedtuple("ErrorDetalle", ["codigo", "mensaje"])

TIPOS_COMIDA_VALIDOS = {t.value for t in TipoComida}

VALID_SORT_QUOTAS = {"sector", "fecha"}
VALID_ORDER = {"asc", "desc"}


def _validar_cantidad(cantidad_raw) -> tuple[int | None, ErrorDetalle | None]:
    """Valida que la cantidad sea un número entero positivo.

    Devuelve (cantidad, error) donde error es None si no hay errores.
    """
    if cantidad_raw is None or str(cantidad_raw).strip() == "":
        return None, ErrorDetalle("validacion", "La cantidad es obligatoria.")
    try:
        cantidad = int(cantidad_raw)
    except (TypeError, ValueError):
        return None, ErrorDetalle("validacion", "La cantidad debe ser un número entero.")
    if cantidad <= 0:
        return None, ErrorDetalle("validacion", "La cantidad debe ser mayor a cero.")
    return cantidad, None


def _validar_unicidad(sector_id: int, tipo_comida: str, excluir_id: int | None = None) -> ErrorDetalle | None:
    """Valida que no exista otro cupo con el mismo sector y tipo de comida.

    Devuelve un ErrorDetalle si hay conflicto, o None si es único.
    """
    existente = obtener_cupo(sector_id, tipo_comida)
    if existente and (excluir_id is None or existente.id != excluir_id):
        return ErrorDetalle("unicidad", "Ya existe un cupo vigente para este sector y tipo de comida.")
    return None


def validar_datos_cupo(datos: dict, excluir_id: int | None = None) -> list[ErrorDetalle]:
    """Valida los datos de un cupo (creación o edición).

    Args:
        datos: Diccionario con los campos del cupo (sector_id, tipo_comida, cantidad).
        excluir_id: ID del cupo a excluir en la validación de unicidad (para ediciones).

    Returns:
        Lista de ErrorDetalle vacía si los datos son válidos, o lista con errores.
    """
    errores: list[ErrorDetalle] = []

    # Validar sector_id
    sector_id_raw = datos.get("sector_id")
    if sector_id_raw is None:
        errores.append(ErrorDetalle("validacion", "El sector es obligatorio."))
        return errores  # Sin sector no se puede validar lo demás

    try:
        sector_id = int(sector_id_raw)
    except (TypeError, ValueError):
        errores.append(ErrorDetalle("validacion", "El sector seleccionado no es válido."))
        return errores

    sector = obtener_sector_por_id(sector_id)
    if sector is None:
        # Sector inexistente -> 400 (dato inválido), no 404
        errores.append(ErrorDetalle("validacion", "El sector seleccionado no existe."))
    elif not sector.activo:
        errores.append(ErrorDetalle("validacion", "No se puede crear un cupo para un sector inactivo."))

    # Validar tipo_comida
    tipo_comida = str(datos.get("tipo_comida", "")).strip()
    if not tipo_comida:
        errores.append(ErrorDetalle("validacion", "El tipo de comida es obligatorio."))
    elif tipo_comida not in TIPOS_COMIDA_VALIDOS:
        errores.append(ErrorDetalle("validacion", "El tipo de comida es inválido."))

    # Validar cantidad
    cantidad, err_cant = _validar_cantidad(datos.get("cantidad"))
    if err_cant:
        errores.append(err_cant)

    # Validar unicidad (sector + tipo_comida)
    if not errores:
        err_uniq = _validar_unicidad(sector_id, tipo_comida, excluir_id=excluir_id)
        if err_uniq:
            errores.append(err_uniq)

    return errores


def validar_page(valor) -> tuple[int | None, ErrorDetalle | None]:
    """Valida que el parámetro page sea un entero >= 1.

    Devuelve (page, error) donde error es None si no hay errores.
    """
    if valor is None:
        return 1, None  # Default a página 1
    try:
        page = int(valor)
    except (TypeError, ValueError):
        return None, ErrorDetalle("validacion", "El parámetro page debe ser un entero.")
    if page < 1:
        return None, ErrorDetalle("validacion", "El parámetro page debe ser mayor o igual a 1.")
    return page, None


def validar_parametros_listado_quotas(filtros: dict) -> list[ErrorDetalle]:
    """Valida los parámetros de listado de cupos (sort, order, page).

    Args:
        filtros: Diccionario con los parámetros de query (sort, order, page).

    Returns:
        Lista de ErrorDetalle vacía si los parámetros son válidos, o lista con errores.
    """
    errores: list[ErrorDetalle] = []

    # Validar sort
    sort = filtros.get("sort")
    if sort is not None and sort not in VALID_SORT_QUOTAS:
        errores.append(ErrorDetalle("validacion", f"Parámetro sort inválido: {sort}. Valores permitidos: {', '.join(sorted(VALID_SORT_QUOTAS))}."))

    # Validar order
    order = filtros.get("order")
    if order is not None and order not in VALID_ORDER:
        errores.append(ErrorDetalle("validacion", f"Parámetro order inválido: {order}. Valores permitidos: {', '.join(sorted(VALID_ORDER))}."))

    # Validar page
    page, err_page = validar_page(filtros.get("page"))
    if err_page:
        errores.append(err_page)

    return errores
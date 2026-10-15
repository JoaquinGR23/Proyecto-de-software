from collections import namedtuple
from sqlalchemy.exc import IntegrityError
from src.core import database
from src.core.Repository.cupo_repository import (
    crear_cupo as repo_crear_cupo,
    obtener_cupo,
    obtener_cupo_por_id,
    actualizar_cupo as repo_actualizar_cupo,
    listar_cupos_busqueda,
    eliminar_cupo as repo_eliminar_cupo,
)
from src.core.Repository.sectores_repository import obtener_sector_por_id
from src.core.Repository.ajuste_repository import obtener_ajustes
from src.core.models.enums import TipoComida
from src.core.models.cupo import Cupo

db = database.db

TIPOS_COMIDA_VALIDOS = {t.value for t in TipoComida}
MAX_POR_PAGINA = 25

ErrorDetalle = namedtuple("ErrorDetalle", ["codigo", "mensaje"])


def _validar_cantidad(cantidad_raw) -> tuple[int | None, ErrorDetalle | None]:
    """Valida que la cantidad sea un número entero positivo. Devuelve (cantidad, error) donde error es None si no hay errores."""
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
    """Valida que no exista otro cupo con el mismo sector y tipo de comida. Devuelve un ErrorDetalle si hay conflicto, o None si es único."""
    existente = obtener_cupo(sector_id, tipo_comida)
    if existente and (excluir_id is None or existente.id != excluir_id):
        return ErrorDetalle("unicidad", "Ya existe un cupo vigente para este sector y tipo de comida.")
    return None


def crear_cupo(datos: dict) -> tuple[Cupo | None, list[ErrorDetalle]]:
    """Crea un nuevo cupo con los datos proporcionados. Valida los datos antes de crear. Devuelve (cupo, errores)."""
    errores: list[ErrorDetalle] = []

    sector_id_raw = datos.get("sector_id")
    if not sector_id_raw:
        errores.append(ErrorDetalle("validacion", "El sector es obligatorio."))
    else:
        try:
            sector_id = int(sector_id_raw)
        except (TypeError, ValueError):
            sector_id = None
            errores.append(ErrorDetalle("validacion", "El sector seleccionado no es válido."))
        if sector_id is not None:
            sector = obtener_sector_por_id(sector_id)
            if sector is None:
                errores.append(ErrorDetalle("validacion", "El sector seleccionado no existe."))
            elif not sector.activo:
                errores.append(ErrorDetalle("validacion", "No se puede crear un cupo para un sector inactivo."))

    tipo_comida = str(datos.get("tipo_comida", "")).strip()
    if not tipo_comida:
        errores.append(ErrorDetalle("validacion", "El tipo de comida es obligatorio."))
    elif tipo_comida not in TIPOS_COMIDA_VALIDOS:
        errores.append(ErrorDetalle("validacion", "El tipo de comida es inválido."))

    cantidad, err_cant = _validar_cantidad(datos.get("cantidad"))
    if err_cant:
        errores.append(err_cant)

    if not errores:
        err_uniq = _validar_unicidad(sector_id, tipo_comida)
        if err_uniq:
            errores.append(err_uniq)

    if errores:
        return None, errores

    cupo = Cupo(
        sector_id=sector_id,
        tipo_comida=tipo_comida,
        cantidad=cantidad,
    )

    try:
        cupo_creado = repo_crear_cupo(cupo)
    except IntegrityError:
        db.session.rollback()
        return None, [ErrorDetalle("unicidad", "Ya existe un cupo vigente para este sector y tipo de comida.")]

    return cupo_creado, []


def editar_cupo(cupo_id: int, datos: dict) -> tuple[Cupo | None, list[ErrorDetalle]]:
    """Edita un cupo existente con los datos proporcionados. Valida los datos antes de actualizar. Devuelve (cupo, errores)."""
    errores: list[ErrorDetalle] = []

    cupo = obtener_cupo_por_id(cupo_id)
    if cupo is None:
        return None, [ErrorDetalle("no_encontrado", "Cupo no encontrado.")]

    sector_id_raw = datos.get("sector_id")
    if sector_id_raw:
        try:
            sector_id = int(sector_id_raw)
        except (TypeError, ValueError):
            sector_id = None
            errores.append(ErrorDetalle("validacion", "El sector seleccionado no es válido."))
    else:
        sector_id = cupo.sector_id

    if sector_id is not None:
        sector = obtener_sector_por_id(sector_id)
        if sector is None:
            errores.append(ErrorDetalle("validacion", "El sector seleccionado no existe."))
        elif not sector.activo:
            errores.append(ErrorDetalle("validacion", "No se puede crear un cupo para un sector inactivo."))

    tipo_comida = str(datos.get("tipo_comida", "")).strip()
    if not tipo_comida:
        errores.append(ErrorDetalle("validacion", "El tipo de comida es obligatorio."))
    elif tipo_comida not in TIPOS_COMIDA_VALIDOS:
        errores.append(ErrorDetalle("validacion", "El tipo de comida es inválido."))

    cantidad, err_cant = _validar_cantidad(datos.get("cantidad"))
    if err_cant:
        errores.append(err_cant)

    if not errores:
        err_uniq = _validar_unicidad(sector_id, tipo_comida, excluir_id=cupo_id)
        if err_uniq:
            errores.append(err_uniq)

    if errores:
        return cupo, errores

    try:
        actualizado = repo_actualizar_cupo(
            cupo_id,
            sector_id=sector_id,
            tipo_comida=tipo_comida,
            cantidad=cantidad,
        )
    except IntegrityError:
        db.session.rollback()
        return cupo, [ErrorDetalle("unicidad", "Ya existe un cupo vigente para este sector y tipo de comida.")]

    return actualizado, []


def listar_cupos(filtros: dict, pagina: int) -> tuple[list[Cupo], int, int, int]:
    """Lista cupos según los filtros y la página proporcionada. Devuelve (cupos, total, página_actual, total_paginas)."""
    try:
        page = max(1, int(pagina))
    except (TypeError, ValueError):
        page = 1

    ajustes = obtener_ajustes()
    por_pagina = ajustes.items_por_pagina if ajustes else 25
    if por_pagina > MAX_POR_PAGINA:
        por_pagina = MAX_POR_PAGINA

    cupos, total = listar_cupos_busqueda(filtros, pagina_actual=page, por_pagina=por_pagina)
    total_paginas = (total + por_pagina - 1) // por_pagina if total > 0 else 1
    return cupos, total, page, total_paginas


def eliminar_cupo(cupo_id: int) -> tuple[bool, list[ErrorDetalle]]:
    """Elimina un cupo por su ID. Devuelve (exito, errores)."""
    cupo = obtener_cupo_por_id(cupo_id)
    if cupo is None:
        return False, [ErrorDetalle("no_encontrado", "Cupo no encontrado.")]
    ok = repo_eliminar_cupo(cupo_id)
    if not ok:
        return False, [ErrorDetalle("error", "No se pudo eliminar el cupo.")]
    return True, []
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
from src.core.services.ajuste_service import obtener_items_por_pagina
from src.core.services.cupo_validaciones import validar_datos_cupo, ErrorDetalle
from src.core.models.cupo import Cupo

db = database.db


def crear_cupo(datos: dict) -> tuple[Cupo | None, list[ErrorDetalle]]:
    """Crea un nuevo cupo con los datos proporcionados. Valida los datos antes de crear. Devuelve (cupo, errores)."""
    errores = validar_datos_cupo(datos)
    if errores:
        return None, errores

    sector_id = int(datos["sector_id"])
    tipo_comida = str(datos["tipo_comida"]).strip()
    cantidad = int(datos["cantidad"])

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
    # Validar que el cupo existe
    cupo = obtener_cupo_por_id(cupo_id)
    if cupo is None:
        return None, [ErrorDetalle("no_encontrado", "Cupo no encontrado.")]

    # Validar datos (excluyendo el propio cupo de la validación de unicidad)
    errores = validar_datos_cupo(datos, excluir_id=cupo_id)
    if errores:
        return cupo, errores

    sector_id = int(datos["sector_id"])
    tipo_comida = str(datos["tipo_comida"]).strip()
    cantidad = int(datos["cantidad"])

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

    por_pagina = obtener_items_por_pagina()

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
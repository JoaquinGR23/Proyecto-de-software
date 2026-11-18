from sqlalchemy.exc import IntegrityError
from src.core.Repository.cupo_repository import (
    crear_cupo as repo_crear_cupo,
    obtener_cupo,
    obtener_cupo_por_id,
    actualizar_cupo as repo_actualizar_cupo,
    listar_cupos_busqueda,
    eliminar_cupo as repo_eliminar_cupo,
    cupo_tiene_pedidos as repo_cupo_tiene_pedidos
)
from src.core.Repository.sectores_repository import obtener_sector_por_id
from src.core.services.ajuste_service import obtener_items_por_pagina
from src.core.services.validaciones import (
    calcular_total_paginas, leer_pagina, validar_entero, validar_opcion,
    validar_pagina,
)
from src.core.models.cupo import Cupo
from src.core.models.enums import TipoComida

TIPOS_COMIDA_VALIDOS = {t.value for t in TipoComida}
VALID_SORT_QUOTAS = {"sector", "fecha"}
VALID_ORDER = {"asc", "desc"}
MSG_UNICIDAD = "Ya existe un cupo vigente para este sector y tipo de comida."


def validar_datos_cupo(datos: dict, excluir_id: int | None = None) -> tuple[dict, dict]:
    """Valida los datos de un cupo (alta o edición).

    Devuelve (errores, datos_limpios); errores vacío significa que se puede
    guardar. Un cupo repetido (mismo sector y tipo de comida) se informa en
    la clave "unicidad". excluir_id evita compararlo contra sí mismo al editar.
    """
    errores = {}
    sector_id = validar_entero(errores, "sector_id", datos.get("sector_id"),
                               "El sector", minimo=1)
    tipo_comida = validar_opcion(errores, "tipo_comida", datos.get("tipo_comida"),
                                 TIPOS_COMIDA_VALIDOS, "El tipo de comida",
                                 obligatorio=True)
    cantidad = validar_entero(errores, "cantidad", datos.get("cantidad"),
                              "La cantidad", minimo=1)

    if sector_id is not None:
        sector = obtener_sector_por_id(sector_id)
        if sector is None:
            errores["sector_id"] = "El sector seleccionado no existe."
        elif not sector.activo:
            errores["sector_id"] = "No se puede crear un cupo para un sector inactivo."

    if not errores:
        existente = obtener_cupo(sector_id, tipo_comida)
        if existente and existente.id != excluir_id:
            errores["unicidad"] = MSG_UNICIDAD

    limpio = {"sector_id": sector_id, "tipo_comida": tipo_comida, "cantidad": cantidad}
    return errores, limpio


def validar_parametros_listado_quotas(args) -> tuple[dict, dict]:
    """Valida los parámetros del listado de cupos de la API.

    Devuelve (errores, parametros) con page, sector_id, tipo_comida, sort y
    order ya convertidos (sort y order tienen valor por defecto).
    """
    errores = {}
    parametros = {
        "page": validar_pagina(errores, args.get("page")),
        "sector_id": validar_entero(errores, "sector_id", args.get("sector_id"),
                                    "El parámetro sector_id", obligatorio=False),
        "tipo_comida": validar_opcion(errores, "tipo_comida", args.get("tipo_comida"),
                                      TIPOS_COMIDA_VALIDOS, "El parámetro tipo_comida"),
        "sort": validar_opcion(errores, "sort", args.get("sort"),
                               VALID_SORT_QUOTAS, "El parámetro sort") or "sector",
        "order": validar_opcion(errores, "order", args.get("order"),
                                VALID_ORDER, "El parámetro order") or "asc",
    }
    return errores, parametros


def crear_cupo(datos: dict) -> tuple[Cupo | None, dict]:
    """Crea un cupo si los datos son válidos. Devuelve (cupo, errores)."""
    errores, limpio = validar_datos_cupo(datos)
    if errores:
        return None, errores
    try:
        return repo_crear_cupo(Cupo(**limpio)), {}
    except IntegrityError:
        return None, {"unicidad": MSG_UNICIDAD}


def editar_cupo(cupo_id: int, datos: dict) -> tuple[Cupo | None, dict]:
    """Edita un cupo existente si los datos son válidos. Devuelve (cupo, errores)."""
    cupo = obtener_cupo_por_id(cupo_id)
    if cupo is None:
        return None, {"no_encontrado": "Cupo no encontrado."}
    errores, limpio = validar_datos_cupo(datos, excluir_id=cupo_id)
    if errores:
        return cupo, errores
    try:
        return repo_actualizar_cupo(cupo_id, **limpio), {}
    except IntegrityError:
        return cupo, {"unicidad": MSG_UNICIDAD}


def listar_cupos(filtros: dict, pagina) -> tuple[list[Cupo], int, int, int]:
    """Lista cupos según filtros y página. Devuelve (cupos, total, página_actual, total_paginas)."""
    page = leer_pagina(pagina)
    por_pagina = obtener_items_por_pagina()
    cupos, total = listar_cupos_busqueda(filtros, pagina_actual=page, por_pagina=por_pagina)
    return cupos, total, page, calcular_total_paginas(total, por_pagina)


def eliminar_cupo(cupo_id: int) -> tuple[bool, dict]:
    """Elimina un cupo por su ID. Devuelve (exito, errores)."""
    if obtener_cupo_por_id(cupo_id) is None:
        return False, {"no_encontrado": "Cupo no encontrado."}
    if not repo_eliminar_cupo(cupo_id):
        return False, {"error": "No se pudo eliminar el cupo."}
    return True, {}

def cupo_tiene_pedidos(sector_id: int, tipo_comida: str) -> bool:
    """Indica si el sector ya tiene pedidos registrados para ese tipo de comida."""
    return repo_cupo_tiene_pedidos(sector_id, tipo_comida)

import logging
from flask import Blueprint, jsonify, request
from .autenticacion_api import token_requerido, api_permission_required
from .errores_api import api_error

from src.core.services.cupo_service import (
    crear_cupo as service_crear_cupo,
    editar_cupo as service_editar_cupo,
    listar_cupos as service_listar_cupos,
    eliminar_cupo as service_eliminar_cupo,
    validar_parametros_listado_quotas,
    cupo_tiene_pedidos
)
from src.core.services.ajuste_service import obtener_items_por_pagina

cupos_api_bp = Blueprint('cupos_api', __name__, url_prefix='/api/v1')

def _serializar_cupo(cupo):
    """Convierte un cupo en un diccionario listo para devolver como JSON."""
    return {
        "id": cupo.id,
        "sector_id": cupo.sector_id,
        "sector_nombre": cupo.sector.nombre if cupo.sector else None,
        "tipo_comida": cupo.tipo_comida,
        "cantidad": cupo.cantidad,
        "tiene_pedidos": cupo_tiene_pedidos(cupo.sector_id, cupo.tipo_comida),
        "created_at": cupo.created_at.isoformat() if cupo.created_at else None,
        "updated_at": cupo.updated_at.isoformat() if cupo.updated_at else None,
    }


def _aplicar_filtro_sector(filtros: dict, usuario_actual: dict) -> dict:
    """Aplica filtro de sector según rol. Jefe de Servicio: solo su sector (o lista vacía si no tiene)."""
    rol = usuario_actual.get("rol")
    if rol == "Jefe de Servicio":
        sector_id = usuario_actual.get("sector_id")
        if sector_id is None:
            # Sin sector asignado: lista vacía (no devuelve todos)
            filtros["sector_id"] = -1
        else:
            filtros["sector_id"] = sector_id
    # Servicio de Alimentación y Administrador: ven todos (sin filtro extra)
    # Sector Comedor: ve todos (solo lectura)
    return filtros


@cupos_api_bp.route('/quotas', methods=['GET'])
@token_requerido
@api_permission_required('cupos', 'ver')
def listar_quotas():
    """Listado de cupos con filtros y paginación."""
    
    errores, parametros = validar_parametros_listado_quotas(request.args)
    if errores:
        return api_error(400, " ".join(errores.values()))

    page = parametros.pop("page")
    filtros = {k: v for k, v in parametros.items() if v is not None}

    # Jefe de Servicio: si manda sector_id distinto al propio -> 403
    # Si no manda sector_id, se usa el suyo (o lista vacía si no tiene)
    rol = request.usuario_actual.get("rol")
    if rol == "Jefe de Servicio":
        sector_usuario = request.usuario_actual.get("sector_id")
        sector_solicitado = filtros.get('sector_id')
        if sector_solicitado is not None:
            if sector_usuario is None or sector_solicitado != sector_usuario:
                return api_error(403, "No tiene permiso para consultar cupos de otro sector.")
        # Si no manda sector_id, _aplicar_filtro_sector pondrá el suyo (o -1 si no tiene)

    # Aplicar filtro por rol (incluye lógica de Jefe de Servicio)
    filtros = _aplicar_filtro_sector(filtros, request.usuario_actual)

    cupos, total, pagina_actual, total_paginas = service_listar_cupos(filtros, page)

    resultado = [_serializar_cupo(c) for c in cupos]

    return jsonify({
        "data": resultado,
        "pagination": {
            "page": pagina_actual,
            "per_page": obtener_items_por_pagina(),
            "total": total,
            "total_pages": total_paginas
        }
    }), 200


@cupos_api_bp.route('/quotas/<int:cupo_id>', methods=['GET'])
@token_requerido
@api_permission_required('cupos', 'ver')
def obtener_quota(cupo_id):
    """Detalle de un cupo por ID."""
    from src.core.Repository.cupo_repository import obtener_cupo_por_id
    cupo = obtener_cupo_por_id(cupo_id)
    if cupo is None:
        return api_error(404, "Cupo no encontrado")

    # Jefe de Servicio: solo su sector
    if request.usuario_actual.get("rol") == "Jefe de Servicio":
        sector_id = request.usuario_actual.get("sector_id")
        if sector_id is None or cupo.sector_id != sector_id:
            return api_error(403, "No tiene permiso para ver este cupo")

    return jsonify({"data": _serializar_cupo(cupo)}), 200


@cupos_api_bp.route('/quotas', methods=['POST'])
@token_requerido
@api_permission_required('cupos', 'crear')
def crear_quota():
    """Crear un nuevo cupo."""
    logger = logging.getLogger(__name__)
    actor_id = request.usuario_actual.get("user_id")
    actor_email = request.usuario_actual.get("email")

    datos = request.get_json() or {}

    # Validaciones básicas de campos requeridos
    faltantes = [c for c in ("sector_id", "tipo_comida", "cantidad") if c not in datos]
    if faltantes:
        errors = {c: ["Campo requerido."] for c in faltantes}
        return api_error(400, "Campos requeridos faltantes", errors=errors)

    # Delegar validaciones al servicio (usa módulo de validaciones aparte)
    cupo_creado, errores = service_crear_cupo(datos)

    if errores:
        if "unicidad" in errores:
            return api_error(409, errores["unicidad"])
        return api_error(400, "Datos de cupo inválidos",
                         errors={c: [m] for c, m in errores.items()})

    logger.info(
        "Crear cupo API actor_id=%s actor_email=%s cupo_id=%d sector_id=%d tipo_comida=%s cantidad=%d",
        actor_id, actor_email, cupo_creado.id, cupo_creado.sector_id, cupo_creado.tipo_comida, cupo_creado.cantidad
    )

    return jsonify({"data": _serializar_cupo(cupo_creado)}), 201


@cupos_api_bp.route('/quotas/<int:cupo_id>', methods=['PUT'])
@token_requerido
@api_permission_required('cupos', 'editar')
def actualizar_quota(cupo_id):
    """Actualizar un cupo existente. Requiere los mismos campos que la creación."""
    logger = logging.getLogger(__name__)
    actor_id = request.usuario_actual.get("user_id")
    actor_email = request.usuario_actual.get("email")

    from src.core.Repository.cupo_repository import obtener_cupo_por_id

    cupo = obtener_cupo_por_id(cupo_id)
    if cupo is None:
        return api_error(404, "Cupo no encontrado")

    # Jefe de Servicio: no puede editar
    if request.usuario_actual.get("rol") == "Jefe de Servicio":
        return api_error(403, "No tiene permiso para editar cupos")

    datos = request.get_json() or {}
    if not datos:
        return api_error(400, "Sin datos para actualizar")

    # Exigir los mismos campos que la creación
    faltantes = [c for c in ("sector_id", "tipo_comida", "cantidad") if c not in datos]
    if faltantes:
        errors = {c: ["Campo requerido."] for c in faltantes}
        return api_error(400, "Campos requeridos faltantes", errors=errors)

    # Delegar validaciones al servicio (usa módulo de validaciones aparte)
    cupo_actualizado, errores = service_editar_cupo(cupo_id, datos)

    if errores:
        if "unicidad" in errores:
            return api_error(409, errores["unicidad"])
        if "no_encontrado" in errores:
            return api_error(404, errores["no_encontrado"])
        return api_error(400, "Datos de cupo inválidos",
                         errors={c: [m] for c, m in errores.items()})

    logger.info(
        "Actualizar cupo API actor_id=%s actor_email=%s cupo_id=%d",
        actor_id, actor_email, cupo_id
    )

    return jsonify({"data": _serializar_cupo(cupo_actualizado)}), 200


@cupos_api_bp.route('/quotas/<int:cupo_id>', methods=['DELETE'])
@token_requerido
@api_permission_required('cupos', 'eliminar')
def eliminar_quota(cupo_id):
    """Eliminar un cupo por ID."""
    logger = logging.getLogger(__name__)
    actor_id = request.usuario_actual.get("user_id")
    actor_email = request.usuario_actual.get("email")

    from src.core.Repository.cupo_repository import obtener_cupo_por_id

    cupo = obtener_cupo_por_id(cupo_id)
    if cupo is None:
        return api_error(404, "Cupo no encontrado")

    ok, errores = service_eliminar_cupo(cupo_id)

    if not ok:
        if "no_encontrado" in errores:
            return api_error(404, errores["no_encontrado"])
        return api_error(400, " ".join(errores.values()))

    logger.info(
        "Eliminar cupo API actor_id=%s actor_email=%s cupo_id=%d",
        actor_id, actor_email, cupo_id
    )

    return jsonify({"status": "success", "message": "Cupo eliminado correctamente"}), 200
import logging
from flask import Blueprint, jsonify, request
from .autenticacion_api import token_requerido, api_permission_required
from .errores_api import api_error

from src.core.models.enums import TipoComida

from src.core.services.cupo_service import (
    crear_cupo as service_crear_cupo,
    editar_cupo as service_editar_cupo,
    listar_cupos as service_listar_cupos,
    eliminar_cupo as service_eliminar_cupo,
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
    # Query params - leer en bruto para validar
    sector_id_raw = request.args.get('sector_id')
    tipo_comida = request.args.get('tipo_comida', type=str)
    page_raw = request.args.get('page')
    sort = request.args.get('sort', 'sector', type=str)
    order = request.args.get('order', 'asc', type=str)

    # Validar parámetros de listado (sort, order, page)
    from src.core.services.cupo_validaciones import validar_parametros_listado_quotas, validar_page
    errores = validar_parametros_listado_quotas({
        "sort": sort,
        "order": order,
        "page": page_raw
    })
    if errores:
        return api_error(400, errores[0].mensaje)

    page, _ = validar_page(page_raw)

    filtros = {}
    # Validar sector_id si viene: debe ser entero válido
    if sector_id_raw is not None:
        try:
            sector_id = int(sector_id_raw)
        except (TypeError, ValueError):
            return api_error(400, "El parámetro sector_id debe ser un entero.")
        filtros['sector_id'] = sector_id
    if tipo_comida:
        if tipo_comida not in {t.value for t in TipoComida}:
            return api_error(400, f"Tipo de comida inválido: {tipo_comida}")
        filtros['tipo_comida'] = tipo_comida
    filtros['sort'] = sort
    filtros['order'] = order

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
    for campo in ("sector_id", "tipo_comida", "cantidad"):
        if campo not in datos:
            return api_error(400, f"Campo requerido: {campo}")

    # Delegar validaciones al servicio (usa módulo de validaciones aparte)
    cupo_creado, errores = service_crear_cupo(datos)

    if errores:
        # Detectar error de unicidad -> 409
        if any(e.codigo == "unicidad" for e in errores):
            return api_error(409, errores[0].mensaje)
        # Mapear errores de validación a campos
        campo_mapa = {
            "El sector es obligatorio.": "sector_id",
            "El sector seleccionado no es válido.": "sector_id",
            "El sector seleccionado no existe.": "sector_id",
            "No se puede crear un cupo para un sector inactivo.": "sector_id",
            "El tipo de comida es obligatorio.": "tipo_comida",
            "El tipo de comida es inválido.": "tipo_comida",
            "La cantidad es obligatoria.": "cantidad",
            "La cantidad debe ser un número entero.": "cantidad",
            "La cantidad debe ser mayor a cero.": "cantidad",
        }
        errors_dict = {}
        for e in errores:
            campo = campo_mapa.get(e.mensaje)
            if campo:
                errors_dict.setdefault(campo, []).append(e.mensaje)
        if errors_dict:
            return api_error(400, "Datos de cupo inválidos", errors=errors_dict)
        return api_error(400, errores[0].mensaje)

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
    for campo in ("sector_id", "tipo_comida", "cantidad"):
        if campo not in datos:
            return api_error(400, f"Campo requerido: {campo}")

    # Delegar validaciones al servicio (usa módulo de validaciones aparte)
    cupo_actualizado, errores = service_editar_cupo(cupo_id, datos)

    if errores:
        if any(e.codigo == "unicidad" for e in errores):
            return api_error(409, errores[0].mensaje)
        if any(e.codigo == "no_encontrado" for e in errores):
            return api_error(404, errores[0].mensaje)
        campo_mapa = {
            "El sector es obligatorio.": "sector_id",
            "El sector seleccionado no es válido.": "sector_id",
            "El sector seleccionado no existe.": "sector_id",
            "No se puede crear un cupo para un sector inactivo.": "sector_id",
            "El tipo de comida es obligatorio.": "tipo_comida",
            "El tipo de comida es inválido.": "tipo_comida",
            "La cantidad es obligatoria.": "cantidad",
            "La cantidad debe ser un número entero.": "cantidad",
            "La cantidad debe ser mayor a cero.": "cantidad",
        }
        errors_dict = {}
        for e in errores:
            campo = campo_mapa.get(e.mensaje)
            if campo:
                errors_dict.setdefault(campo, []).append(e.mensaje)
        if errors_dict:
            return api_error(400, "Datos de cupo inválidos", errors=errors_dict)
        return api_error(400, errores[0].mensaje)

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
        if any(e.codigo == "no_encontrado" for e in errores):
            return api_error(404, errores[0].mensaje)
        return api_error(400, errores[0].mensaje)

    logger.info(
        "Eliminar cupo API actor_id=%s actor_email=%s cupo_id=%d",
        actor_id, actor_email, cupo_id
    )

    return jsonify({"status": "success", "message": "Cupo eliminado correctamente"}), 200
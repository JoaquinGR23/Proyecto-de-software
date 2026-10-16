from flask import Blueprint, jsonify, request

from .autenticacion_api import token_requerido, api_permission_required

from src.core.Repository.usuarios_repository import (
    obtener_usuario_por_id,
)
from src.core.services.resumen_service import (
    resumen_de_autorizaciones,
    resumen_de_entregas,
    resumen_de_pedidos,
)

resumenes_api_bp = Blueprint('resumenes_api', __name__, url_prefix='/api/v1')

@resumenes_api_bp.route('/summaries/requests', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'ver')
def api_resumen_pedidos():
    """Resumen de comidas pedidas. Jefe de Servicio: limitado a su propio sector."""
    usuario = obtener_usuario_por_id(request.usuario_actual["user_id"])
    if usuario is None:
        return jsonify({"status": "error", "message": "Usuario no encontrado"}), 401

    sector_forzado = None
    if request.usuario_actual.get("rol") == "Jefe de Servicio":
        if usuario.sector_id is None:
            return jsonify({"status": "error", "message": "Ud. debe tener un sector asignado para consultar resúmenes"}), 400
        sector_forzado = usuario.sector_id

    resultado, errores = resumen_de_pedidos(request.args, sector_forzado)
    if errores:
        return jsonify({"status": "error", "message": "Parámetros inválidos", "errors": errores}), 400
    return jsonify(resultado), 200


@resumenes_api_bp.route('/summaries/authorizations', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_resumen_autorizaciones():
    """Resumen de comidas pedidas vs. autorizadas, con la diferencia (Servicio de Alimentación)."""
    resultado, errores = resumen_de_autorizaciones(request.args)
    if errores:
        return jsonify({"status": "error", "message": "Parámetros inválidos", "errors": errores}), 400
    return jsonify(resultado), 200


@resumenes_api_bp.route('/summaries/deliveries', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_resumen_entregas():
    """Resumen de comidas autorizadas vs. entregadas, con la diferencia (Servicio de Alimentación)."""
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"Resumen entregas consultado por usuario {request.usuario_actual.get('user_id')}")
    resultado, errores = resumen_de_entregas(request.args)
    if errores:
        return jsonify({"status": "error", "message": "Parámetros inválidos", "errors": errores}), 400
    return jsonify(resultado), 200
from datetime import date
from flask import Blueprint, jsonify, request
from .autenticacion_api import token_requerido, api_permission_required
from .errores_api import api_error
from src.core.models.enums import EstadoPedido, TipoComida
from src.core.services.autorizacion_service import (
    autorizar_pedido,
    listar_autorizaciones,
    obtener_detalle_autorizacion,
    rechazar_pedido,
)
from src.core.services.validaciones import leer_pagina

autorizaciones_api_bp = Blueprint('autorizaciones_api', __name__, url_prefix='/api/v1')

@autorizaciones_api_bp.route('/authorizations', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_listar_autorizaciones():
    """Lista pedidos de todos los sectores para autorización (Servicio de Alimentación)."""
    filtros = {}
    try:
        if request.args.get("fecha_desde"):
            filtros["fecha_desde"] = date.fromisoformat(request.args["fecha_desde"])
        if request.args.get("fecha_hasta"):
            filtros["fecha_hasta"] = date.fromisoformat(request.args["fecha_hasta"])
    except ValueError:
        return api_error(400, "Las fechas deben tener formato AAAA-MM-DD")

    tipo_comida = request.args.get("tipo_comida")
    if tipo_comida:
        if tipo_comida not in {t.value for t in TipoComida}:
            return api_error(400, f"Tipo de comida inválido: {tipo_comida}")
        filtros["tipo_comida"] = tipo_comida

    estado = request.args.get("estado")
    if estado:
        if estado not in {e.value for e in EstadoPedido}:
            return api_error(400, f"Estado inválido: {estado}")
        filtros["estado"] = estado

    tipo_menu_id = request.args.get("tipo_menu_id", type=int)
    if tipo_menu_id:
        filtros["tipo_menu_id"] = tipo_menu_id

    sector_id = request.args.get("sector_id", type=int)
    if sector_id:
        filtros["sector_id"] = sector_id

    pagina = leer_pagina(request.args.get("page"))

    data, errores = listar_autorizaciones(filtros, pagina)
    if errores:
        return api_error(400, errores[0])

    return jsonify(data), 200


@autorizaciones_api_bp.route('/authorizations/<int:auth_id>', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_obtener_autorizacion(auth_id):
    """Detalle completo de un pedido para autorización (Servicio de Alimentación)."""
    data, errores = obtener_detalle_autorizacion(auth_id)
    if errores:
        if "no existe" in errores[0].lower():
            return api_error(404, errores[0])
        return api_error(400, errores[0])
    return jsonify(data), 200


@autorizaciones_api_bp.route('/authorizations/<int:auth_id>', methods=['PUT'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_autorizar_pedido(auth_id):
    """Autoriza un pedido completo (Servicio de Alimentación)."""
    datos = request.get_json()
    if datos is None:
        return api_error(400, "Body JSON obligatorio")

    solicitudes = datos.get("solicitudes")
    if not isinstance(solicitudes, list):
        return api_error(400, "El campo 'solicitudes' debe ser una lista")

    usuario_id = request.usuario_actual["user_id"]
    data, errores = autorizar_pedido(auth_id, solicitudes, usuario_id)
    if errores:
        msg = errores[0]
        if "no existe" in msg.lower():
            return api_error(404, msg)
        if "confirmado" in msg.lower() or "conflicto" in msg.lower():
            return api_error(409, msg)
        return api_error(400, msg)

    return jsonify({"status": "success", "data": data}), 200


@autorizaciones_api_bp.route('/authorizations/<int:auth_id>/reject', methods=['POST'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_rechazar_pedido(auth_id):
    """Rechaza un pedido completo (Servicio de Alimentación)."""
    datos = request.get_json() or {}
    motivo_rechazo = datos.get("motivo_rechazo")

    usuario_id = request.usuario_actual["user_id"]
    data, errores = rechazar_pedido(auth_id, motivo_rechazo, usuario_id)
    if errores:
        msg = errores[0]
        if "no existe" in msg.lower():
            return api_error(404, msg)
        if "confirmado" in msg.lower():
            return api_error(409, msg)
        return api_error(400, msg)

    return jsonify({"status": "success", "data": data}), 200
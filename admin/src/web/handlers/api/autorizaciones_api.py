from datetime import date
from flask import Blueprint, jsonify, request
from .autenticacion_api import token_requerido, api_permission_required
from src.core.models.enums import EstadoPedido, TipoComida, Condicion
from src.core.services.autorizacion_service import (
    autorizar_pedido,
    listar_autorizaciones,
    obtener_detalle_autorizacion,
    rechazar_pedido,
    obtener_fechas_autorizacion
)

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
        return jsonify({"status": "error", "message": "Las fechas deben tener formato AAAA-MM-DD"}), 400

    tipo_comida = request.args.get("tipo_comida")
    if tipo_comida:
        if tipo_comida not in {t.value for t in TipoComida}:
            return jsonify({"status": "error", "message": f"Tipo de comida inválido: {tipo_comida}"}), 400
        filtros["tipo_comida"] = tipo_comida

    estado = request.args.get("estado")
    if estado:
        if estado not in {e.value for e in EstadoPedido}:
            return jsonify({"status": "error", "message": f"Estado inválido: {estado}"}), 400
        filtros["estado"] = estado

    condicion = request.args.get("condicion")
    if condicion:
        if condicion not in {c.value for c in Condicion}:  # ajustá el nombre del enum
            return jsonify({"status": "error", "message": f"Condición inválida: {condicion}"}), 400
        filtros["condicion"] = condicion

    tipo_menu_id = request.args.get("tipo_menu_id", type=int)
    if tipo_menu_id:
        filtros["tipo_menu_id"] = tipo_menu_id

    sector_id = request.args.get("sector_id", type=int)
    if sector_id:
        filtros["sector_id"] = sector_id

    pagina = max(request.args.get("page", 1, type=int), 1)

    data, errores = listar_autorizaciones(filtros, pagina)
    if errores:
        return jsonify({"status": "error", "message": errores[0]}), 400

    return jsonify(data), 200


@autorizaciones_api_bp.route('/authorizations/<int:auth_id>', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_obtener_autorizacion(auth_id):
    """Detalle completo de un pedido para autorización (Servicio de Alimentación)."""
    data, errores = obtener_detalle_autorizacion(auth_id)
    if errores:
        if "no existe" in errores[0].lower():
            return jsonify({"status": "error", "message": errores[0]}), 404
        return jsonify({"status": "error", "message": errores[0]}), 400
    return jsonify(data), 200


@autorizaciones_api_bp.route('/authorizations/<int:auth_id>', methods=['PUT'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_autorizar_pedido(auth_id):
    """Autoriza un pedido o corrige una autorización previa."""
    datos = request.get_json(silent=True)
    if datos is None:
        return jsonify({"status": "error", "message": "Body JSON obligatorio"}), 400

    solicitudes = datos.get("solicitudes")
    if not isinstance(solicitudes, list):
        return jsonify({"status": "error", "message": "El campo 'solicitudes' debe ser una lista"}), 400

    updated_at = datos.get("updated_at")

    usuario_id = request.usuario_actual["user_id"]
    
    data, errores, code = autorizar_pedido(auth_id, solicitudes, updated_at, usuario_id)
    if errores:
        return jsonify({"status": "error", "message": errores[0] if len(errores) == 1 else errores}), code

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
        msg_lower = msg.lower()
        
        # 404 - Not Found
        if "no existe" in msg_lower:
            return jsonify({"status": "error", "message": msg}), 404
            
        # 409 - Conflict (pedido de día anterior, ya rechazado, con entregas o en estado incompatible)
        if any(keyword in msg_lower for keyword in [
            "ya se encuentra rechazado",
            "días anteriores",
            "estado actual",
            "ya fue entregada",
            "estado cambió",
        ]):
            return jsonify({"status": "error", "message": msg}), 409
            
        # 400 - Bad Request (falta motivo u otros errores de validación)
        return jsonify({"status": "error", "message": msg}), 400

    return jsonify({"status": "success", "data": data}), 200

@autorizaciones_api_bp.route('/authorization-dates', methods=['GET'])
@token_requerido
@api_permission_required('pedidos', 'autorizar')
def api_obtener_fechas_autorizacion():
    fecha_desde = request.args.get('fecha_desde')
    fecha_hasta = request.args.get('fecha_hasta')
    sector_id = request.args.get('sector_id', type=int)
    estado = request.args.get('estado')

    data, errores = obtener_fechas_autorizacion(fecha_desde, fecha_hasta, sector_id, estado)

    if errores:
        return jsonify({"status": "error", "message": errores[0]}), 400

    return jsonify({"status": "success", "data": data}), 200
from flask import Blueprint, jsonify, request
from .autenticacion_api import token_requerido, api_permission_required
from .errores_api import api_error

from src.core.services.entrega_service import (
    registrar_entrega_multiple,
    obtener_detalle_entrega,
    listar_entregas_service,
    obtener_resumen_service,
)
from src.core.services.ajuste_service import obtener_items_por_pagina

entregas_api_bp = Blueprint('entregas_api', __name__, url_prefix='/api/v1')

#helper para la entrega de detalles de pedido
def _serializar_entrega(e, incluir_detalles=False):
    """Convierte una entrega en diccionario JSON completo."""
    resp_nombre = None
    if e.responsable_id and getattr(e, 'responsable', None):
        resp_nombre = f"{e.responsable.nombre} {e.responsable.apellido} (DNI {e.responsable.dni})"
    elif e.responsable_nombre or e.responsable_apellido:
        dni_txt = f" (DNI {e.responsable_dni})" if e.responsable_dni else ""
        resp_nombre = f"{e.responsable_nombre or ''} {e.responsable_apellido or ''}".strip() + dni_txt

    personas_retiro = []
    detalles_info = []
    if hasattr(e, 'detalles_entrega'):
        for d in e.detalles_entrega:
            dp = getattr(d, 'detalle_pedido', None)
            p = getattr(dp, 'persona', None) if dp else None
            if p:
                personas_retiro.append(f"{p.nombre} {p.apellido}")
            if incluir_detalles and dp:
                detalles_info.append({
                    "detalle_pedido_id": dp.id,
                    "persona_id": p.id if p else None,
                    "persona_nombre": f"{p.apellido}, {p.nombre}" if p else None,
                    "persona_dni": p.dni if p else None,
                    "tipo_comida": dp.tipo_comida,
                    "tipo_menu": dp.tipo_menu.nombre if getattr(dp, 'tipo_menu', None) else None,
                })

    data = {
        "id": e.id,
        "entregado_en": e.entregado_en.isoformat() if e.entregado_en else None,
        "entregado_por": e.entregado_por,
        "responsable_id": e.responsable_id,
        "responsable_nombre_completo": resp_nombre,
        "responsable_tercero": {
            "dni": e.responsable_dni,
            "nombre": e.responsable_nombre,
            "apellido": e.responsable_apellido
        } if e.responsable_dni or e.responsable_nombre or e.responsable_apellido else None,
        "personas": personas_retiro,
        "detalles_pedido_ids": [d.detalle_pedido_id for d in e.detalles_entrega] if hasattr(e, 'detalles_entrega') else []
    }
    if incluir_detalles:
        data["detalles"] = detalles_info
    return data

# ==========================================
# 1. GET /api/deliveries — Listado
# ==========================================
@entregas_api_bp.route('/deliveries', methods=['GET'])
@token_requerido
@api_permission_required('entregas', 'ver')
def api_listar_entregas():
    """Lista las entregas registradas aplicando paginación y filtros opcionales."""

    filtros = request.args.to_dict()

    try:
        entregas, total, page, total_paginas = listar_entregas_service(filtros)
    except ValueError as e:
        return api_error(400, str(e))

    resultado = [_serializar_entrega(e, incluir_detalles=False) for e in entregas]

    per_page = obtener_items_por_pagina()
    return jsonify({
        "status": "success",
        "data": resultado,
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": total_paginas
        }
    }), 200

# ==========================================
# 2. POST /api/deliveries — Registrar entrega
# ==========================================
@entregas_api_bp.route('/deliveries', methods=['POST'])
@token_requerido
@api_permission_required('entregas', 'crear')
def api_registrar_entrega():
    """Registra una entrega múltiple para una o varias personas en simultáneo."""
    datos = request.get_json(silent=True) or {}

    usuario_actual_id = request.usuario_actual.get("user_id")

    try:
        entrega_guardada = registrar_entrega_multiple(datos, usuario_actual_id)
        
        return jsonify({
            "status": "success",
            "message": "Entrega registrada de forma exitosa.",
            "entrega": _serializar_entrega(entrega_guardada, incluir_detalles=True)
        }), 201

    except ValueError as e:
        return api_error(400, str(e))
        
    except KeyError as e:
        return api_error(409, str(e))

    except Exception:
        # El manejador global de 500 para /api/ devolverá JSON
        raise

# ==========================================
# 3. GET /api/deliveries/{delivery_id} — Detalle
# ==========================================
@entregas_api_bp.route('/deliveries/<int:delivery_id>', methods=['GET'])
@token_requerido
@api_permission_required('entregas', 'ver')
def api_obtener_detalle_entrega(delivery_id):
    """Obtiene los datos completos de una entrega específica por su ID."""
    entrega = obtener_detalle_entrega(delivery_id)
    
    if entrega is None:
        return api_error(404, f"La entrega con ID {delivery_id} no existe.")
    
    return jsonify({
        "status": "success",
        "entrega": _serializar_entrega(entrega, incluir_detalles=True)
    }), 200

# ==========================================
# 4. GET /api/deliveries/summary — Resumen
# ==========================================
@entregas_api_bp.route('/deliveries/summary', methods=['GET'])
@token_requerido
@api_permission_required('entregas', 'resumen')
def api_obtener_resumen_entregas():
    """Devuelve el reporte agregado de totales autorizados vs entregados."""
    try:
        resumen = obtener_resumen_service(request.args.to_dict())
    except ValueError as e:
        return api_error(400, str(e))

    return jsonify({
        "status": "success",
        "data": resumen
    }), 200